"""The scenario's numbers the generator plants, read from spec/scenario.yml.

Every date, target and key person the generator relies on comes from here, so a moved event or a
changed target in the scenario moves the data with it, and a missing one fails loudly. The
generator's own choices (seasons, job catalogue, pay scales) stay in its modules.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from hr_datagen import dates as D

# The scenario's ids the generator plants. A missing one raises KeyError at startup.
REQUIRED_RATES = (
    "quits_hourly_monthly",
    "quits_office_monthly",
    "involuntary_exits_hourly_monthly",
    "involuntary_exits_office_monthly",
    "overtime_hours_weekly",
    "absence_rate_weekly",
    "illness_absence_rate_weekly",
    "vacation_days_after_one_year",
    "salary_increase_budget",
    "promotion_rate_annual",
)
REQUIRED_EVENTS = (
    "ai_team_formed",
    "north_planner_live",
    "south_planner_live",
    "south_clocks_replaced",
    "support_hiring_freeze",
    "support_hiring_resumed",
)


class Story:
    def __init__(self, scenario: dict[str, Any]) -> None:
        self.scenario = scenario
        self.seed: int = scenario["seed"]
        company = scenario["company"]
        assert company["founded_date"] == D.FOUNDED, "founded_date moved: update hr_datagen.dates"
        assert company["start_date"] == D.START and company["end_date"] == D.END
        self.departments = {d["id"]: d for d in scenario["departments"]}
        self.site_of = {d["id"]: d["site"] for d in scenario["departments"]}
        self.events = {e["id"]: e for e in scenario["events"]}
        self.rates = {r["id"]: r["target"] for r in scenario["rates"]}
        self.facts = {f["id"]: f for f in scenario["planted_facts"]}
        for rate in REQUIRED_RATES:
            assert rate in self.rates, f"scenario rate {rate} is missing"
        for event in REQUIRED_EVENTS:
            assert event in self.events, f"scenario event {event} is missing"
        (key,) = scenario["key_people"]
        self.key_id: int = key["employee_id"]
        self.key_department: str = key["department"]
        self.key_team: int = key["direct_reports"]
        assert self.site_of[self.key_department] in ("north", "south")

    def event(self, event_id: str) -> dt.date:
        return self.events[event_id]["date"]

    def fact(self, fact_id: str) -> float:
        return self.facts[fact_id]["target"]

    def window(self, fact_id: str, column: str = "month_start_date") -> tuple[dt.date, dt.date]:
        """A fact's inclusive range on one of its filter columns."""
        value = self.facts[fact_id]["filters"][column]
        if isinstance(value, dict):
            return value["from"], value["to"]
        return value, value

    def months(self, fact_id: str) -> list[dt.date]:
        first, last = self.window(fact_id)
        return D.months(first, last)

    def filter(self, fact_id: str, column: str) -> Any:
        return self.facts[fact_id]["filters"][column]
