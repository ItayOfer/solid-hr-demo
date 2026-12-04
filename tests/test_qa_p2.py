"""Unit tests for the G5 evidence script (scripts/qa): Markdown, sample picking, history choice.
No Snowflake: a fake cursor stands in."""

import datetime as dt
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "qa"))
import p2_charts  # noqa: E402
import p2_lib  # noqa: E402


class FakeCursor:
    """Records each statement and answers with the next prepared (columns, rows)."""

    def __init__(self, answers: list[tuple[list[str], list[tuple]]]) -> None:
        self.answers = list(answers)
        self.statements: list[str] = []
        self.description: list[tuple[str]] = []
        self._rows: list[tuple] = []

    def execute(self, sql: str) -> None:
        self.statements.append(sql)
        columns, self._rows = self.answers.pop(0)
        self.description = [(c.upper(),) for c in columns]

    def fetchall(self) -> list[tuple]:
        return self._rows


def test_cell_escapes_pipes_and_line_breaks() -> None:
    assert p2_lib.cell("a|b") == "a\\|b"
    assert p2_lib.cell("two\nlines") == "two lines"


def test_cell_formats_nulls_dates_and_numbers() -> None:
    assert p2_lib.cell(None) == "NULL"
    assert p2_lib.cell(True) == "true"
    assert p2_lib.cell(dt.date(2025, 2, 26)) == "2025-02-26"
    assert p2_lib.cell(Decimal("12.50")) == "12.50"
    assert p2_lib.cell(0.0125) == "0.0125"


def test_md_table_shape() -> None:
    text = p2_lib.md_table(["a", "b"], [(1, "x|y"), (2, None)])
    assert text.splitlines() == ["| a | b |", "| --- | --- |", "| 1 | x\\|y |", "| 2 | NULL |"]


def test_sample_sql_is_a_seeded_hash_of_the_key() -> None:
    sql = p2_lib.sample_sql(
        "core_leave_requests", ["leave_request_id", "note"], ["leave_request_id"], 20
    )
    assert "md5(concat('p2-qa-sample:core_leave_requests:'" in sql
    assert "cast(leave_request_id as varchar)" in sql
    assert "limit 20" in sql
    assert sql.rstrip().endswith("order by leave_request_id")
    # Same inputs, same SQL: the same rows every run.
    assert sql == p2_lib.sample_sql(
        "core_leave_requests", ["leave_request_id", "note"], ["leave_request_id"], 20
    )


def test_sample_sql_hashes_every_column_of_a_composite_key() -> None:
    sql = p2_lib.sample_sql(
        "core_department_budgets",
        ["department_id", "month_start_date"],
        ["department_id", "month_start_date"],
        20,
    )
    assert "cast(department_id as varchar)" in sql and "cast(month_start_date as varchar)" in sql


def test_small_table_is_shown_whole() -> None:
    table = {"columns": [{"name": "site_id"}], "primary_key": ["site_id"], "comment": "Sites."}
    cur = FakeCursor([(["n"], [(4,)]), (["site_id"], [("a",), ("b",), ("c",), ("d",)])])
    page = p2_lib.sample_page(cur, "core_sites", table)
    assert "every row (4)" in page
    assert "limit 4" in cur.statements[1]
    assert page.count("\n| ") == 2 + 4  # header and rule rows, then four data rows


def test_big_table_shows_twenty_rows() -> None:
    table = {"columns": [{"name": "id"}], "primary_key": ["id"], "comment": ""}
    cur = FakeCursor([(["n"], [(1000,)]), (["id"], [(i,) for i in range(20)])])
    page = p2_lib.sample_page(cur, "core_t", table)
    assert "20 of 1,000 rows" in page
    assert "limit 20" in cur.statements[1]


def test_south_leaver_query_follows_the_criteria() -> None:
    sql = p2_lib.SOUTH_LEAVER_SQL
    for part in (
        "l.manager_employee_id = 4012",
        "l.site_id = 'south'",
        "is_voluntary_exit",
        "date '2025-01-01' and date '2025-02-28'",
        "current_overtime_streak_weeks >= 6",
        "months_since_last_promotion >= 24",
        "order by l.employee_id",
    ):
        assert part in sql


def test_ai_move_and_north_queries_follow_the_criteria() -> None:
    assert "from_department_id = 'customer_support'" in p2_lib.AI_MOVE_SQL
    assert "to_department_id = 'ai_automation'" in p2_lib.AI_MOVE_SQL
    assert "pay_change_pct > 0" in p2_lib.AI_MOVE_SQL
    assert "site_id = 'north' and pay_basis = 'hourly'" in p2_lib.NORTH_PLANNER_SQL
    assert "having count(*) = 36" in p2_lib.NORTH_PLANNER_SQL


def test_pick_employee_takes_the_first_row_or_stops() -> None:
    assert (
        p2_lib.pick_employee(FakeCursor([(["employee_id"], [(1781,), (2787,)])]), "q", "x") == 1781
    )
    with pytest.raises(SystemExit):
        p2_lib.pick_employee(FakeCursor([(["employee_id"], [])]), "q", "the leaver")


def test_person_queries_are_ordered_and_leave_contact_details_out() -> None:
    queries = p2_lib.person_queries(1781)
    assert len(queries) == 6
    for title, sql in queries:
        assert "1781" in sql
        assert "order by" in sql or title.startswith("Profile")
        for secret in ("email", "phone_number", "home_address"):
            assert secret not in sql


def test_role_picks_the_article() -> None:
    assert p2_lib.role("Lead fulfilment associate") == "a lead fulfilment associate"
    assert p2_lib.role("AI automation engineer") == "an AI automation engineer"


def test_month_mean_groups_weeks_by_their_monday() -> None:
    weeks = [
        (dt.date(2025, 3, 31), 0.04),
        (dt.date(2025, 4, 7), 0.02),
        (dt.date(2025, 4, 14), 0.04),
    ]
    assert p2_charts.month_mean(weeks) == [
        (dt.date(2025, 3, 1), 0.04),
        (dt.date(2025, 4, 1), pytest.approx(0.03)),
    ]


def test_grouped_sql_adds_a_group_by_to_a_glossary_metric() -> None:
    sql = p2_charts.grouped_sql(
        "sick_days_per_employee_month", {"site_id": "south"}, ["month_start_date"]
    )
    assert sql.startswith("select month_start_date, cast(sum(sick_leave_days)")
    assert sql.endswith("group by 1 order by 1")
    with pytest.raises(ValueError):
        p2_charts.grouped_sql("absence_rate_weekly", {}, ["x"])


def test_weekly_absence_sql_gives_one_rate_per_week() -> None:
    sql = p2_charts.weekly_absence_sql("illness_absence_rate_weekly", {"site_id": "north"})
    assert sql.startswith("select week_start_date, avg(absent) from (")
    assert sql.endswith("group by week_start_date order by week_start_date")


def test_tables_with_the_same_integer_keys_pick_different_ids() -> None:
    one = p2_lib.sample_sql("core_assignments", ["id"], ["id"], 20)
    two = p2_lib.sample_sql("core_compensation", ["id"], ["id"], 20)
    assert "p2-qa-sample:core_assignments:" in one
    assert "p2-qa-sample:core_compensation:" in two


def test_readme_quotes_the_numbers_it_is_given() -> None:
    import p2_readme

    values = dict.fromkeys(
        (
            "turn_south turn_north turn_support turn_head_office turn_team span_north span_south "
            "span_support span_head_office span_company peak_2023 peak_2023_south north_before "
            "north_after north_2025 north_peak_2024 south_peak_2024 south_before south_after "
            "south_pre_planner south_post_planner clock_first_week clock_after "
            "promotions_per_month raise_salary raise_promotion raise_ai raise_other"
        ).split(),
        1.0,
    )
    facts = {
        **values,
        "hc_start": 111,
        "hc_end": 222,
        "exits_jan_2025": 33,
        "ai_first": (dt.date(2024, 5, 1), 3),
        "ai_end": 24,
        "support_dec_2024": 112,
        "support_end": 61,
        "longest_streak": 133,
        "largest_current_streak": 130,
        "n_salary": 3000,
        "n_promotion": 270,
        "n_ai": 16,
        "n_other": 66,
    }
    text = p2_readme.readme(["core_sites"], facts)
    for expected in ("133 weeks", "111", "222", "(16)", "[core_sites](samples/core_sites.md)"):
        assert expected in text
    assert "orange (absence) and blue (illness)" in text
