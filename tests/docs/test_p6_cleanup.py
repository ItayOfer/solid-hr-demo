"""P6-T5 acceptance: the cleanup in place (docs/phases/P6.md, T5.1; ADR-018).

Each check is its own test: the checks of what the cleanup changed, and the guards of what must
stay. Itay's quotes appear here only as (word count, SHA-256) pairs, never as text. No network.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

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

# Left out of every check here. Kept as written (ADR-018): the gate reports and evidence, the gate
# scripts, the generated ERD and semantic layer, P6's spec, ADR-017 and 018, and these two tests.
EXCLUDED = re.compile(
    r"^(docs/phases/P\d-gate\.md|docs/phases/P2-qa/|scripts/gates/gate_p\d\.py|docs/erd\.md"
    r"|semantic/|docs/phases/P6\.md|docs/decisions/ADR-01[78]-|tests/docs/test_p6_cleanup\.py"
    r"|tests/docs/test_p6_built\.py)"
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
        r"|release order)(?![A-Za-z])",
        re.I,
    ),
    re.compile(
        r"(?<![A-Za-z])(approved|accepted) by Itay(?![A-Za-z])"
        r"|(?<![A-Za-z])agreed with Itay(?![A-Za-z])",
        re.I,
    ),
    re.compile(
        r"(?<![A-Za-z])Itay (approved|accepted|agreed|chose|decided|reversed|asked|said|gave"
        r"|confirmed)(?![A-Za-z])",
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
# (path, a phrase unique to one rule, lower case) → reason. A hit is allowed only inside its
# phrase. A phrase that is no longer in its file fails `test_allow_list_is_current`.
ALLOWED = {
    ("docs/decisions/ADR-008-delivery-process.md", "the reviewer agent and itay's ok"): (
        "ADR-008's merge rule names who approves a merge; it is a rule, not a recorded approval"
    ),
    (
        "docs/decisions/ADR-008-delivery-process.md",
        "once, after itay's ok, before the pre-commit",
    ): (
        "ADR-008's initial-commit rule names who approves it; it is a rule, not a recorded approval"
    ),
}
METHOD = re.compile(r"^- \*\*Method:\*\* (token|OAuth|key pair|own connector)", re.M)
STATUS = re.compile(r"^- \*\*Status:\*\* Accepted, \d{4}-\d{2}-\d{2}", re.M)
LIST_LINE = re.compile(r"^\s*([-*+]|\d+\.)\s")
NOTE = re.compile(r"^(- \*\*Note:\*\* )?Edited for submission under ADR-018", re.M)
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
QUICKSTART_SHA = "afeb96795559bc68b4b0dbe4bb85ed593f70f6f48d480ba8eed7177dcc4350f0"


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


def lines_in(text: str, spans: list[tuple[int, int]]) -> list[tuple[int, str]]:
    """The lines of each (start, end) span of `text`, numbered as in the file."""
    out = []
    for start, end in spans:
        first = text.count("\n", 0, start) + 1
        out += [(first + i, line) for i, line in enumerate(text[start:end].split("\n"))]
    return out


def numbered(path: str) -> list[tuple[int, str]]:
    """The lines the checks read, with their line numbers in the file."""
    text = (ROOT / path).read_text(errors="replace")
    if path.startswith("evals/reports/"):  # only the hand-written summary is checked
        spans = [m.span(1) for m in REPORT_SUMMARY.finditer(text)]
        assert spans, f"{path}: the summary markers are missing"
        return lines_in(text, spans)
    return lines_in(text, [(0, len(text))])


def read(path: str) -> str:
    return "\n".join(line for _, line in numbered(path))


def spec_parts(path: str) -> list[tuple[int, str]]:
    """A phase spec's header rows (before the first `## `) and its "Handoff note" section."""
    text = (ROOT / path).read_text()
    head_end, handoff = text.find("\n## "), text.find("\n## Handoff note")
    assert head_end != -1 and handoff != -1, f"{path}: no sections, or no Handoff note"
    return lines_in(text, [(0, head_end), (handoff + 1, len(text))])


def approval_scope() -> dict[str, list[tuple[int, str]]]:
    scope = {}
    for path in text_files():
        if path.startswith("docs/decisions/ADR-") or path in (
            "docs/journal.md",
            "CHANGELOG.md",
            "README.md",
            "docs/phases/README.md",
        ):
            scope[path] = numbered(path)
        elif path.startswith("deliverables/") or OTHER_TEXT.match(path):
            scope[path] = numbered(path)
        elif re.fullmatch(r"docs/phases/P[0-5]\.md", path):
            scope[path] = spec_parts(path)
    return scope


def without_allowed(path: str, line: str) -> str:
    """The line with its allowed phrases blanked, so a hit counts only outside them."""
    for allowed_path, phrase in ALLOWED:
        if allowed_path == path:
            line = re.sub(re.escape(phrase), " ", line, flags=re.I)
    return line


# --- the quotes ---------------------------------------------------------------------------------


def test_quote_list_is_complete():
    assert len(QUOTES) == N_QUOTES


def test_quote_hashing_finds_a_fixture_phrase():
    phrase = "the cat sat on the mat"
    fixture = {(6, hashlib.sha256(normalise(phrase).encode()).hexdigest())}
    assert quote_hits('Notes: "The cat\nsat on - the MAT!" ok', fixture) == 1
    assert quote_hits("the cat sat on a mat", fixture) == 0


def test_no_quote_of_itay():
    found = [p for p in text_files() if quote_hits(read(p), QUOTES)]
    assert found == []


def test_no_quote_shapes():
    found = [
        f"{p}:{n}" for p in text_files() for n, line in numbered(p) if QUOTE_SHAPES.search(line)
    ]
    assert found == []


# --- approvals and dated attributions -----------------------------------------------------------


def test_no_recorded_approvals():
    found = []
    for path, lines in approval_scope().items():
        for n, line in lines:
            if any(p.search(without_allowed(path, line)) for p in APPROVALS):
                found.append(f"{path}:{n}")
    assert found == []


def test_approval_patterns_catch_italics():
    def hit(text):
        return any(p.search(text) for p in APPROVALS)

    assert hit("_Approved by Itay on 2026-12-03._")
    assert hit("_approved by Itay_")
    assert hit("Itay's OK")
    assert not hit("Itayofer")
    assert not hit("the reviewers approved it")


def test_no_dated_attributions():
    found = [
        p
        for p, lines in approval_scope().items()
        if DATED.search(normalise("\n".join(line for _, line in lines)))
    ]
    assert found == []


def test_allow_list_is_current():
    for path, phrase in ALLOWED:
        assert phrase in " ".join(read(path).lower().split()), f"stale allow-list entry: {phrase}"


# --- schedule and deadlines ---------------------------------------------------------------------


def test_no_schedule_in_prose():
    found = []
    for path in text_files():
        if not path.endswith((".md", ".yml")):
            continue
        for n, line in numbered(path):
            if any(p.search(line) for p in SCHEDULE):
                found.append(f"{path}:{n}")
    assert found == []


def test_no_trial_in_decision_records():
    found = [
        p
        for p in text_files()
        if p.startswith("docs/decisions/") and re.search(r"\btrial\b", read(p), re.I)
    ]
    assert found == []


@pytest.mark.parametrize("path", ["docs/gates.md", "docs/phases/README.md"])
def test_gates_and_phases_readme_have_no_schedule(path):
    text = read(path)
    assert not re.search(rf"\b{WEEKDAY}\b", text, re.I), "a weekday"
    assert not re.search(r"\b\d{1,2}:\d{2}\b", text), "a clock time"
    for phrase in ("Phase, day", "When time runs short", "roadmap.png"):
        assert phrase not in text, phrase


def test_roadmap_png_removed():
    assert not (ROOT / "docs" / "phases" / "roadmap.png").exists()


# --- the decision records -----------------------------------------------------------------------


def decision_records() -> list[Path]:
    return sorted(
        p for p in (ROOT / "docs" / "decisions").glob("ADR-0*.md") if p.name[4:7] != "000"
    )


def test_status_lines_are_accepted_with_a_date():
    assert [int(p.name[4:7]) for p in decision_records()] == list(range(1, 19))
    for path in decision_records():
        lines = [line for line in path.read_text().splitlines() if line.startswith("- **Status:**")]
        assert lines and STATUS.match(lines[0]), path.name
        assert "itay" not in lines[0].lower(), path.name


def test_edited_records_carry_the_note():
    for path in decision_records():
        if int(path.name[4:7]) <= 16:
            assert NOTE.search(path.read_text()), path.name


def test_adr001_renamed():
    assert (ROOT / "docs" / "decisions" / "ADR-001-scope.md").exists()
    assert not (ROOT / "docs" / "decisions" / "ADR-001-scope-three-tiers.md").exists()


# --- the journal --------------------------------------------------------------------------------


def test_journal_format():
    text = read("docs/journal.md")
    assert not re.search(r"\b\d{1,2}:\d{2}\b", text), "a clock time"
    headings = re.findall(r"^## (.*)$", text, re.M)
    assert [h.split(" ", 1)[0] for h in headings] == [f"P{i}" for i in range(7)], headings
    for section in re.split(r"^## .*$", text, flags=re.M):  # the text before P0 too
        dates = []
        for line in section.splitlines():
            if LIST_LINE.match(line):  # any list line, nested or not, must be a dated entry
                m = re.match(r"- (\d{4}-\d{2}-\d{2}): ", line)
                assert m, line[:40]
                dates.append(date.fromisoformat(m[1]))
        assert dates == sorted(dates), "dates go backwards under a heading"


# --- Solid, the needs list, G12, what T4 made untrue -------------------------------------------


@pytest.mark.parametrize("path", SOLID_PATHS)
def test_no_solid(path):
    assert (ROOT / path).exists(), path
    assert not re.search(r"\bSolid\b", (ROOT / path).read_text()), path


@pytest.mark.parametrize("path", SOLID_CLEAN)
def test_no_solid_stays(path):
    assert not re.search(r"\bSolid\b", (ROOT / path).read_text()), path


def test_no_solid_in_decision_records():
    found = [
        str(p.relative_to(ROOT))
        for p in sorted((ROOT / "docs" / "decisions").glob("*.md"))
        if not p.name.startswith("ADR-018-") and re.search(r"\bSolid\b", p.read_text())
    ]
    assert found == []


def test_needs_list_is_gone():
    assert not (ROOT / "docs" / "process" / "needs-from-you.md").exists()
    found = [p for p in text_files() if LIVING.match(p) and "needs-from-you" in read(p)]
    assert found == []


def test_g12_holds_itays_last_steps():
    cards = sorted(str(p.relative_to(ROOT)) for p in (ROOT / ".claude" / "agents").glob("*.md"))
    for path in (*G12_FILES, *cards):
        lines = read(path).splitlines()
        assert any("G12" in line and "docs/gates.md" in line for line in lines), path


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
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}  # this tree only
    out = subprocess.run(
        ["bash", "scripts/hooks/session-context.sh"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
    ).stdout
    assert "Traceability" in out and "Current phase" in out


def test_what_past_gates_read_stays():
    assert "whole-history average" in read("docs/gates.md")
    assert len(METHOD.findall(read("docs/decisions/ADR-005-tableau-sign-in-order.md"))) == 1
