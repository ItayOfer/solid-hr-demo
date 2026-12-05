"""P6-T3 acceptance: ADR-017's allowance in `make scan-identifiers`, on fakes (docs/phases/P6.md).

`scan_identifiers.site_problems(site, summary, pdf)` returns the problems with the Tableau site
content URL: it must be set; it must appear exactly twice in the summary's text, each time inside
one of the two dashboard links; and in the PDF only inside those same link strings. No network, no
`.env`: the site value here is a fake.
"""

from __future__ import annotations

import pytest

T3 = pytest.mark.xfail(strict=True, reason="P6-T3 adds site_problems; its PR removes this mark")

SITE = "acmehrsite"
HOST = "https://eu-west-1a.online.tableau.com"
LINK_A = f"{HOST}/t/{SITE}/views/ParceloHRdashboards/Attendanceandovertimeanomalies"
LINK_B = f"{HOST}/t/{SITE}/views/ParceloHRdashboards/Retentionandturnoverrisk"
SUMMARY = f"""# Summary

## D2 Dashboards

[Open the dashboard]({LINK_A})

[Open the dashboard]({LINK_B})
"""
PDF = (
    b"%PDF-1.4\n1 0 obj << /Type /Annot /A << /URI (" + LINK_A.encode() + b") >> >>\n"
    b"2 0 obj << /Type /Annot /A << /URI (" + LINK_B.encode() + b") >> >>\n%%EOF\n"
)


def problems(site: str | None, summary: str = SUMMARY, pdf: bytes = PDF) -> list[str]:
    from gates.scan_identifiers import site_problems

    return site_problems(site, summary, pdf)


@T3
def test_right_summary_and_pdf_pass():
    assert problems(SITE) == []


@T3
def test_case_is_ignored_for_the_allowed_links():
    assert problems(SITE.upper()) == []


@T3
def test_a_third_match_in_the_summary_fails():
    assert problems(SITE, SUMMARY + f"\nOur site is {SITE}.\n")


@T3
def test_a_match_moved_out_of_a_link_fails():
    moved = SUMMARY.replace(f"({LINK_B})", f"({HOST}/views/x/y) on {SITE}")
    assert moved.lower().count(SITE) == 2
    assert problems(SITE, moved)


@T3
def test_a_third_link_fails():
    extra = SUMMARY + f"\n[Other]({HOST}/t/{SITE}/views/Other/Sheet)\n"
    assert problems(SITE, extra)


@T3
def test_a_stray_match_in_the_pdf_fails():
    assert problems(SITE, SUMMARY, PDF + f"(Site: {SITE}) Tj\n".encode())


@T3
@pytest.mark.parametrize("site", ["", None, "   "], ids=["empty", "missing", "blank"])
def test_an_unset_site_fails(site):
    found = problems(site)
    assert found and all(SITE not in p for p in found)


@T3
def test_count_tracked_counts_other_files_and_leaves_out_the_summary(tmp_path):
    import subprocess

    from gates.scan_identifiers import count_tracked

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / "deliverables").mkdir()
    (tmp_path / "deliverables" / "summary.md").write_text(SUMMARY)
    (tmp_path / "deliverables" / "summary.pdf").write_bytes(PDF)
    (tmp_path / "notes.md").write_text(f"see {SITE}\n")
    (tmp_path / "deliverables" / "other.md").write_text(f"also {SITE}\n")
    git("add", "-A")
    excluded = {"deliverables/summary.md", "deliverables/summary.pdf"}
    assert count_tracked([SITE], root=tmp_path, exclude=excluded) == 2  # only the two are left out
    (tmp_path / "notes.md").write_text("nothing here\n")
    (tmp_path / "deliverables" / "other.md").write_text("nothing here\n")
    git("add", "-A")
    assert count_tracked([SITE], root=tmp_path, exclude=excluded) == 0


@T3
def test_count_release_notes():
    from gates.scan_identifiers import count_release_notes

    assert count_release_notes([SITE], ["v0.1.0 notes", f"links to {SITE.upper()}"]) == 1
    assert count_release_notes([SITE], ["nothing", ""]) == 0
