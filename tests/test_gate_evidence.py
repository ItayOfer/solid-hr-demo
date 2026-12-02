"""The gate report's recorded evidence (found by the P0 exit audit): each row must show enough
output to support its claim, such as all 8 doctor lines, both sf-ping runs, and every scan count."""

from gates import gate_p0


def test_keeps_full_output_of_moderate_length() -> None:
    # T4.1 records two sf-ping runs: 2 status lines + 2 x 6 lines = 14 lines, all needed.
    text = "\n".join(f"line {n}" for n in range(1, 15))
    kept = gate_p0.short(text).splitlines()
    assert kept == [f"line {n}" for n in range(1, 15)]


def test_long_output_keeps_its_start_and_end_and_says_what_was_cut() -> None:
    text = "\n".join(f"line {n}" for n in range(1, 41))
    kept = gate_p0.short(text).splitlines()
    assert kept[0] == "line 1"  # the status line a row's check writes first
    assert kept[-1] == "line 40"
    assert any("omitted" in entry for entry in kept)
    assert len(kept) < 40


def test_cut_starts_just_above_eighteen_lines() -> None:
    eighteen = "\n".join(f"line {n}" for n in range(1, 19))
    nineteen = "\n".join(f"line {n}" for n in range(1, 20))
    assert len(gate_p0.short(eighteen).splitlines()) == 18
    assert "1 lines omitted" in gate_p0.short(nineteen)


def test_omission_note_is_never_a_summary_row() -> None:
    import re

    text = "\n".join(f"T3.{n} pass  looks like a row" for n in range(1, 41))
    notes = [e for e in gate_p0.short(text).splitlines() if "omitted" in e]
    assert notes and not any(re.match(r"^T[1-9]\.[0-9]+ (pass|fail)", e) for e in notes)


def test_empty_output_is_labelled() -> None:
    assert gate_p0.short("") == "(no output)"
