"""P0 row T9.2, P1 row T1.9: fail if a Snowflake account identifier appears anywhere public.

Reads the account locator, account name and organization name through the named connection, then
counts whole-word, case-insensitive matches of each (and of its hyphen form, as Snowflake host names
write underscores) in: tracked files, every gate report (docs/phases/P*-gate.md, tracked or not),
commit messages, and the titles, bodies, comments and reviews of every PR and issue. GitHub's JSON
is decoded first, so a value at the start of a line is found. Prints only a count per place, never
a value or a matching line. Exit 0 when every count is 0; any error (including a failed `gh` call)
is a failure, never a clean scan.

Usage: make scan-identifiers   (run with input closed, so a sign-in prompt fails instead of waiting)
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfconn import ROOT, connect  # noqa: E402

REPO = "ItayOfer/solid-hr-demo"
PHASES = ROOT / "docs" / "phases"


def read_identifiers() -> list[str]:
    """The account identifiers, each with its hyphen form. Raises if sign-in fails."""
    with connect() as conn:
        row = (
            conn.cursor()
            .execute(
                "select current_account(), current_account_name(), current_organization_name()"
            )
            .fetchone()
        )
    values = {str(v).strip() for v in row if v and str(v).strip()}
    values |= {v.replace("_", "-") for v in values}
    return sorted(values)


def run(args: list[str], ok: tuple[int, ...] = (0,)) -> str:
    done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if done.returncode not in ok:
        raise RuntimeError(f"{args[0]} {args[1]} exited {done.returncode}")
    return done.stdout


def strings(value: Any) -> Iterator[str]:
    """Every string inside decoded JSON."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def count_in_text(text: str, values: list[str]) -> int:
    total = 0
    for value in values:
        pattern = rf"(?<![A-Za-z0-9_]){re.escape(value)}(?![A-Za-z0-9_])"
        total += len(re.findall(pattern, text, flags=re.IGNORECASE))
    return total


def count_in_json(raw: str, values: list[str]) -> int:
    """`gh api --paginate` may print one JSON array per page; decode them all."""
    decoder, total, pos, raw = json.JSONDecoder(), 0, 0, raw.strip()
    while pos < len(raw):
        doc, end = decoder.raw_decode(raw, pos)
        total += sum(count_in_text(s, values) for s in strings(doc))
        pos = end
        while pos < len(raw) and raw[pos].isspace():
            pos += 1
    return total


def count_tracked(values: list[str]) -> int:
    total = 0
    for value in values:
        out = run(["git", "grep", "-i", "-w", "-F", "-c", "-e", value], ok=(0, 1))  # 1: no match
        total += sum(int(line.rsplit(":", 1)[1]) for line in out.splitlines() if ":" in line)
    return total


def scan(values: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {"tracked files": count_tracked(values)}
    reports = sorted(PHASES.glob("P*-gate.md"))  # untracked until each phase's closing PR
    if not reports:
        print("gate reports: none written yet")
    for report in reports:
        place = f"gate report {report.relative_to(ROOT)}"
        counts[place] = count_in_text(report.read_text(), values)
    counts["commit messages"] = count_in_text(run(["git", "log", "--all", "--format=%B"]), values)
    common = ["--repo", REPO, "--state", "all", "--limit", "1000", "--json"]
    prs = run(["gh", "pr", "list", *common, "title,body,comments,reviews"])
    counts["pull requests"] = count_in_json(prs, values)
    inline = run(["gh", "api", "--paginate", f"repos/{REPO}/pulls/comments"])
    counts["pull request review comments"] = count_in_json(inline, values)
    issues = run(["gh", "issue", "list", *common, "title,body,comments"])
    counts["issues"] = count_in_json(issues, values)
    return counts


def main() -> int:
    try:
        values = read_identifiers()
    except Exception as exc:  # the message may contain the account, so print only its type
        print(f"cannot read the account identifiers: {type(exc).__name__}. Is N1 provided?")
        return 1
    if not values:
        print("cannot read the account identifiers: Snowflake returned none")
        return 1
    try:
        counts = scan(values)
    except Exception as exc:
        print(f"scan could not finish: {type(exc).__name__}")
        return 1
    for place, n in counts.items():
        print(f"{place}: {n}")
    found = sum(counts.values())
    print("no account identifier found" if found == 0 else f"account identifiers found: {found}")
    return 0 if found == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
