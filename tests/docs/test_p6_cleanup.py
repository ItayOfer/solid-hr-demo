"""P6-T5 acceptance: the cleanup in place (docs/phases/P6.md, T5.1; ADR-018).

Each check is its own test. The checks of what the cleanup changes are marked
`xfail(strict=True)` until `docs/p6-cleanup` lands; the guards of what must stay already pass and
are unmarked. Itay's quotes appear here only as (word count, SHA-256) pairs, never as text. No
network.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
T5 = pytest.mark.xfail(strict=True, reason="P6-T5's cleanup PR removes this mark")

# The 12 quotes of the private inventory's numbered "Quotes" section, normalised: lower case,
# every character outside [a-z0-9] a space, spaces collapsed. Never the quotes themselves.
QUOTES = {
    (3, "d358f94cb093b38578296f7cbc63a6d2df35c1d87e60da2ddf398c5836e58aae"),
    (3, "9ca0ba8fab58a6e2b8088a5fd7e9cc402585721618b1ee500963fbd2ce814244"),
    (13, "3273307fedfbe97f307304e3505c2deb936aea3b3ecf302556bfd9a77418d13a"),
    (5, "f4c8c73e1342cd0738aed9c8be5f71df5db48a13ef8b2a976bd4cab5e18c6120"),
    (3, "2b66dbb6d4b4d5155ba8623e2fa8470ab7928a1119cf0e886d3474cf656563f5"),
    (3, "0cc5fe10f3de21c14e73563acbe8c65c9fddcef110dc708905cd5edf34ac3aba"),
    (3, "3e8502e108431fe964a3508010f5dadf26ce3411a1084211f35c1d0d42dd68ef"),
    (21, "5b747784c826c90dc8aa80b6e130759074191ae55b737aeabf15b3a95e9f3935"),
    (51, "68c6e36dd7046b3fac2a5b083466551aa431cd26f1ba38e6bcf3c65c1260ebe9"),
    (17, "912b6add2ec9c4cde56f9c74477a1f32f69d0d6cffe80092058653b57e588821"),
    (3, "c6eebf83ab7597b79025b868fb123eae0767cacba725125f08f60152fa93bb43"),
    (3, "5b77790757fdc73d479557cb1cd3816c6d5cce9e812cc6dc3459df3634d75c43"),
}
N_QUOTES = 12

# Kept as written (ADR-018): left out of every check here.
EXCLUDED = re.compile(
    r"^(docs/phases/P\d-gate\.md|docs/phases/P2-qa/|scripts/gates/gate_p\d\.py|docs/erd\.md"
    r"|semantic/|docs/phases/P6\.md|docs/decisions/ADR-01[78]-|tests/docs/test_p6_cleanup\.py"
    r"|tests/docs/test_p6_built\.py|uv\.lock|tableau/xsd/)"
)
REPORT_SUMMARY = re.compile(r"<!-- summary:.*?-->(.*?)<!-- /summary -->", re.S)
LIVING = re.compile(
    r"^(README\.md|AGENTS\.md|CHANGELOG\.md|deliverables/|docs/process/|docs/agents/|docs/gates\.md"
    r"|docs/traceability\.md|docs/phases/README\.md|docs/journal\.md|\.claude/|\.github/"
    r"|scripts/hooks/|\.gitignore)"
)
OTHER_TEXT = re.compile(r"^(\.gitignore|tableau/|scripts/tab/|packages/|tests/|spec/|evals/)")

APPROVALS = [
    re.compile(
        r"Itay's (OK|go|call|choice|decision|order|word|request|reversal|confirmation"
        r"|release order)\b",
        re.I,
    ),
    re.compile(r"\b(approved|accepted) by Itay\b|\bagreed with Itay\b", re.I),
    re.compile(
        r"\bItay (approved|accepted|agreed|chose|decided|reversed|asked|said|gave|confirmed)\b",
        re.I,
    ),
]
DATED = re.compile(r"\bitay( s)?( [a-z0-9]+){0,6} \d{1,2} december\b")
QUOTE_SHAPES = re.compile(r'\bItay\b: "|\bItay\b[^"\n]{0,60}\("')
WEEKDAY = r"(mon|tue|wed|thu|fri|sat|sun)(day|sday|nesday|rsday|urday)?"
SCHEDULE = [
    re.compile(r"trial (ends|ended|started|lasts)", re.I),
    re.compile(r"16 December|go/no-go|\btiers?\b|\bhours? left\b|\bGB free\b", re.I),
    re.compile(r"Claude (usage|limit)|weekly limit|\b\d+% used", re.I),
    re.compile(r"expires\W*\(?(about|around)", re.I),
    re.compile(rf"\b{WEEKDAY}\b,? (morning|afternoon|evening|night|noon)\b", re.I),
    re.compile(rf"\b{WEEKDAY}\b,? \d{{1,2}} December\b", re.I),
]
# (path, exact match, lower case) → reason. A stale entry fails `test_allow_list_is_current`.
ALLOWED = {
    ("docs/decisions/ADR-008-delivery-process.md", "itay's ok"): "ADR-008's rules on who "
    "approves a merge and the initial commit name the role, not a recorded approval",
}
STATUS = re.compile(r"^- \*\*Status:\*\* Accepted, \d{4}-\d{2}-\d{2}", re.M)
NOTE = "Edited for submission under ADR-018"
UNTRUE = re.compile(r"stay published|published as views|\b19 views\b", re.I)
UNTRUE_PATHS = (
    "docs/decisions/ADR-014-tableau-data-model.md",
    "tableau/README.md",
    "docs/phases/P3.md",
    "docs/phases/P4.md",
)
SOLID_CLEAN = ("README.md", "deliverables/summary.md")  # clean today: guards
SOLID_PATHS = (
    "docs/architecture.md",
    "docs/how-it-was-built.md",
    "scripts/docs/architecture_image.py",
    "scripts/docs/process_image.py",
)
G12_FILES = (
    "AGENTS.md",
    "docs/process/phase-transition.md",
    ".claude/skills/phase-transition/SKILL.md",
    ".github/ISSUE_TEMPLATE/task.md",
    "scripts/hooks/session-context.sh",
)
QUICKSTART_SHA = "62287c3af84e7dd372488d2f43fb0a19d62a14dc896161e5b6113aafc68919ee"


def normalise(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]", " ", text.lower()).split())


def quote_hits(text: str, quotes: set[tuple[int, str]]) -> int:
    tokens, found = normalise(text).split(), 0
    for size in {n for n, _ in quotes}:
        wanted = {h for n, h in quotes if n == size}
        for i in range(len(tokens) - size + 1):
            found += hashlib.sha256(" ".join(tokens[i : i + size]).encode()).hexdigest() in wanted
    return found


def text_files() -> list[str]:
    out = subprocess.run(
        ["git", "grep", "-I", "-l", ""], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [p for p in out.split() if not EXCLUDED.match(p) and (ROOT / p).exists()]


def read(path: str) -> str:
    text = (ROOT / path).read_text(errors="replace")
    if path.startswith("evals/reports/"):  # only the hand-written summary is checked
        return "\n".join(REPORT_SUMMARY.findall(text))
    return text


def spec_parts(path: str) -> str:
    """A phase spec's header rows (before the first `## `) and its "Handoff note" section."""
    text = read(path)
    head = text.split("\n## ", 1)[0]
    handoff = text.split("\n## Handoff note", 1)[1] if "\n## Handoff note" in text else ""
    return head + "\n" + handoff


def approval_scope() -> dict[str, str]:
    scope = {}
    for path in text_files():
        if path.startswith("docs/decisions/ADR-") or path in (
            "docs/journal.md",
            "CHANGELOG.md",
            "README.md",
            "docs/phases/README.md",
        ):
            scope[path] = read(path)
        elif path.startswith("deliverables/") or OTHER_TEXT.match(path):
            scope[path] = read(path)
        elif re.fullmatch(r"docs/phases/P[0-5]\.md", path):
            scope[path] = spec_parts(path)
    return scope


def unallowed(path: str, found: str) -> bool:
    return (path, found.lower()) not in ALLOWED


# --- the quotes ---------------------------------------------------------------------------------


def test_quote_list_is_complete():
    assert len(QUOTES) == N_QUOTES


def test_quote_hashing_finds_a_fixture_phrase():
    phrase = "the cat sat on the mat"
    fixture = {(6, hashlib.sha256(normalise(phrase).encode()).hexdigest())}
    assert quote_hits('Notes: "The cat\nsat on - the MAT!" ok', fixture) == 1
    assert quote_hits("the cat sat on a mat", fixture) == 0


@T5
def test_no_quote_of_itay():
    found = [p for p in text_files() if quote_hits(read(p), QUOTES)]
    assert found == []


@T5
def test_no_quote_shapes():
    found = [
        f"{p}:{n}"
        for p in text_files()
        for n, line in enumerate(read(p).splitlines(), 1)
        if QUOTE_SHAPES.search(line)
    ]
    assert found == []


# --- approvals and dated attributions -----------------------------------------------------------


@T5
def test_no_recorded_approvals():
    found = []
    for path, text in approval_scope().items():
        for n, line in enumerate(text.splitlines(), 1):
            for pattern in APPROVALS:
                for m in pattern.finditer(line):
                    if unallowed(path, m[0]):
                        found.append(f"{path}:{n}")
    assert found == []


@T5
def test_no_dated_attributions():
    found = [p for p, text in approval_scope().items() if DATED.search(normalise(text))]
    assert found == []


def test_allow_list_is_current():
    for path, match in ALLOWED:
        text = read(path).lower()
        assert match in text, f"stale allow-list entry: {path}"


# --- schedule and deadlines ---------------------------------------------------------------------


@T5
def test_no_schedule_in_prose():
    found = []
    for path in text_files():
        if not path.endswith((".md", ".yml")):
            continue
        for n, line in enumerate(read(path).splitlines(), 1):
            if any(p.search(line) for p in SCHEDULE):
                found.append(f"{path}:{n}")
    assert found == []


@T5
def test_no_trial_in_decision_records():
    found = [
        p
        for p in text_files()
        if p.startswith("docs/decisions/") and re.search(r"\btrial\b", read(p), re.I)
    ]
    assert found == []


@T5
@pytest.mark.parametrize("path", ["docs/gates.md", "docs/phases/README.md"])
def test_gates_and_phases_readme_have_no_schedule(path):
    text = read(path)
    assert not re.search(rf"\b{WEEKDAY}\b", text, re.I), "a weekday"
    assert not re.search(r"\b\d{1,2}:\d{2}\b", text), "a clock time"
    for phrase in ("Phase, day", "When time runs short", "roadmap.png"):
        assert phrase not in text, phrase


@T5
def test_roadmap_png_removed():
    assert not (ROOT / "docs" / "phases" / "roadmap.png").exists()


# --- the decision records -----------------------------------------------------------------------


def decision_records() -> list[Path]:
    return sorted(
        p for p in (ROOT / "docs" / "decisions").glob("ADR-0*.md") if p.name[4:7] != "000"
    )


@T5
def test_status_lines_are_accepted_with_a_date():
    for path in decision_records():
        lines = [line for line in path.read_text().splitlines() if line.startswith("- **Status:**")]
        assert lines and STATUS.match(lines[0]), path.name
        assert "itay" not in lines[0].lower(), path.name


@T5
def test_edited_records_carry_the_note():
    for path in decision_records():
        if int(path.name[4:7]) <= 16:
            assert NOTE in path.read_text(), path.name


@T5
def test_adr001_renamed():
    assert (ROOT / "docs" / "decisions" / "ADR-001-scope.md").exists()
    assert not (ROOT / "docs" / "decisions" / "ADR-001-scope-three-tiers.md").exists()


# --- the journal --------------------------------------------------------------------------------


@T5
def test_journal_format():
    text = read("docs/journal.md")
    assert not re.search(r"\b\d{1,2}:\d{2}\b", text), "a clock time"
    headings = re.findall(r"^## (P\d)\b", text, re.M)
    assert headings == [f"P{i}" for i in range(7)], headings
    for section in re.split(r"^## P\d.*$", text, flags=re.M)[1:]:
        dates = []
        for line in section.splitlines():
            if line.startswith("- "):
                m = re.match(r"- (\d{4}-\d{2}-\d{2}): ", line)
                assert m, line[:40]
                dates.append(date.fromisoformat(m[1]))
        assert dates == sorted(dates), "dates go backwards under a heading"


# --- Solid, the needs list, G12, what T4 made untrue -------------------------------------------


@T5
@pytest.mark.parametrize("path", SOLID_PATHS)
def test_no_solid(path):
    assert (ROOT / path).exists(), path
    assert not re.search(r"\bSolid\b", (ROOT / path).read_text()), path


@pytest.mark.parametrize("path", SOLID_CLEAN)
def test_no_solid_stays(path):
    assert not re.search(r"\bSolid\b", (ROOT / path).read_text()), path


@T5
def test_needs_list_is_gone():
    assert not (ROOT / "docs" / "process" / "needs-from-you.md").exists()
    found = [p for p in text_files() if LIVING.match(p) and "needs-from-you" in read(p)]
    assert found == []


@T5
def test_g12_holds_itays_last_steps():
    cards = sorted(str(p.relative_to(ROOT)) for p in (ROOT / ".claude" / "agents").glob("*.md"))
    for path in (*G12_FILES, *cards):
        lines = read(path).splitlines()
        assert any("G12" in line and "docs/gates.md" in line for line in lines), path


@T5
def test_what_t4_made_untrue_is_gone():
    paths = [*UNTRUE_PATHS, *(p for p in text_files() if p.startswith("tableau/guide/"))]
    found = [p for p in paths if UNTRUE.search(read(p))]
    assert found == []
    assert "drafts until" not in read("docs/architecture.md")


# --- guards: what must stay (unmarked) ----------------------------------------------------------


@pytest.mark.parametrize(
    "path", ["AGENTS.md", "docs/agents/reviewer.md", "docs/agents/docs-writer.md"]
)
def test_adr017_pointers_stay(path):
    assert "ADR-017" in read(path)


def test_quickstart_block_unchanged():
    text = read("README.md")
    start = text.index("<!-- quickstart:start -->")
    end = text.index("<!-- quickstart:end -->") + len("<!-- quickstart:end -->")
    assert hashlib.sha256(text[start:end].encode()).hexdigest() == QUICKSTART_SHA


def test_session_hook_keeps_what_ci_reads():
    out = subprocess.run(
        ["bash", "scripts/hooks/session-context.sh"], cwd=ROOT, capture_output=True, text=True
    ).stdout
    assert "Traceability" in out and "Current phase" in out


def test_what_past_gates_read_stays():
    assert "whole-history average" in read("docs/gates.md")
    assert "**Method:**" in read("docs/decisions/ADR-005-tableau-sign-in-order.md")
