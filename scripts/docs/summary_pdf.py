"""Render deliverables/summary.md as deliverables/summary.pdf (P6-T3; docs/phases/P6.md).

1. Every relative link (not a picture) is rewritten to its file on GitHub, `blob/main/<path>`,
   so the PDF never carries a `file://` path from this Mac. Pictures are embedded.
2. pandoc turns the Markdown into one self-contained HTML page, in a temporary folder.
3. Headless Chrome prints that page to PDF with `--no-pdf-header-footer` and a throwaway profile, so
   no local path, user name or date is printed and the user's own Chrome profile is never touched.
4. `deliverables/summary.pdf.sha256` records the SHA-256 of summary.md followed by every picture it
   embeds, in order, so a test can tell when the PDF is older than its sources.

Usage: make summary-pdf. Needs pandoc and Google Chrome. Prints nothing from the document.
"""

from __future__ import annotations

import hashlib
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "deliverables" / "summary.md"
PDF = ROOT / "deliverables" / "summary.pdf"
SHA = ROOT / "deliverables" / "summary.pdf.sha256"
GITHUB = "https://github.com/ItayOfer/solid-hr-demo/blob/main/"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")
PICTURE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
WIDE = re.compile(r"^!\[[^\]]*\]\(erd_[a-z]+\.png\)\n\n\*Figure[^\n]*\*$", re.MULTILINE)
CSS = """
@page { size: A4; margin: 16mm 15mm; }
body { font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; font-size: 10pt;
       line-height: 1.45; color: #1f2328; max-width: none; margin: 0; padding: 0; }
h1 { font-size: 18pt; margin: 0 0 8pt; }
h2 { font-size: 13.5pt; margin: 16pt 0 6pt; border-bottom: 1px solid #d0d7de; padding-bottom: 3pt; }
h3 { font-size: 11pt; margin: 12pt 0 4pt; }
p, li { margin: 3pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 9pt; }
th, td { border: 1px solid #d0d7de; padding: 3pt 5pt; text-align: left; vertical-align: top; }
th { background: #f6f8fa; }
code { font-family: Menlo, monospace; font-size: 8.5pt; background: #f6f8fa; padding: 0 2pt; }
img { max-width: 100%; display: block; margin: 6pt auto; }
a { color: #0969da; text-decoration: none; }
section.footnotes { font-size: 8.5pt; }
h2, h3 { break-after: avoid; } img, tr { break-inside: avoid; }
@page wide { size: A4 landscape; margin: 12mm; }
div.wide { page: wide; }
div.wide img { width: 100%; max-height: 180mm; object-fit: contain; }
h2.dashboards, h3.dashboard { break-before: page; margin-top: 0; }
h2#d3-agent-guide { break-before: page; margin-top: 0; }
h3.dashboard ~ p img, h3.dashboard ~ p > img { max-height: 150mm; width: auto; }
section.footnotes { break-inside: avoid; margin-top: 8pt; }
section.footnotes hr { display: none; }
thead:not(:has(th:not(:empty))) { display: none; }
p:has(> em:only-child) { text-align: center; color: #57606a; font-size: 8.5pt; margin: 0 0 8pt; }
p:has(> img) { margin-bottom: 2pt; break-after: avoid; }
div.wide img { max-height: 170mm; }
img[alt^="From a company"] { max-width: 76%; }
"""


def to_github(target: str) -> str:
    """A link relative to deliverables/ → its file on GitHub; URLs and anchors stay as they are."""
    if re.match(r"^[a-z]+:", target) or target.startswith("#"):
        return target
    path, _, anchor = target.partition("#")
    repo_path = posixpath.normpath(posixpath.join("deliverables", path))
    if repo_path.startswith(".."):
        raise ValueError(f"a link leaves the repository: {target}")
    return GITHUB + repo_path + (f"#{anchor}" if anchor else "")


def rewrite_links(text: str) -> str:
    return LINK.sub(lambda m: f"[{m[1]}]({to_github(m[2])})", text)


def wide_pictures(text: str) -> str:
    """Give each ERD picture a landscape page of its own, so its small text stays legible."""
    return WIDE.sub(lambda m: f'<div class="wide">\n\n{m[0]}\n\n</div>', text)


def keep_footnotes_with_their_section(html: str) -> str:
    """Pandoc puts the footnotes at the end of the page; move them to the end of the section that
    cites them (just before the next `h2` after the first marker), so none ends up alone."""
    match = re.search(r'<section id="footnotes".*?</section>', html, re.DOTALL)
    cited = re.search(r'<a href="#fn1"', html)
    if not match or not cited:
        return html
    block = match[0]
    rest = html[: match.start()] + html[match.end() :]
    at = rest.find("<h2", cited.start())
    return rest if at < 0 else rest[:at] + block + "\n" + rest[at:]


def dashboard_pages(html: str) -> str:
    """D2 starts a page, which the first dashboard shares; the second dashboard starts its own."""
    html = html.replace('<h2 id="d2-dashboards">', '<h2 class="dashboards" id="d2-dashboards">')
    for title in ("Retention and turnover risk",):
        pattern = rf'<h3( id="[^"]*")>{title.replace(" ", r"\s+")}</h3>'
        html = re.sub(pattern, rf'<h3 class="dashboard"\1>{title}</h3>', html)
    return html


def sources_digest(text: str) -> str:
    digest = hashlib.sha256(SOURCE.read_bytes())  # the file as stored, as the test reads it
    for target in PICTURE.findall(text):
        digest.update((SOURCE.parent / target).read_bytes())
    return digest.hexdigest()


def render(text: str, out: Path) -> None:
    for tool in ("pandoc", CHROME):
        if not shutil.which(tool) and not Path(tool).exists():
            raise SystemExit(f"summary-pdf needs {Path(tool).name}")
    with tempfile.TemporaryDirectory(prefix="summary-pdf-") as tmp:
        work = Path(tmp)
        (work / "summary.md").write_text(wide_pictures(rewrite_links(text)))
        (work / "style.css").write_text(CSS)
        html = work / "summary.html"
        subprocess.run(
            [
                "pandoc",
                str(work / "summary.md"),
                "--from=gfm",
                "--to=html5",
                "--standalone",
                "--embed-resources",
                f"--resource-path={SOURCE.parent}",
                f"--css={work / 'style.css'}",
                "--metadata=pagetitle:Parcelo HR analytics: summary",
                f"--output={html}",
            ],
            check=True,
        )
        html.write_text(dashboard_pages(keep_footnotes_with_their_section(html.read_text())))
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                f"--user-data-dir={work / 'profile'}",
                "--no-pdf-header-footer",
                f"--print-to-pdf={out}",
                html.as_uri(),
            ],
            check=True,
            capture_output=True,
        )


def main() -> int:
    text = SOURCE.read_text()
    render(text, PDF)
    SHA.write_text(f"{sources_digest(text)}  deliverables/summary.md and its pictures\n")
    print(f"wrote {PDF.relative_to(ROOT)} ({PDF.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
