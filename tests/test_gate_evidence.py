"""The gate report's recorded evidence (found by the P0 exit audit): each row must show enough output
to support its claim, such as all 8 doctor lines, both sf-ping runs, and every scan count."""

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


def test_empty_output_is_labelled() -> None:
    assert gate_p0.short("") == "(no output)"
