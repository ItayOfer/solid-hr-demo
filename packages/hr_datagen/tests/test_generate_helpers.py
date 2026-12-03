"""Unit tests for the generator's small helpers (no generation run needed)."""

import copy
import datetime as dt
from pathlib import Path

import pytest
from hr_datagen import dates as D
from hr_datagen.daily import Daily, week_of
from hr_datagen.generate import prepare
from hr_datagen.identity import assign_ids
from hr_datagen.marts import last_sunday, streak
from hr_datagen.people import Careers, pct_e4
from hr_datagen.spec import load
from hr_datagen.story import Story


def test_whole_months_counts_complete_months() -> None:
    assert D.whole_months(dt.date(2023, 1, 15), dt.date(2025, 1, 14)) == 23
    assert D.whole_months(dt.date(2023, 1, 15), dt.date(2025, 1, 15)) == 24
    assert D.whole_months(dt.date(2023, 1, 31), dt.date(2023, 2, 28)) == 1  # February ran out
    assert D.whole_months(dt.date(2024, 1, 30), dt.date(2024, 2, 29)) == 1
    assert D.whole_months(dt.date(2024, 1, 31), dt.date(2024, 2, 28)) == 0  # not its last day
    assert D.whole_months(dt.date(2024, 1, 31), dt.date(2024, 3, 30)) == 1
    assert D.whole_months(dt.date(2024, 1, 31), dt.date(2024, 3, 31)) == 2
    assert D.whole_months(dt.date(2023, 1, 31), dt.date(2023, 1, 31)) == 0
    assert D.whole_months(dt.date(2023, 5, 1), dt.date(2023, 4, 30)) == 0


def test_whole_months_neither_skips_nor_repeats_at_month_ends() -> None:
    """Read at each month end (the last employed day of a full month), the count goes 0, 1, 2,
    ... from the start's month, whatever the start day, the 29th to 31st included; and within a
    month it never falls as the day moves on."""
    start = dt.date(2023, 1, 1)
    while start <= dt.date(2024, 12, 31):
        month = start.replace(day=1)
        series = [D.whole_months(start, D.month_end(D.add_months(month, i))) for i in range(30)]
        assert series == list(range(30)), (start, series)
        day, previous = start, 0
        while day <= D.month_end(D.add_months(month, 3)):
            value = D.whole_months(start, day)
            assert previous <= value <= previous + 1, (start, day)
            day, previous = day + D.DAY, value
        start += D.DAY


def test_public_holidays_stop_at_thanksgiving_2026() -> None:
    holidays = D.public_holidays()
    assert 150 <= len(holidays) <= 200
    assert max(holidays) == dt.date(2026, 11, 26)
    assert holidays[dt.date(2021, 12, 31)] == "New Year's Day (observed)"
    assert dt.date(2020, 6, 19) not in holidays  # Juneteenth from 2021
    assert holidays[dt.date(2025, 6, 19)] == "Juneteenth"


def test_pay_change_rounds_half_away_from_zero() -> None:
    assert pct_e4(100000, 103800) == 380
    assert pct_e4(30000, 30001) == 0  # 0.0000333
    assert pct_e4(20000, 20001) == 1  # 0.00005 rounds up
    assert pct_e4(20000, 19999) == -1  # -0.00005 rounds away from zero
    assert pct_e4(20001, 20000) == 0  # -0.0000499975


def test_streak_counts_back_from_the_last_full_week() -> None:
    friday = dt.date(2025, 1, 31)
    assert last_sunday(friday) == dt.date(2025, 1, 26)
    assert last_sunday(dt.date(2025, 1, 26)) == dt.date(2025, 1, 26)
    last_week = week_of(dt.date(2025, 1, 20).toordinal())
    weeks = {last_week - i: 30 for i in range(7)}  # 1.5 hours in each of 7 weeks
    assert streak(weeks, friday) == 7
    weeks[last_week - 3] = 19  # 0.95 hours breaks the run
    assert streak(weeks, friday) == 3
    assert streak({}, friday) == 0
    assert streak({1: 40}, dt.date(2023, 1, 8)) == 1  # the first full week of data
    assert streak({0: 40}, dt.date(2023, 1, 1)) == 0  # weeks before 2 January 2023 never count


SCENARIO = Path(__file__).resolve().parents[3] / "spec" / "scenario.yml"


def scenario() -> dict:
    return copy.deepcopy(load(SCENARIO))


def test_story_fails_loudly_on_a_missing_number() -> None:
    changed = scenario()
    changed["rates"] = [r for r in changed["rates"] if r["id"] != "absence_rate_weekly"]
    with pytest.raises(AssertionError, match="absence_rate_weekly"):
        Story(changed)
    changed = scenario()
    changed["planted_facts"] = [
        f for f in changed["planted_facts"] if f["id"] != "transfers_into_ai_team"
    ]
    with pytest.raises(KeyError):
        Careers(changed, changed["seed"])


def test_scenario_values_drive_the_simulation() -> None:
    changed = scenario()
    changed["key_people"][0]["employee_id"] = 4100
    for event in changed["events"]:
        if event["id"] == "north_planner_live":
            event["date"] = dt.date(2024, 9, 2)
    careers = Careers(changed, changed["seed"])
    careers.run()
    assign_ids(careers, changed["seed"])
    assert careers.key_person is not None and careers.key_person.employee_id == 4100
    daily = Daily(careers, changed["seed"])
    assert daily.planner[1] == dt.date(2024, 9, 2).toordinal()
    assert careers.freeze[1] == dt.date(2026, 1, 4)


def test_prepare_replaces_only_earlier_output(tmp_path: Path) -> None:
    (tmp_path / "old.csv").write_text("x\n")
    (tmp_path / "truth.json").write_text("{}\n")
    assert prepare(tmp_path) is None
    assert list(tmp_path.iterdir()) == []
    (tmp_path / "notes.txt").write_text("keep me\n")
    assert prepare(tmp_path) is not None
    assert (tmp_path / "notes.txt").exists()
