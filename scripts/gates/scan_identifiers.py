"""P0 row T9.2, P1 row T1.9: fail if a Snowflake account identifier appears anywhere public.

Reads the account locator, account name and organization name through the named connection, then
counts whole-word, case-insensitive matches of each (and of its hyphen form, as Snowflake host names
write underscores) in: tracked files, every gate report (docs/phases/P*-gate.md, tracked or not),
commit messages, and the titles, bodies, comments and reviews of every PR and issue. GitHub's JSON
is decoded first, so a value at the start of a line is found. Prints only a count per place, never
a value or a matching line. Exit 0 when every count is 0; any error (including a failed `gh` call)
is a failure, never a clean scan.

ADR-017 (P6-T3): the Tableau site content URL is one more identifier, read from the main checkout's
`.env` (`TABLEAU_SITE_CONTENT_URL`) and never printed; a missing or empty key fails the scan. It is
counted everywhere above and in the release notes, except in `deliverables/summary.md` and
`deliverables/summary.pdf`, where `site_problems` allows it only inside the two dashboard links;
the PDF's visible text, read with pdftotext where it is installed, must not show it at all.

Usage: make scan-identifiers   (run with input closed, so a sign-in prompt fails instead of waiting)
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfconn import ROOT, connect  # noqa: E402

REPO = "ItayOfer/solid-hr-demo"
SUMMARY_MD = "deliverables/summary.md"
SUMMARY_PDF = "deliverables/summary.pdf"
SUMMARY_FILES = (SUMMARY_MD, SUMMARY_PDF)
DASHBOARD_LINK = re.compile(
    r"https://[a-z0-9-]+\.online\.tableau\.com/t/[^/\s)>\"']+/views/[^/\s)>\"']+/[^/\s)>\"'?#]+",
    re.IGNORECASE,
)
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


def run(args: list[str], ok: tuple[int, ...] = (0,), cwd: Path = ROOT) -> str:
    done = subprocess.run(args, cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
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


def count_tracked(values: list[str], root: Path = ROOT, exclude: Iterable[str] = ()) -> int:
    """Whole-word matches in tracked files under `root`, leaving out the `exclude` paths."""
    skip = [f":(exclude){path}" for path in sorted(exclude)]
    total = 0
    for value in values:
        args = ["git", "grep", "-i", "-w", "-F", "-c", "-e", value, "--", ".", *skip]
        out = run(args, ok=(0, 1), cwd=root)  # 1: no match
        total += sum(int(line.rsplit(":", 1)[1]) for line in out.splitlines() if ":" in line)
    return total


def count_release_notes(values: list[str], bodies: list[str]) -> int:
    return sum(count_in_text(body or "", values) for body in bodies)


def _spans(text: str, value: str) -> list[tuple[int, int]]:
    pattern = rf"(?<![A-Za-z0-9_]){re.escape(value)}(?![A-Za-z0-9_])"
    return [m.span() for m in re.finditer(pattern, text, flags=re.IGNORECASE)]


def site_problems(site: str | None, summary: str, pdf: bytes) -> list[str]:
    """ADR-017: the site may appear twice in the summary, each time inside one of the two
    dashboard links, and in the PDF only inside those same link strings. Never names the value."""
    site = (site or "").strip()
    if not site:
        return ["the Tableau site content URL is not set (TABLEAU_SITE_CONTENT_URL in .env)"]
    links = [m for m in DASHBOARD_LINK.finditer(summary) if f"/t/{site.lower()}/" in m[0].lower()]
    problems = []
    if len(links) != 2:
        problems.append(f"the summary has {len(links)} dashboard links on the site, not 2")
    hits = _spans(summary, site)
    if len(hits) != 2:
        problems.append(f"the site appears {len(hits)} times in the summary, not 2")
    outside = [h for h in hits if not any(m.start() <= h[0] and h[1] <= m.end() for m in links)]
    if outside:
        problems.append(f"{len(outside)} match(es) in the summary outside the dashboard links")
    rest = pdf.decode("latin-1")
    for link in {m[0] for m in links}:
        rest = rest.replace(link, "")
    if _spans(rest, site):
        problems.append(
            f"{len(_spans(rest, site))} match(es) in the PDF outside the dashboard links"
        )
    return problems


def read_site() -> str:
    """TABLEAU_SITE_CONTENT_URL from the main checkout's `.env` (worktrees have none), or ""."""
    common = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"]).strip()
    env = Path(common).parent / ".env"
    if not env.exists():
        return ""
    for line in env.read_text().splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "TABLEAU_SITE_CONTENT_URL":
            return value.strip().strip("'\"")
    return ""


def pdf_text(pdf: Path) -> str | None:
    """The PDF's visible text through pdftotext, or None where pdftotext isn't installed."""
    if not shutil.which("pdftotext") or not pdf.exists():
        return None
    return subprocess.run(
        ["pdftotext", "-raw", str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout


def summary_problems(site: str) -> list[str]:
    """ADR-017 on the two summary files: the raw bytes, and the PDF's visible text when it
    can be read (the page text is compressed, so the raw bytes alone can't show it)."""
    summary, pdf = ROOT / SUMMARY_MD, ROOT / SUMMARY_PDF
    problems = site_problems(
        site,
        summary.read_text() if summary.exists() else "",
        pdf.read_bytes() if pdf.exists() else b"",
    )
    visible = pdf_text(pdf)
    if visible is None:
        print("summary and PDF (ADR-017): pdftotext not installed, the PDF's visible text not read")
    elif _spans(visible, site):
        problems.append(f"{len(_spans(visible, site))} match(es) in the PDF's visible text")
    return problems


def release_bodies() -> list[str]:
    raw = run(["gh", "api", "--paginate", f"repos/{REPO}/releases"])
    decoder, bodies, pos, raw = json.JSONDecoder(), [], 0, raw.strip()
    while pos < len(raw):
        doc, end = decoder.raw_decode(raw, pos)
        bodies += [f"{r.get('name') or ''}\n{r.get('body') or ''}" for r in doc]  # title, body
        pos = end
        while pos < len(raw) and raw[pos].isspace():
            pos += 1
    return bodies


def scan(values: list[str], site: str = "") -> dict[str, int]:
    """`values` are counted everywhere; `site` everywhere but the two summary files (ADR-017)."""
    tracked = count_tracked(values) + (count_tracked([site], exclude=SUMMARY_FILES) if site else 0)
    counts: dict[str, int] = {"tracked files": tracked}
    values = [*values, site] if site else values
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
    counts["release notes"] = count_release_notes(values, release_bodies())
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
        site = read_site()
    except Exception as exc:  # print only the type, as above
        print(f"cannot read the Tableau site content URL: {type(exc).__name__}")
        return 1
    if not site:
        print(
            "cannot read the Tableau site content URL: TABLEAU_SITE_CONTENT_URL in .env (ADR-017)"
        )
        return 1
    try:
        counts = scan(values, site)
    except Exception as exc:
        print(f"scan could not finish: {type(exc).__name__}")
        return 1
    for place, n in counts.items():
        print(f"{place}: {n}")
    try:
        problems = summary_problems(site)
    except Exception as exc:
        print(f"summary and PDF (ADR-017) could not be read: {type(exc).__name__}")
        return 1
    for problem in problems:
        print(f"summary and PDF (ADR-017): {problem}")
    if not problems:
        print("summary and PDF (ADR-017): the site only inside the two dashboard links")
    found = sum(counts.values())
    print("no account identifier found" if found == 0 else f"account identifiers found: {found}")
    return 0 if found == 0 and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
