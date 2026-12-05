"""P6 acceptance: the summary document, the README and the PDF (docs/phases/P6.md, T2 and T3).

No Snowflake, Tableau or LLM. The link test reads the Tableau host and site from `.env`, never
prints them, and is marked `tableau` so CI (which has no `.env`) skips it.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = ROOT / "deliverables" / "summary.md"
README = ROOT / "README.md"
PDF = ROOT / "deliverables" / "summary.pdf"
PDF_SHA = ROOT / "deliverables" / "summary.pdf.sha256"
QUESTIONS = ROOT / "evals" / "questions"
REPORT = ROOT / "evals" / "reports" / "2026-12-05.md"
SAMPLE_SETS = ("parity", "beyond_dev", "behaviour")  # never the holdout
DASHBOARDS = ("Attendance and overtime anomalies", "Retention and turnover risk")
WORKBOOK = "Parcelo HR dashboards"
WORKBOOK_SPEC = ROOT / "tableau" / "workbook.yml"
PDF_SCRIPT = ROOT / "scripts" / "docs" / "summary_pdf.py"
GITHUB = "https://github.com/ItayOfer/solid-hr-demo/blob/main/"
PICTURE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
CLOUD_LINK = re.compile(
    r"https://[a-z0-9-]+\.online\.tableau\.com/t/[^/\s)>]+/views/[^/\s)>]+/[^/\s)>?#]+"
    r"(?=[\s)>])"
)
VIEW_SITE = re.compile(r"\.com/t/([^/]+)/views/")
VIEW = re.compile(r"/t/[^/]+/views/(?P<workbook>[^/]+)/(?P<sheet>[^/]+)$")
PERSON = re.compile(r"\bItay\b", re.IGNORECASE)
LINK = re.compile(r"\]\(([^)\s]+)\)")
FORBIDDEN = re.compile(
    r"\btrial\b|deadline|go/no-go|\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    re.IGNORECASE,
)
T2 = pytest.mark.xfail(strict=True, reason="P6-T2 writes the summary; its PR removes this mark")
# The README already passes these checks, so only the summary's case waits for T2.
BOTH = [pytest.param(SUMMARY, id="summary", marks=T2), pytest.param(README, id="readme")]
T3 = pytest.mark.xfail(strict=True, reason="P6-T3 adds the links and the PDF; its PR removes this")


def tracked() -> set[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return set(out.stdout.split())


def relative_links(path: Path) -> list[str]:
    """Every link target in a Markdown file that isn't a URL or an in-page anchor."""
    found = []
    for target in LINK.findall(path.read_text()):
        if target.startswith(("http://", "https://", "mailto:", "#", "<")):
            continue
        found.append(target.split("#", 1)[0])
    return found


def resolves(base: Path, target: str, files: set[str]) -> bool:
    rel = (base.parent / target).resolve().relative_to(ROOT).as_posix().rstrip("/")
    return rel in files or any(f.startswith(rel + "/") for f in files)


def questions() -> dict[str, tuple[str, str]]:
    """id → (set, question) for the sets a sample may come from."""
    found = {}
    for group in SAMPLE_SETS:
        data = yaml.safe_load((QUESTIONS / f"{group}.yml").read_text())
        for q in data["questions"]:
            found[q["id"]] = (group, " ".join(q["question"].split()))
    return found


def holdout_ids() -> set[str]:
    data = yaml.safe_load((QUESTIONS / "beyond_holdout.yml").read_text())
    return {q["id"] for q in data["questions"]}


def passed_in_report() -> set[str]:
    rows = re.findall(r"^\| \[(\w+)\]\(#\1\) \| \w+ \| (pass|fail) \|", REPORT.read_text(), re.M)
    return {qid for qid, result in rows if result == "pass"}


def samples() -> list[tuple[str, str]]:
    """(id, question) from the D3 table: rows whose first cell is a backticked question id."""
    d3 = SUMMARY.read_text().split("## D3", 1)[1].split("\n## ", 1)[0]
    rows = re.findall(r"^\| `(\w+)` \| (.+?) \|", d3, re.M)
    return [(qid, " ".join(text.split())) for qid, text in rows]


@T2
def test_t2_sections_and_pictures():
    text = SUMMARY.read_text()
    for heading in ("## D1 ", "## D2 ", "## D3 "):
        if heading not in text:
            pytest.fail(f"missing section {heading.strip()}")
    for picture in (
        "erd_core.png",
        "erd_marts.png",
        "../tableau/screenshots/attendance_anomalies.png",
        "../tableau/screenshots/retention_risk.png",
    ):
        if f"]({picture})" not in text:
            pytest.fail(f"missing picture {picture}")
    for name in DASHBOARDS:
        if f"### {name}" not in text:
            pytest.fail(f"missing heading for {name}")


@pytest.mark.parametrize("path", BOTH)
def test_t2_relative_links_resolve(path):
    files = tracked()
    missing = [t for t in relative_links(path) if not resolves(path, t, files)]
    assert not missing, missing


@T2
def test_t2_sample_questions():
    found, holdout, passed = questions(), holdout_ids(), passed_in_report()
    rows = samples()
    if not 3 <= len(rows) <= 5:
        pytest.fail(f"{len(rows)} sample questions, not 3 to 5")
    for qid, text in rows:
        assert qid not in holdout, f"{qid} is a holdout question"
        assert qid in found, f"{qid} is not in {SAMPLE_SETS}"
        if text != found[qid][1]:
            pytest.fail(f"{qid} is not quoted word for word")
        assert qid in passed, f"{qid} did not pass in {REPORT.name}"


@pytest.mark.parametrize("path", BOTH)
def test_t2_no_schedule_or_personal_words(path):
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if FORBIDDEN.search(line) or PERSON.search(line):  # never shows the line (ADR-017)
            pytest.fail(f"{path.name}:{n} has a schedule word or a person's name")


def squash(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def dashboard_links() -> list[str]:
    """The summary's links to Tableau Cloud, in the shape ADR-017 allows."""
    return CLOUD_LINK.findall(SUMMARY.read_text())


def dashboard_names() -> list[str]:
    return [d["name"] for d in yaml.safe_load(WORKBOOK_SPEC.read_text())["workbook"]["dashboards"]]


def workbook_and_sheet(url: str) -> tuple[str, str]:
    """`…/t/<site>/views/<workbook>/<sheet>` → (workbook, sheet). Prints nothing."""
    match = VIEW.search(url)
    if not match:
        pytest.fail("a dashboard link isn't …/t/<site>/views/<workbook>/<sheet>")
    return match["workbook"], match["sheet"]


@T3
def test_t3_link_shape():
    links = dashboard_links()
    if len(links) != 2:
        pytest.fail(f"{len(links)} links to Tableau Cloud, not 2")
    text = SUMMARY.read_text()
    written = sum(f"[Open the dashboard]({url})" in text for url in links)
    if written != 2:
        pytest.fail("each dashboard link must be written [Open the dashboard](<url>)")
    sheets = sorted(squash(workbook_and_sheet(url)[1]) for url in links)
    if sheets != sorted(squash(d) for d in dashboard_names()):
        pytest.fail("the links don't name the two dashboards of tableau/workbook.yml")


@T3
@pytest.mark.tableau
def test_t3_links_match_tableau():
    """One read-only sign-in: each link's workbook/sheet is its dashboard view's content URL."""
    from tab.settings import connect

    links = dashboard_links()
    if len(links) != 2:  # checked before signing in, so a missing link never signs in
        pytest.fail(f"{len(links)} links to Tableau Cloud, not 2")
    with connect() as server:
        books = [b for b in server.workbooks.get()[0] if b.name == WORKBOOK]
        if len(books) != 1:
            pytest.fail(f"{len(books)} workbooks named {WORKBOOK!r}")
        server.workbooks.populate_views(books[0])
        urls = {v.name: v.content_url.replace("/sheets/", "/") for v in books[0].views}
    for url in links:
        workbook, sheet = workbook_and_sheet(url)
        name = next((d for d in dashboard_names() if squash(d) == squash(sheet)), None)
        if name is None or urls.get(name) != f"{workbook}/{sheet}":
            pytest.fail(f"a link doesn't match the view of {name!r} in Tableau")


@T3
def test_t3_pdf_is_current():
    assert PDF.read_bytes()[:5] == b"%PDF-"
    assert PDF_SHA.read_text().split()[0] == sources_digest(), "the PDF is older than its sources"
    assert "--no-pdf-header-footer" in PDF_SCRIPT.read_text()
    raw = PDF.read_bytes()
    if b"file:" in raw or b"/Users/" in raw:
        pytest.fail("the PDF holds a local file link or path")
    targets = [u.decode("latin-1") for u in re.findall(rb"/URI\s*\(([^)]*)\)", raw)]
    missing = sum(url not in targets for url in dashboard_links())
    if missing:
        pytest.fail(f"{missing} dashboard link(s) missing from the PDF's link annotations")
    if not targets or any(not u.startswith("https://") for u in targets):
        pytest.fail("a link target in the PDF is not https://")
    files, dashboards = tracked(), set(dashboard_links())
    for url in (u for u in targets if u not in dashboards):
        if not url.startswith(GITHUB):
            pytest.fail(f"a repo link in the PDF doesn't start with {GITHUB}")
        path = url[len(GITHUB) :].split("#", 1)[0].rstrip("/")
        if ".." in path.split("/") or not (
            path in files or any(f.startswith(path + "/") for f in files)
        ):
            pytest.fail(f"a repo link in the PDF names no tracked file: {path}")


def sources_digest() -> str:
    """SHA-256 of summary.md followed by every picture it embeds, in the order they appear."""
    digest = hashlib.sha256(SUMMARY.read_bytes())
    for target in PICTURE.findall(SUMMARY.read_text()):
        digest.update((SUMMARY.parent / target).read_bytes())
    return digest.hexdigest()


@T3
@pytest.mark.skipif(not shutil.which("pdftotext"), reason="pdftotext not installed (CI)")
def test_t3_pdf_text():
    text = subprocess.run(
        ["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, check=True
    ).stdout
    for heading in ("D1 Data model", "D2 Dashboards", "D3 Agent guide"):
        if heading not in text:
            pytest.fail(f"the PDF has no {heading}")
    if "/Users/" in text:
        pytest.fail("the PDF prints a local path")
    sites = {VIEW_SITE.search(url)[1].lower() for url in dashboard_links()}
    if any(site in text.lower() for site in sites):
        pytest.fail("the PDF shows a dashboard link as text")
