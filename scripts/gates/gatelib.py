"""What every phase gate shares: running a row's command, masking account identifiers out of its
evidence, the common row checks, and writing docs/phases/P<N>-gate.md.

Committed output never shows the Snowflake user, role, warehouse or account: they become `<set>`.
Moved here from gate_p0.py in P1-T1, so every later gate reuses it unchanged.
"""

from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfconn import ROOT, connect  # noqa: E402

REPO = "ItayOfer/solid-hr-demo"
SECRET_LINE = re.compile(
    r"^(\s*)(user|role|warehouse|account|host|authenticator|password|token)(\s*[:=]\s*).+$",
    re.IGNORECASE | re.M,
)
SNOWFLAKE_HOST = re.compile(r"[A-Za-z0-9_.-]+\.snowflakecomputing\.(com|cn)", re.IGNORECASE)
COLOUR = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
KNOWN: list[str] = []  # the live account identifiers, when sign-in works; masked everywhere

Check = Callable[[], tuple[bool, str]]


@dataclass
class Run:
    code: int
    out: str  # stdout
    err: str

    @property
    def text(self) -> str:
        return (self.out + ("\n" + self.err if self.err else "")).strip()


@dataclass
class Row:
    id: str
    criterion: str
    command: str
    check: Check
    passed: bool = False
    output: str = ""


def sh(cmd: str, timeout: int = 900) -> Run:
    try:
        done = subprocess.run(
            ["bash", "-c", cmd],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return Run(124, "", f"timed out after {timeout}s")
    return Run(done.returncode, done.stdout, done.stderr)


def redact(text: str) -> str:
    """Mask anything that could identify the Snowflake account, and strip terminal colours."""
    text = COLOUR.sub("", text).replace(str(Path.home()), "~")
    text = SECRET_LINE.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}<set>", text)
    text = SNOWFLAKE_HOST.sub(lambda m: f"<set>.snowflakecomputing.{m.group(1)}", text)
    text = re.sub(r"\?[^\s)]*", "?<set>", text)  # URL query strings carry the role and warehouse
    text = re.sub(r"'[^'\n]*'", "'<set>'", text)  # Snowflake quotes role and object names
    for value in sorted(KNOWN, key=len, reverse=True):
        text = re.sub(re.escape(value), "<set>", text, flags=re.IGNORECASE)
    return text


def short(text: str, head: int = 4, tail: int = 14) -> str:
    """The evidence recorded for a row: all of it if it is short, otherwise its first lines (the
    status a check writes first) and its last lines, with a note saying how many were left out."""
    every = [line[:160] for line in redact(text).strip().splitlines()]
    if not every:
        return "(no output)"
    if len(every) <= head + tail:
        return "\n".join(every)
    omitted = len(every) - head - tail
    return "\n".join([*every[:head], f"… {omitted} lines omitted …", *every[-tail:]])


def live_names(conn: Any) -> list[str]:
    """The signed-in user, role and warehouse, so redact() can mask them anywhere."""
    row = conn.cursor().execute("select current_user(), current_role(), current_warehouse()")
    return [str(v) for v in row.fetchone() if v]


def learn_known() -> None:
    """Learn the live identifiers and names, so every recorded output can mask them. Without a
    working connection, the pattern-based masking still applies."""
    try:
        from scan_identifiers import read_identifiers

        KNOWN.extend(read_identifiers())
        with connect() as conn:
            KNOWN.extend(live_names(conn))
    except Exception:
        pass


def pr_number(branch: str) -> str:
    return sh(
        f"gh pr list --repo {REPO} --state all --head {branch} --json number --jq '.[0].number'"
    ).out.strip()


# Row checks. Each returns (passed, output to record).


def output_is(cmd: str, expected: str) -> Check:
    def check() -> tuple[bool, str]:
        r = sh(cmd)
        return r.out.strip() == expected, r.text

    return check


def exits_zero(cmd: str, show: str | None = None) -> Check:
    """Pass on exit 0. `show` is a command whose output is recorded as evidence, for checks
    such as `| grep -q` that print nothing themselves."""

    def check() -> tuple[bool, str]:
        r = sh(cmd)
        evidence = sh(show).text if show else r.text
        return r.code == 0, f"exit {r.code}\n{evidence}".strip()

    return check


def count_at_least(cmd: str, minimum: int) -> Check:
    def check() -> tuple[bool, str]:
        r = sh(cmd)
        value = r.out.strip()
        return value.isdigit() and int(value) >= minimum, r.text

    return check


def pr_merged_and_green(branch: str) -> Check:
    def check() -> tuple[bool, str]:
        n = pr_number(branch)
        if not n:
            return False, f"no PR found from {branch}"
        state = sh(
            f"gh pr view {n} --repo {REPO} --json state,baseRefName --jq '[.state,.baseRefName]'"
        ).out.strip()
        checks = sh(f"gh pr checks {n} --repo {REPO}")
        ok = state == '["MERGED","dev"]' and checks.code == 0
        return ok, f"PR #{n}: {state}; gh pr checks exit {checks.code}"

    return check


def prs_green(*branches: str) -> Check:
    def check() -> tuple[bool, str]:
        notes, ok = [], True
        for branch in branches:
            n = pr_number(branch)
            if not n:
                ok = False
                notes.append(f"{branch}: no PR")
                continue
            code = sh(f"gh pr checks {n} --repo {REPO}").code
            ok = ok and code == 0
            notes.append(f"PR #{n} ({branch}): gh pr checks exit {code}")
        return ok, "\n".join(notes)

    return check


def run_check(row: Row) -> tuple[bool, str]:
    """Run one row; an unexpected error fails that row instead of stopping the gate."""
    try:
        return row.check()
    except Exception as exc:  # the message may contain the account, so record only its type
        return False, f"check raised {type(exc).__name__}"


def write_report(
    report: Path,
    phase: str,
    rows: list[Row],
    hand: list[tuple[str, str]],
    started: dt.datetime,
    scan_done: bool,
) -> None:
    """Write docs/phases/<phase>-gate.md: a summary line per row (hand rows listed, not run),
    then each row's criterion, command and masked evidence."""
    commit = sh("git rev-parse --short HEAD").out.strip()
    branch = sh("git rev-parse --abbrev-ref HEAD").out.strip()
    passed = sum(r.passed for r in rows)
    verdict = "PASS" if scan_done and passed == len(rows) else "FAIL"
    summary = [f"{r.id} {'pass' if r.passed else 'fail'}  {r.criterion}" for r in rows]
    summary += [f"{hid} hand  {text}" for hid, text in hand]
    summary.sort(key=lambda line: [int(x) for x in line.split()[0][1:].split(".")])
    details = []
    for r in rows:
        details += [
            f"### {r.id} {'pass' if r.passed else 'fail'}",
            "",
            f"- Criterion: {r.criterion}",
            f"- Command: `{r.command}`",
            "",
            "```text",
            short(r.output),
            "```",
            "",
        ]
    number = phase.lower()
    report.write_text(
        "\n".join(
            [
                f"# {phase} gate report",
                "",
                f"Written by `make gate-{number}` (`scripts/gates/gate_{number}.py`); "
                "do not edit by hand.",
                f"Criteria and commands: `docs/phases/{phase}.md`. "
                "Hand checks are listed, not run.",
                "",
                f"- Run: {started:%Y-%m-%d %H:%M %Z}",
                f"- Commit: `{commit}` on `{branch}`",
                f"- Result: **{verdict}**, {passed} of {len(rows)} automated rows pass",
                "",
                "## Summary",
                "",
                "```text",
                *summary,
                "```",
                "",
                "## Details",
                "",
                *details,
            ]
        )
    )
