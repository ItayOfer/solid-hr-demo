"""P0 row T9.2: fail if a Snowflake account identifier appears anywhere public.

Reads the account locator, account name and organization name through the named connection, then
counts whole-word, case-insensitive matches in: tracked files, the gate report, commit messages, and
the titles, bodies, comments and reviews of every PR and issue. Prints only a count per place, never
a value or a matching line. Exit 0 when every count is 0.

Usage: make scan-identifiers   (run with input closed, so a sign-in prompt fails instead of waiting)
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfconn import ROOT, connect  # noqa: E402

REPO = "ItayOfer/solid-hr-demo"
REPORT = ROOT / "docs" / "phases" / "P0-gate.md"


def read_identifiers() -> list[str]:
    with connect() as conn:
        row = (
            conn.cursor()
            .execute(
                "select current_account(), current_account_name(), current_organization_name()"
            )
            .fetchone()
        )
    return sorted({str(v).strip() for v in row if v and str(v).strip()})


def run(args: list[str]) -> str:
    done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if done.returncode not in (0, 1):  # git grep exits 1 when nothing matches
        raise RuntimeError(f"{args[0]} {args[1]} failed")
    return done.stdout


def count_in_text(text: str, values: list[str]) -> int:
    total = 0
    for value in values:
        pattern = rf"(?<![A-Za-z0-9_]){re.escape(value)}(?![A-Za-z0-9_])"
        total += len(re.findall(pattern, text, flags=re.IGNORECASE))
    return total


def count_tracked(values: list[str]) -> int:
    total = 0
    for value in values:
        out = run(["git", "grep", "-i", "-w", "-F", "-c", "-e", value])
        total += sum(int(line.rsplit(":", 1)[1]) for line in out.splitlines() if ":" in line)
    return total


def main() -> int:
    try:
        values = read_identifiers()
    except Exception as exc:  # the message may contain the account, so print only its type
        print(f"cannot read the account identifiers: {type(exc).__name__}. Is N1 provided?")
        return 1
    if not values:
        print("cannot read the account identifiers: Snowflake returned none")
        return 1

    counts: dict[str, int] = {}
    try:
        counts["tracked files"] = count_tracked(values)
        if REPORT.exists():
            counts["gate report"] = count_in_text(REPORT.read_text(), values)
        else:
            print("gate report: not written yet")
            counts["gate report"] = 0
        counts["commit messages"] = count_in_text(
            run(["git", "log", "--all", "--format=%B"]), values
        )
        prs = run(
            [
                "gh",
                "pr",
                "list",
                "--repo",
                REPO,
                "--state",
                "all",
                "--limit",
                "1000",
                "--json",
                "title,body,comments,reviews",
            ]
        )
        counts["pull requests"] = count_in_text(prs, values)
        review_comments = run(["gh", "api", "--paginate", f"repos/{REPO}/pulls/comments"])
        counts["pull request review comments"] = count_in_text(review_comments, values)
        issues = run(
            [
                "gh",
                "issue",
                "list",
                "--repo",
                REPO,
                "--state",
                "all",
                "--limit",
                "1000",
                "--json",
                "title,body,comments",
            ]
        )
        counts["issues"] = count_in_text(issues, values)
        json.loads(prs), json.loads(issues)  # fail loudly if gh returned something unexpected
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
