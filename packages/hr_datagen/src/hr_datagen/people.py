"""Who works at Parcelo and how their careers move (docs/phases/P2.md, P2-T2).

Builds the people employed on 1 January 2023, each with a career back to their hire date, then
simulates January 2023 to November 2026 month by month. Exits and promotions are planted by
quota over windows: each rate's whole history and each planted fact's months get exactly the
count their target implies, spread over the window's months with seasons and seeded noise, so
single months vary as in a real company while every window lands. Hires follow each
department's plan a few people and weeks behind. Days are processed in order, so every
assignment period has a manager employed on each of its days and every pay review lands once a
year.
"""

from __future__ import annotations

import datetime as dt
import math
import random
from dataclasses import dataclass, field
from typing import Any

from hr_datagen import dates as D
from hr_datagen.org import (
    AREA_CODES,
    CHIEFS,
    CITIES,
    FAMILY,
    FIRST_NAMES_FEMALE,
    FIRST_NAMES_MALE,
    FIRST_NAMES_OTHER,
    HEAD_REPORTS_TO,
    JOBS,
    LAST_NAMES,
    STREET_TYPES,
    STREETS,
    TEAMS,
    Job,
    head_job,
    job_at,
    manager_job,
)
from hr_datagen.story import Story

HOURS_PER_YEAR = 2080
KEY_PERSON_HIRE = dt.date(2019, 8, 19)

# The generator's own choices, around the scenario's numbers (hr_datagen.story).
SOUTH_SETTLING_QUITS = 0.026  # South after the wave, until the 2026 fact window
# The most any month at South may lose to resignations once it settles (hourly workers),
# while it settles (April to June 2025) and after its planner (from July 2025).
SOUTH_CAP_SETTLING, SOUTH_CAP_SETTLED = 0.05, 0.034
WAVE_CAP = 0.12  # South's wave months: shared out by season, none above 12%
PEAK_STAFFING = {10: 0.004, 11: 0.01, 12: 0.01}  # fulfilment staffing for the peak, by month
HIRING_LAG = 18  # openings unfilled at a month end, about, across the company
# How resignations, dismissals and promotions fall over the year (1 is an average month).
QUIT_SEASON = {
    "hourly": (1.25, 1.0, 1.0, 0.95, 1.0, 1.08, 1.05, 1.08, 1.0, 0.92, 0.8, 0.85),
    "salaried": (1.25, 1.0, 1.05, 1.0, 0.95, 1.05, 1.0, 1.0, 1.05, 0.95, 0.85, 0.85),
}
DISMISSAL_SEASON = {
    "hourly": (1.45, 1.0, 1.0, 0.95, 0.95, 1.0, 0.95, 1.0, 1.0, 0.95, 0.85, 0.8),
    "salaried": (1.1, 1.0, 1.2, 1.0, 1.0, 1.0, 0.9, 0.9, 1.0, 1.0, 0.95, 0.9),
}
PROMOTION_SEASON = (1.2, 0.75, 0.75, 1.8, 0.75, 0.75, 1.2, 0.75, 0.75, 1.0, 0.75, 0.75)
PROMOTION_RAISE = (0.08, 0.20)  # a promotion's raise, toward the new job's pay band
# A promotion needs a year in the job: 12 whole months since the last hire, promotion or transfer.
MONTHS_BEFORE_PROMOTION = 12
# Before 2023, after the first year in a job: promotions per person-year (the backfilled career),
# by job family, set so each family's share above level 1 in 2023 is the one its turnover and
# promotions keep up from 2023 on (office families for the rest).
BACKFILL_PROMOTION_HAZARD = {"fulfilment": 0.165, "support": 0.35, "office": 0.14}
# A frozen department (support in 2025) promotes less: a third of the usual chance.
FROZEN_PROMOTION_WEIGHT = 0.33
# How strongly promotions pull each pay basis's share above level 1 back to its 2023 level: a
# drift of 5 points up halves (about) its promotion weight.
SENIORITY_PULL = 14.0
# A new individual contributor's chance to start at level 2, by job family (default 20%).
ENTRY_LEVEL_2 = {"fulfilment": 0.08, "support": 0.0}
MOVES = ("hire", "promotion", "transfer")

# The AI and Automation team fills partly by transfers: weeks after the team is formed, the
# department they come from, and their raise (support agents average the scenario's figure).
AI_TRANSFERS = (
    (0, "technology", None),  # becomes the team's head
    (0, "technology", None),
    (2, "operations", None),
    (6, "customer_support", 0.10),
    (10, "operations", None),
    (14, "customer_support", 0.14),
    (18, "technology", None),
    (23, "customer_support", 0.11),
    (27, "operations", None),
    (30, "customer_support", 0.13),
    (36, "customer_support", 0.12),
    (40, "customer_support", 0.09),
    (48, "customer_support", 0.15),
    (57, "customer_support", 0.12),
    (66, "customer_support", 0.11),
    (74, "customer_support", 0.13),
)

VOLUNTARY_REASONS = (
    ("better_pay", 30),
    ("career_growth", 20),
    ("workload", 15),
    ("relocation", 15),
    ("personal_reasons", 20),
)
WAVE_REASONS = (
    ("workload", 55),
    ("better_pay", 25),
    ("career_growth", 10),
    ("personal_reasons", 10),
)
INVOLUNTARY_REASONS = {
    "hourly": (("performance", 50), ("attendance", 30), ("end_of_contract", 20)),
    "salaried": (("performance", 60), ("redundancy", 40)),
}
JANUARY_RELEASES = (("end_of_contract", 55), ("performance", 30), ("attendance", 15))

SITE_OF: dict[str, str] = {}


def inflation(year: int) -> float:
    """Pay scales are in 2023 dollars; each year moves them about 3.5%."""
    return 1.035 ** (year - 2023)


def pct_e4(old: int, new: int) -> int:
    """(new - old) / old in ten-thousandths, rounded half away from zero (NUMBER(7,4))."""
    diff = new - old
    sign = -1 if diff < 0 else 1
    return sign * ((2 * abs(diff) * 10000 + old) // (2 * old))


def on_half(old: int, new: int) -> bool:
    """True when (new - old) / old is exactly halfway between two 4-decimal values."""
    return (2 * abs(new - old) * 10000) % (2 * old) == old


def months_apart(start: dt.date, end: dt.date) -> int:
    return (end.year - start.year) * 12 + end.month - start.month


@dataclass(eq=False)
class Team:
    dept: str
    manager: Person
    pinned: int | None = None  # a fixed size (the key person's team)
    members: list[Person] = field(default_factory=list)


@dataclass(eq=False)
class Person:
    key: int
    hire: dt.date
    dept: str
    job: Job
    role: str  # exec, head, manager or ic
    chief: str | None = None  # for executives: ceo or a CHIEFS key
    team: Team | None = None
    heavy: bool = False  # hourly workers who take overtime week after week
    pattern: int = 0  # shift pattern
    first_name: str = ""
    last_name: str = ""
    gender: str = ""
    birth: dt.date = dt.date(1990, 1, 1)
    phone: str | None = None
    address: str | None = None
    email: str = ""
    exit: dt.date | None = None
    planned_exit: dt.date | None = None
    exit_type: str | None = None
    exit_reason: str | None = None
    protected_until: dt.date | None = None
    streak_protect: bool = False  # a wave leaver whose overtime streak must hold to the exit
    employee_id: int = 0
    periods: list[list[Any]] = field(default_factory=list)  # start, end, dept, job_id, manager
    pay: list[list[Any]] = field(default_factory=list)  # start, end, hourly, salary, reason
    events: list[tuple[dt.date, str, str | None, dict[str, Any]]] = field(default_factory=list)
    promotions: list[dt.date] = field(default_factory=list)
    event_dates: set[dt.date] = field(default_factory=set)
    busy_month: dt.date | None = None  # a month in which an event is already planned

    @property
    def site_key(self) -> str:
        return SITE_OF[self.dept]

    @property
    def hourly(self) -> bool:
        return self.job.pay_basis == "hourly"

    def base_pay(self) -> int:
        """Current pay in cents: per hour for hourly jobs, per year for salaried ones."""
        row = self.pay[-1]
        return row[2] if row[2] is not None else row[3]

    def annualized(self) -> int:
        """Current yearly base pay in cents."""
        row = self.pay[-1]
        return row[2] * HOURS_PER_YEAR if row[2] is not None else row[3]

    def last_promotion(self, day: dt.date) -> dt.date:
        found = [p for p in self.promotions if p <= day]
        return max(found) if found else self.hire

    def last_move(self, day: dt.date) -> dt.date:
        """The latest hire, promotion or transfer on or before `day`."""
        found = [d for d, kind, _, _ in self.events if kind in MOVES and d <= day]
        return max(found) if found else self.hire

    def employed_on(self, day: dt.date) -> bool:
        return self.hire <= day and (self.exit is None or self.exit >= day)


def split(rng: random.Random, total: int, weights: list[float]) -> list[int]:
    """Exactly `total`, spread over the weights with binomial draws (a multinomial)."""
    result, left, mass = [], total, sum(weights)
    for i, w in enumerate(weights):
        if i == len(weights) - 1 or mass <= 0:
            result.append(left)
            left = 0
            continue
        share = min(1.0, max(0.0, w / mass))
        n = rng.binomialvariate(left, share) if left else 0
        result.append(n)
        left -= n
        mass -= w
    result += [0] * (len(weights) - len(result))
    return result


class Window:
    """A rate planted over a run of months. With the months' expected denominators (from a dry
    run), the window's total is drawn up front as a multinomial over its months, weighted by
    season, noise and denominator, so single months scatter like real counts. The last month
    then makes the total exactly the rate times the realized denominator. Without them (the dry
    run), each month draws its share of what is left."""

    def __init__(
        self,
        months: list[dt.date],
        rate: float,
        weights: list[float],
        rng: random.Random,
        expected: list[float] | None = None,
        caps: list[float] | None = None,
    ) -> None:
        self.months = months
        self.rate = rate
        self.weights = dict(zip(months, weights, strict=True))
        self.done = 0
        self.past = 0.0
        self.counts: dict[dt.date, int] | None = None
        self.caps: dict[dt.date, int] | None = None
        self.expected = dict(zip(months, expected, strict=True)) if expected is not None else None
        if expected is not None:
            total = round(rate * sum(expected))
            mass = [w * e for w, e in zip(weights, expected, strict=True)]
            if caps is None:
                counts = split(rng, total, mass)
            else:
                # A settled stretch: the total shared out by weight (largest remainders), so
                # months scatter only by their season and noise, then kept under the caps.
                exact = [total * m / sum(mass) for m in mass]
                counts = [math.floor(x) for x in exact]
                order = sorted(range(len(exact)), key=lambda i: exact[i] - counts[i], reverse=True)
                for i in order[: total - sum(counts)]:
                    counts[i] += 1
                self.caps = dict(zip(months, (math.floor(c) for c in caps), strict=True))
                counts = self.capped(counts, list(self.caps.values()))
                # Scatter a little: move leavers between pairs of months, each month staying
                # within 2 of its share and under its cap, so settled months don't read the same
                # count month after month.
                limit = list(self.caps.values())
                base = list(counts)
                for _ in range(2):
                    for a in range(len(counts)):
                        b = rng.randrange(len(counts))
                        if (
                            a != b
                            and rng.random() < 0.6
                            and counts[a] > max(0, base[a] - 2)
                            and counts[b] < min(limit[b], base[b] + 2)
                        ):
                            counts[a] -= 1
                            counts[b] += 1
            shares = [total * m / sum(mass) for m in mass] if sum(mass) else [0.0] * len(mass)
            limit = [math.floor(c) for c in caps] if caps is not None else None
            counts = self.bounded(counts, shares, limit)
            self.counts = dict(zip(months, counts, strict=True))

    @staticmethod
    def bounded(counts: list[int], shares: list[float], caps: list[int] | None) -> list[int]:
        """Keep the drawn counts plausible at the edges, keeping the total: no month where about
        3 or more are expected reads 0, and the last month (the last of the data, for windows
        that end there) stays within 80% and 125% of its expected share."""
        counts = list(counts)
        n = len(counts)
        last = n - 1
        floor = [1 if s >= 3 else 0 for s in shares]
        room = caps or [10**9] * n

        def move(source: int | None, target: int | None) -> bool:
            if source is None or target is None:
                return False
            counts[source] -= 1
            counts[target] += 1
            return True

        def donor(skip: int) -> int | None:
            found = [j for j in range(n) if j != skip and counts[j] > max(floor[j], 1)]
            return max(found, key=lambda j: (counts[j] - shares[j], -j)) if found else None

        def taker(skip: int) -> int | None:
            found = [j for j in range(n) if j != skip and counts[j] < room[j]]
            return max(found, key=lambda j: (shares[j] - counts[j], -j)) if found else None

        for i in range(n):
            while counts[i] < floor[i] and move(donor(i), i):
                pass
        if n > 1:
            low = max(floor[last], round(0.8 * shares[last]))
            high = max(low, round(1.25 * shares[last]))
            while counts[last] < low and move(donor(last), last):
                pass
            while counts[last] > high and move(last, taker(last)):
                pass
        return counts

    @staticmethod
    def capped(counts: list[int], caps: list[int]) -> list[int]:
        """Move any count above its month's cap to the months with the most room, keeping the
        window's total."""
        counts = list(counts)
        excess = sum(max(0, c - cap) for c, cap in zip(counts, caps, strict=True))
        counts = [min(c, cap) for c, cap in zip(counts, caps, strict=True)]
        for _ in range(excess):
            room = [cap - c for c, cap in zip(counts, caps, strict=True)]
            best = max(range(len(counts)), key=lambda i: room[i])
            counts[best] += 1
        return counts

    def draw(self, rng: random.Random, month: dt.date, count: float) -> int:
        if month == self.months[-1]:
            return max(0, round(self.rate * (self.past + count)) - self.done)
        left = [m for m in self.months if m >= month]
        if self.counts is not None and self.expected is not None:
            # The drawn count, plus this month's share of any difference between the window's
            # target (on the realized denominators so far and the expected ones ahead) and what
            # is planned. The month before the last settles the whole difference, so the last
            # month keeps its drawn count, give or take its own denominator's error.
            ahead = sum(self.expected[m] for m in left)
            target = round(self.rate * (self.past + ahead)) - self.done
            planned = sum(self.counts[m] for m in left)
            share = self.counts[month] / planned if planned else 1 / len(left)
            if month == self.months[-2]:
                share = 1.0
            n = max(0, self.counts[month] + round((target - planned) * share))
            return min(n, self.caps[month]) if self.caps is not None else n
        remaining = max(0, round(self.rate * (self.past + count * len(left))) - self.done)
        share = self.weights[month] / sum(self.weights[m] for m in left)
        return rng.binomialvariate(remaining, share) if remaining else 0

    def record(self, count: int) -> None:
        self.done += count

    def settle(self, realized: float) -> None:
        self.past += realized


def _weighted_pick(rng: random.Random, items: list[Any], weights: list[float], n: int) -> list[Any]:
    """n items without replacement, by weight (Efraimidis-Spirakis), in a deterministic order."""
    if n <= 0 or not items:
        return []
    keyed = sorted(
        ((rng.random() ** (1.0 / w), i) for i, w in enumerate(weights) if w > 0), reverse=True
    )
    return [items[i] for _, i in keyed[:n]]


def _choice(rng: random.Random, options: tuple[tuple[str, int], ...]) -> str:
    total = sum(w for _, w in options)
    pick = rng.random() * total
    for value, weight in options:
        pick -= weight
        if pick < 0:
            return value
    return options[-1][0]


def _round_salary(cents: float) -> int:
    return int(round(cents / 10000.0)) * 10000


def _round_rate(cents: float, step: int = 1) -> int:
    return int(round(cents / step)) * step


class Careers:
    """The simulation. After run(): persons (everyone in the data), plans and month rows."""

    def __init__(self, scenario: dict[str, Any], seed: int) -> None:
        self.story = Story(scenario)
        self.scenario = scenario
        self.seed = seed
        self.rng = random.Random(f"{seed}:careers")
        self.names = random.Random(f"{seed}:names")
        self.noise = random.Random(f"{seed}:seasons")
        SITE_OF.clear()
        SITE_OF.update(self.story.site_of)
        self.dept_ids = [d["id"] for d in scenario["departments"]]
        self.start_headcount = {d["id"]: d["headcount_start"] for d in scenario["departments"]}
        self.persons: list[Person] = []
        self.active: dict[int, Person] = {}
        self.dept_people: dict[str, dict[int, Person]] = {d: {} for d in self.dept_ids}
        self.teams: dict[str, list[Team]] = {d: [] for d in self.dept_ids}
        self.heads: dict[str, Person] = {}
        self.chiefs: dict[str, Person] = {}
        self.ceo: Person | None = None
        self.key_person: Person | None = None
        self.agenda: dict[dt.date, list[tuple[Any, ...]]] = {}
        self.months = D.months(D.START, D.END)
        self.plan: dict[str, list[int]] = {}
        self.budget_plan: dict[str, list[int]] = {}
        self.windows: dict[tuple[str, Any], list[Window]] = {}
        self.month_rows: dict[dt.date, list[tuple[Person, bool]]] = {}
        self.next_key = 0
        self.holidays = D.public_holidays()
        self.wave_quitters: list[Person] = []
        self.pipeline: dict[str, list[dt.date]] = {d: [] for d in self.dept_ids}
        self.support_moves: list[int] = []  # pay changes (ten-thousandths) of support-to-AI moves
        # Denominators per window key and month: expected (from a dry run) and realized.
        self.expected: dict[Any, dict[dt.date, float]] | None = None
        self.realized: dict[Any, dict[dt.date, float]] = {}
        self.seniority_start: dict[str, float] | None = None
        self.streak_carry = 0.0
        self._story_values()

    # --- the scenario's numbers ------------------------------------------------------------

    def _story_values(self) -> None:
        s = self.story
        self.quit_rate = {
            "north": s.rates["quits_hourly_monthly"],
            "south": s.rates["quits_hourly_monthly"],
            "head_office": s.rates["quits_office_monthly"],
            "support": s.rates["quits_office_monthly"],
        }
        self.dismissal_rate = {
            "north": s.rates["involuntary_exits_hourly_monthly"],
            "south": s.rates["involuntary_exits_hourly_monthly"],
            "head_office": s.rates["involuntary_exits_office_monthly"],
            "support": s.rates["involuntary_exits_office_monthly"],
        }
        self.salary_budget = s.rates["salary_increase_budget"]
        self.promotion_rate = s.rates["promotion_rate_annual"]
        # The cost beat: South's wave months, the key person's team and the streak group.
        self.wave_months = s.months("south_voluntary_turnover_jan_feb_2025")
        self.quarter = s.months("south_voluntary_turnover_q1_2025")
        assert s.months("manager_teams_voluntary_turnover_q1_2025") == self.quarter
        assert s.months("streak_no_promotion_voluntary_turnover_jan_feb_2025") == self.wave_months
        assert self.wave_months == self.quarter[: len(self.wave_months)]
        self.after_wave = self.quarter[len(self.wave_months) :]
        # The key person's team: each quarter month's resignation rate (the quarter's rate,
        # spread 42/42/16 over the months), applied to the team's size at the month's start.
        team_rate = s.fact("manager_teams_voluntary_turnover_q1_2025")
        shares = [0.42, 0.42, 0.16][: len(self.quarter)]
        self.key_team_rates = {
            m: team_rate * len(self.quarter) * w / sum(shares)
            for m, w in zip(self.quarter, shares, strict=True)
        }
        self.key_team_carry = 0.0
        # After South's planner the key person's team resigns at South's own rate, not more.
        self.settled_from = D.add_months(s.event("south_planner_live").replace(day=1), 1)
        self.settled_carry = 0.0
        self.streak_rate = s.fact("streak_no_promotion_voluntary_turnover_jan_feb_2025")
        self.streak_weeks = s.filter(
            "streak_no_promotion_voluntary_turnover_jan_feb_2025", "current_overtime_streak_weeks"
        )["from"]
        self.streak_months = s.filter(
            "streak_no_promotion_voluntary_turnover_jan_feb_2025", "months_since_last_promotion"
        )["from"]
        # South's overworked group keeps its streaks through the wave: no vacation, no full week
        # off, from 7 weeks before the window's first month to its end.
        self.streak_window = (
            D.monday(self.wave_months[0]) - dt.timedelta(weeks=7),
            D.month_end(self.wave_months[-1]),
        )
        # Support's hiring freeze: no support hire in the fact's window, until hiring resumes.
        freeze_first, freeze_last = s.window("support_hires_during_freeze")
        assert s.filter("support_hires_during_freeze", "site_id") == "support"
        self.freeze = (
            min(freeze_first, s.event("support_hiring_freeze")),
            s.event("support_hiring_resumed") - D.DAY,
        )
        assert self.freeze[1] >= D.month_end(freeze_last)
        # The AI team: formed on its event's date, filled partly by scripted transfers.
        self.ai_start = s.event("ai_team_formed")
        self.ai_transfers = [
            (self.ai_start + dt.timedelta(weeks=w), source, raise_)
            for w, source, raise_ in AI_TRANSFERS
        ]
        first, last = s.window("transfers_into_ai_team", "event_date")
        assert len(self.ai_transfers) == s.fact("transfers_into_ai_team")
        assert all(first <= d <= last for d, _, _ in self.ai_transfers)
        support_raises = [r for _, src, r in self.ai_transfers if src == "customer_support"]
        assert (
            abs(sum(support_raises) / len(support_raises) - s.fact("support_to_ai_pay_change"))
            < 1e-9
        )
        self.headcount_dec_2023 = s.fact("headcount_dec_2023")
        assert s.window("headcount_dec_2023")[0] == dt.date(2023, 12, 1)
        # Headcount facts are planted in their month (land_headcount).
        self.headcount_targets = {
            s.window(f["id"])[0]: round(f["target"])
            for f in self.scenario["planted_facts"]
            if f["metric"] == "headcount"
            and set(f["filters"]) == {"month_start_date"}
            and s.window(f["id"])[0] == s.window(f["id"])[1]
        }
        assert len(self.headcount_targets) == 2

    # --- helpers ---------------------------------------------------------------------------

    def working_day(self, day: dt.date) -> bool:
        return day.weekday() < 5 and day not in self.holidays

    def working_days(self, first: dt.date, last: dt.date) -> list[dt.date]:
        days, day = [], first
        while day <= last:
            if self.working_day(day):
                days.append(day)
            day += D.DAY
        return days

    def start_days(self, first: dt.date, last: dt.date) -> list[dt.date]:
        """Days a new hire can start: working days up to the 28th."""
        return [d for d in self.working_days(first, last) if d.day <= 28]

    def schedule(self, day: dt.date, *action: Any) -> None:
        self.agenda.setdefault(day, []).append(action)

    def manager_of(self, person: Person) -> Person | None:
        if person.role == "exec":
            return None if person.chief == "ceo" else self.ceo
        if person.role == "head":
            boss = HEAD_REPORTS_TO[person.dept]
            return self.heads[boss] if boss in self.heads else self.chiefs[boss]
        if person.role == "manager":
            return self.heads[person.dept]
        assert person.team is not None
        return person.team.manager

    def set_state(self, person: Person, day: dt.date) -> None:
        """Record the person's current department, job and manager from `day` on."""
        state = [person.dept, person.job.job_id, self.manager_of(person)]
        if person.periods:
            last = person.periods[-1]
            if last[2:] == state:
                return
            if last[0] == day:
                last[2:] = state
                if len(person.periods) > 1 and person.periods[-2][2:] == state:
                    person.periods.pop()
                    person.periods[-1][1] = None
                return
            last[1] = day - D.DAY
        person.periods.append([day, None, *state])

    def set_pay(self, person: Person, day: dt.date, amount: int, reason: str) -> None:
        hourly = amount if person.hourly else None
        salary = None if person.hourly else amount
        if person.pay:
            last = person.pay[-1]
            if last[0] == day:
                last[2:] = [hourly, salary, reason]
                return
            last[1] = day - D.DAY
        person.pay.append([day, None, hourly, salary, reason])

    def add_event(self, person: Person, day: dt.date, kind: str, reason: str | None) -> None:
        assert day not in person.event_dates, (person.key, day, kind)
        person.event_dates.add(day)
        person.events.append((day, kind, reason, {}))

    def new_person(self, hire: dt.date, dept: str, job: Job, role: str) -> Person:
        person = Person(key=self.next_key, hire=hire, dept=dept, job=job, role=role)
        self.next_key += 1
        self._profile(person)
        self.persons.append(person)
        return person

    def _profile(self, person: Person) -> None:
        rng = self.names
        roll = rng.random()
        if roll < 0.48:
            person.gender, first = "female", rng.choice(FIRST_NAMES_FEMALE)
        elif roll < 0.97:
            person.gender, first = "male", rng.choice(FIRST_NAMES_MALE)
        else:
            person.gender = "undisclosed"
            first = rng.choice(FIRST_NAMES_OTHER + FIRST_NAMES_FEMALE + FIRST_NAMES_MALE)
        person.first_name, person.last_name = first, rng.choice(LAST_NAMES)
        if person.role == "exec":
            age = rng.uniform(34, 48)
        elif person.role in ("head", "manager"):
            age = rng.uniform(27, 50)
        elif person.hourly:
            age = 18.5 + rng.expovariate(1 / 9.0)
        else:
            age = 21.5 + rng.expovariate(1 / 8.0)
        # Nobody is older than about 66 on the last day of data.
        age = max(18.5, min(age, 62.0, 66.0 - (D.END - person.hire).days / 365.25))
        person.birth = person.hire - dt.timedelta(days=int(age * 365.25) + rng.randrange(0, 200))
        site = SITE_OF[person.dept]
        if rng.random() < 0.95:
            area = rng.choice(AREA_CODES[site])
            person.phone = f"+1-{area}-555-01{rng.randrange(100):02d}"
        if rng.random() < 0.98:
            street = f"{rng.randrange(2, 9800)} {rng.choice(STREETS)} {rng.choice(STREET_TYPES)}"
            if rng.random() < 0.25:
                street += f" Apt {rng.randrange(1, 40)}"
            person.address = f"{street}, {CITIES[site]}"

    def hire_pay(self, job: Job, day: dt.date) -> int:
        factor = inflation(day.year) * self.rng.uniform(0.93, 1.07)
        if job.pay_basis == "hourly":
            return _round_rate(job.pay * factor, 5)
        return _round_salary(job.pay * factor)

    def raised(self, person: Person, rate: float) -> int:
        """New pay after a raise, in cents, never one whose change as a fraction of yearly
        pay sits exactly halfway between two 4-decimal values: engines that round a decimal
        and those that divide in floating point would then disagree on pay_change_pct."""
        old = person.base_pay()
        if person.hourly:
            new, step, hours = _round_rate(old * (1 + rate)), 1, HOURS_PER_YEAR
        else:
            new, step, hours = _round_salary(old * (1 + rate)), 10000, 1
        while new != old and on_half(old * hours, new * hours):
            new += step
        return new

    def toward_band(self, person: Person, job: Job, day: dt.date, low: float, high: float) -> float:
        """A raise that moves pay toward the new job's band. Each raise gets its own ceiling
        (mostly well under `high`) and floor (around `low`), with a little jitter, so raises
        spread naturally instead of piling up at a cap."""
        rng = self.rng
        target = job.pay * inflation(day.year) * rng.uniform(0.92, 1.02)
        ceiling = rng.triangular(0.6 * high, high, 0.7 * high)
        floor = rng.uniform(0.75 * low, low)
        raise_ = min(max(target / person.base_pay() - 1, floor), ceiling)
        return min(raise_ * rng.uniform(0.97, 1.03), high)

    def join_team(self, person: Person, team: Team | None = None) -> None:
        """Put an individual contributor into a team of their department."""
        if team is None:
            team = self.pick_team(person.dept)
        person.team = team
        team.members.append(person)

    def pick_team(self, dept: str) -> Team:
        teams = self.teams[dept]
        for team in teams:
            if team.pinned is not None and len(team.members) < team.pinned:
                return team
        free = [t for t in teams if t.pinned is None] or teams
        return min(free, key=lambda t: len(t.members))

    def heavy_share(self, person: Person) -> float:
        if not person.hourly:
            return 0.0
        if person.team is not None and person.team.pinned is not None:
            return 0.85
        return 0.5 if person.site_key == "south" else 0.45

    # --- the population on 1 January 2023 --------------------------------------------------

    def tenure_hire(self, mean_years: float, latest: dt.date = dt.date(2022, 12, 28)) -> dt.date:
        years = self.rng.expovariate(1 / mean_years)
        day = latest - dt.timedelta(days=int(years * 365.25))
        if day < D.FOUNDED:
            day = D.FOUNDED + dt.timedelta(days=self.rng.randrange(0, 400))
        if day.day > 28:
            day = day.replace(day=28)
        return day

    def build_initial(self) -> None:
        rng = self.rng
        start = self.start_headcount
        ceo = self.new_person(D.FOUNDED, "executive", JOBS["chief_executive_officer"], "exec")
        ceo.chief = "ceo"
        self.ceo = ceo
        for chief, job_id in CHIEFS.items():
            hire = D.FOUNDED + dt.timedelta(days=rng.randrange(0, 7 * 365))
            hire = hire.replace(day=min(hire.day, 28))
            person = self.new_person(hire, "executive", JOBS[job_id], "exec")
            person.chief = chief
            self.chiefs[chief] = person
        assert start["executive"] == 1 + len(CHIEFS)
        for dept in self.dept_ids:
            if dept == "executive" or start[dept] == 0:
                continue
            head_hire = dt.date(2010, 6, 1) + dt.timedelta(days=rng.randrange(0, 9 * 365))
            head_hire = head_hire.replace(day=min(head_hire.day, 28))
            head = self.new_person(head_hire, dept, head_job(dept), "head")
            self.heads[dept] = head
            count = TEAMS[dept]
            if count == 1:
                self.teams[dept].append(Team(dept, head))
            else:
                for index in range(count):
                    key = dept == self.story.key_department and index == 0
                    hire = KEY_PERSON_HIRE if key else self.tenure_hire(4.5, dt.date(2022, 6, 28))
                    manager = self.new_person(hire, dept, manager_job(dept), "manager")
                    team = Team(dept, manager)
                    if key:
                        team.pinned = self.story.key_team
                        self.key_person = manager
                    self.teams[dept].append(team)
            ics = start[dept] - 1 - (count if count > 1 else 0)
            family = FAMILY[dept]
            mean = {"fulfilment": 2.6, "support": 2.3}.get(family, 3.6)
            for _ in range(ics):
                hire = self.tenure_hire(mean)
                level = self.entry_level(family)
                job = job_at(family, level)
                assert job is not None
                person = self.new_person(hire, dept, job, "ic")
                self.join_team(person)
        assert self.key_person is not None, "no team for the key person"
        for person in self.persons:
            if person.hourly:
                person.heavy = rng.random() < self.heavy_share(person)
            person.pattern = rng.randrange(3)
            self.active[person.key] = person
            self.dept_people[person.dept][person.key] = person
        # Three North associates employed through 2025, for T6's North history.
        north = [p for p in self.persons if p.hourly and p.site_key == "north"]
        for person in rng.sample(north, 3):
            person.protected_until = dt.date(2026, 1, 1)
        for person in self.persons:
            self.build_history(person)

    def build_history(self, person: Person) -> None:
        """The career before 2023: promotions, yearly pay reviews, and managers who were
        already employed at the time (only people still employed on 1 January 2023 are in the
        data, so a period's manager is the nearest one up the 2023 chain who was already
        hired). An individual contributor's promotions are simulated forward from the hire: after
        a year in the job, each year brings one with the backfill's hazard, so promotions per year
        follow the people employed at the time, as they do from 2023."""
        rng = self.rng
        family = person.job.family
        promos: list[dt.date] = []
        if person.role == "ic":
            day, level = person.hire, person.job.level
            while level < 3 and job_at(family, level + 1) is not None:
                hazard = BACKFILL_PROMOTION_HAZARD.get(family, BACKFILL_PROMOTION_HAZARD["office"])
                wait = 366 + int(rng.expovariate(hazard) * 365.25)
                day += dt.timedelta(days=wait)
                if day.month == 4 and day.day == 1:
                    day += D.DAY
                if day > dt.date(2022, 12, 15):
                    break
                promos.append(day)
                level += 1
            person.job = job_at(family, level) or person.job
        first_level = person.job.level - len(promos)
        jobs = [job_at(family, first_level + i) for i in range(len(promos) + 1)]
        if person.role != "ic":
            jobs = [person.job]
        chain: list[Person] = []
        boss = self.manager_of(person)
        while boss is not None:
            chain.append(boss)
            boss = self.manager_of(boss)
        changes = {person.hire, *promos}
        changes |= {m.hire for m in chain if person.hire < m.hire < D.START}
        for day in sorted(changes):
            job = jobs[sum(1 for p in promos if p <= day)]
            assert job is not None
            manager = next((m for m in chain if m.hire <= day), None)
            state = [person.dept, job.job_id, manager]
            if person.periods and person.periods[-1][2:] == state:
                continue
            if person.periods:
                person.periods[-1][1] = day - D.DAY
            person.periods.append([day, None, *state])
        # Pay: hired on the first job, then promotions and yearly reviews, in date order.
        hire_job = jobs[0]
        assert hire_job is not None
        person.job = hire_job
        self.set_pay(person, person.hire, self.hire_pay(hire_job, person.hire), "hire")
        self.add_event(person, person.hire, "hire", "new_position")
        steps = [(p, "promotion") for p in promos]
        for year in range(person.hire.year, 2023):
            review = dt.date(year, 4, 1)
            if person.hire <= review - dt.timedelta(days=60):
                steps.append((review, "review"))
        for day, kind in sorted(steps):
            if kind == "promotion":
                job = jobs[sum(1 for p in promos if p <= day)]
                assert job is not None
                rate = self.toward_band(person, job, day, *PROMOTION_RAISE)
                person.job = job
                person.promotions.append(day)
                self.set_pay(person, day, self.raised(person, rate), "promotion")
                self.add_event(person, day, "promotion", "career_progression")
            else:
                rate, reason = self.review_raise()
                if rate > 0:
                    self.set_pay(person, day, self.raised(person, rate), reason)
                self.add_event(person, day, "salary_adjustment", reason)
        person.job = jobs[-1] or person.job

    def review_raise(self) -> tuple[float, str]:
        """A yearly pay review's raise before calibration: some 0%, most merit, some market."""
        rng = self.rng
        roll = rng.random()
        if roll < 0.07:
            return 0.0, "merit_increase"
        if roll < 0.24:
            return rng.uniform(0.045, 0.075), "market_adjustment"
        return min(max(rng.gauss(0.034, 0.011), 0.008), 0.08), "merit_increase"

    # --- the plan ----------------------------------------------------------------------------

    def build_plan(self) -> None:
        """Planned month-end headcount per department, January 2023 (index 0) to November 2026
        (index 46). 2023 carries the most growth; the fulfilment centres staff up for the
        November-December peak; support drifts a little before its 2025 freeze."""
        departments = self.story.departments
        n = len(self.months)
        growing = [
            d for d in self.dept_ids if d not in ("customer_support", "ai_automation", "executive")
        ]

        def curve(g1: float) -> list[float]:
            points = [(-1, 0.0), (11, g1), (23, g1 + 0.24), (35, g1 + 0.5), (n - 1, 1.0)]
            values = []
            for m in range(n):
                for (a, va), (b, vb) in zip(points, points[1:], strict=False):
                    if a <= m <= b:
                        values.append(va + (vb - va) * (m - a) / (b - a))
                        break
            return values

        def planned(dept: str, g: list[float], m: int) -> int:
            a, b = departments[dept]["headcount_start"], departments[dept]["headcount_end"]
            peak = (
                PEAK_STAFFING.get(self.months[m].month, 0.0) if FAMILY[dept] == "fulfilment" else 0
            )
            return round((a + (b - a) * g[m]) * (1 + peak))

        # Support drifts around its starting size, with a little extra for the peak.
        support = departments["customer_support"]["headcount_start"]
        drift, walk = [], 0
        for m in range(n):
            walk = max(-4, min(4, walk + self.noise.choice((-1, 0, 0, 1))))
            drift.append(support + walk + (2 if self.months[m].month in (11, 12) else 0))
        # The plan for December 2023 sits above the fact by about the openings still unfilled.
        target = self.headcount_dec_2023 + HIRING_LAG
        fixed = departments["executive"]["headcount_start"] + drift[11]
        g1 = 0.2
        while fixed + sum(planned(d, curve(g1), 11) for d in growing) < target and g1 < 0.6:
            g1 += 0.0005
        g = curve(g1)
        for dept in self.dept_ids:
            if dept in growing or dept == "executive":
                self.plan[dept] = [planned(dept, g, m) for m in range(n)]
                if FAMILY[dept] not in ("fulfilment", "executive") and self.plan[dept][0] >= 10:
                    # Finance re-plans the office teams by a person now and then (two for large).
                    reach = 2 if self.plan[dept][0] >= 30 else 1
                    walk = 0
                    for m in range(n - 1):
                        if self.noise.random() < 0.3:
                            walk = max(-reach, min(reach, walk + self.noise.choice((-1, 1))))
                        self.plan[dept][m] += walk
            elif dept == "ai_automation":
                b = departments[dept]["headcount_end"]
                first = self.months.index(self.ai_start.replace(day=1))
                self.plan[dept] = [
                    0 if m < first else round(b * ((m - first + 1) / (n - first)) ** 0.6)
                    for m in range(n)
                ]
            else:
                self.plan[dept] = list(drift)
        self.budget_plan = {d: list(v) for d, v in self.plan.items()}

    def build_windows(self) -> None:
        """The quota windows: each rate over the whole history (minus the left-out slice), each
        planted fact over its months, spread over months by season and seeded noise."""
        s = self.story
        months = self.months
        noise = self.noise

        def weights(season: tuple[float, ...], span: list[dt.date], sigma: float) -> list[float]:
            return [season[m.month - 1] * noise.lognormvariate(0, sigma) for m in span]

        # After South's planner, its turnover settles: calmer noise, and no month near a wave.
        calm_from = D.add_months(s.event("south_planner_live").replace(day=1), 1)
        calm_key = (SITE_OF[s.key_department], "hourly")

        def window(
            span: list[dt.date], rate: float, season: tuple[float, ...], key: Any, sigma=0.12
        ) -> Window:
            found = self.expected.get(key) if self.expected else None
            expected = [found.get(m, 0.0) for m in span] if found is not None else None
            mix = weights(season, span, sigma)
            caps = None
            if key == calm_key and span[0] > self.quarter[-1]:
                mix = [
                    w if m < calm_from else season[m.month - 1] * noise.lognormvariate(0, 0.15)
                    for w, m in zip(mix, span, strict=True)
                ]
                if expected is not None:
                    caps = [
                        (SOUTH_CAP_SETTLING if m < calm_from else SOUTH_CAP_SETTLED) * e
                        for m, e in zip(span, expected, strict=True)
                    ]
            elif key == calm_key and span == self.wave_months and expected is not None:
                # The wave runs through both months: its exact total shared by season, with a
                # little scatter, never drawn so one month carries it.
                caps = [WAVE_CAP * e for e in expected]
            return Window(span, rate, mix, noise, expected, caps)

        def runs(covered: list[tuple[list[dt.date], float]], default) -> list[tuple]:
            """The fact spans plus the months between them, at the default rate (a function)."""
            spans = sorted(covered, key=lambda c: c[0][0])
            taken = {m for span, _ in spans for m in span}
            gap: list[dt.date] = []
            for m in months:
                if m in taken:
                    if gap:
                        spans.append((gap, default(gap[0])))
                        gap = []
                else:
                    gap.append(m)
            if gap:
                spans.append((gap, default(gap[0])))
            return sorted(spans, key=lambda c: c[0][0])

        q_h = self.quit_rate["south"]
        jan_feb = s.fact("south_voluntary_turnover_jan_feb_2025")
        q1 = s.fact("south_voluntary_turnover_q1_2025")
        rest = (q1 * len(self.quarter) - jan_feb * len(self.wave_months)) / len(self.after_wave)
        south_facts = [
            (s.months("south_voluntary_turnover_2024"), s.fact("south_voluntary_turnover_2024")),
            (self.wave_months, jan_feb),
            (self.after_wave, rest),
            (s.months("south_voluntary_turnover_2026"), s.fact("south_voluntary_turnover_2026")),
        ]
        north_facts = [
            (
                s.months("north_voluntary_turnover_jan_feb_2025"),
                s.fact("north_voluntary_turnover_jan_feb_2025"),
            )
        ]

        def south_default(first: dt.date) -> float:
            return SOUTH_SETTLING_QUITS if self.quarter[-1] < first < dt.date(2026, 1, 1) else q_h

        for basis in ("hourly", "salaried"):
            for site, facts, default in (
                ("south", south_facts, south_default),
                ("north", north_facts, lambda _: q_h),
            ):
                seg = (site, basis)
                self.windows[("quit", seg)] = [
                    window(
                        span,
                        rate,
                        QUIT_SEASON[basis],
                        seg,
                        0.08 if span == self.wave_months else 0.12,
                    )
                    for span, rate in runs(facts, default)
                ]
                self.windows[("dismissal", seg)] = [
                    window(months, self.dismissal_rate[site], DISMISSAL_SEASON[basis], seg)
                ]
        for site in ("head_office", "support"):
            seg = (site, "salaried")
            self.windows[("quit", seg)] = [
                window(months, self.quit_rate[site], QUIT_SEASON["salaried"], seg)
            ]
            self.windows[("dismissal", seg)] = [
                window(months, self.dismissal_rate[site], DISMISSAL_SEASON["salaried"], seg)
            ]
        self.windows[("promotion", None)] = [
            window(months, self.promotion_rate / 12, PROMOTION_SEASON, "promotion", 0.15)
        ]

    def initial_pipeline(self) -> None:
        """Replacements for people who left in late 2022 start in January 2023: about a month
        of leavers per department."""
        days = self.start_days(dt.date(2023, 1, 3), dt.date(2023, 1, 27))
        rng = random.Random(f"{self.seed}:pipeline")
        for dept in self.dept_ids:
            if dept == "executive" or self.start_headcount[dept] < 10:
                continue
            site = SITE_OF[dept]
            monthly = self.start_headcount[dept] * (
                self.quit_rate[site] + self.dismissal_rate[site]
            )
            for _ in range(round(monthly)):
                day = rng.choice(days)
                self.schedule(day, "hire", dept, "replacement")
                self.pipeline[dept].append(day)

    def window_for(self, kind: str, seg: Any, month: dt.date) -> Window:
        return next(w for w in self.windows[(kind, seg)] if month in w.weights)

    @staticmethod
    def seniority_group(person: Person) -> str:
        """Hourly workers, support agents, the AI team (new, left to itself) and other office
        staff: the groups whose seniority mix is kept."""
        if person.hourly:
            return "hourly"
        if person.dept in ("customer_support", "ai_automation"):
            return person.dept
        return "office"

    def seniority_balance(self) -> dict[str, float]:
        """A promotion weight per group that pulls its share above level 1 back towards its
        share on 1 January 2023 (set the first time this is called, at the start)."""
        levels: dict[str, list[int]] = {}
        for p in self.active.values():
            levels.setdefault(self.seniority_group(p), []).append(p.job.level)
        shares = {g: sum(1 for v in ls if v > 1) / len(ls) for g, ls in levels.items()}
        if self.seniority_start is None:
            self.seniority_start = shares
        return {
            group: min(5.0, max(0.2, math.exp(SENIORITY_PULL * (self.seniority_start[group] - s))))
            if group in self.seniority_start
            else 1.0
            for group, s in shares.items()
        }

    def headcount(self, month: dt.date) -> int:
        """People employed on the last day of a month (the headcount metric)."""
        end = D.month_end(month)
        return sum(1 for p in self.persons if p.hire <= end and (p.exit is None or p.exit >= end))

    def land_headcount(self, month: dt.date, target: int) -> None:
        """Plant a headcount fact: after the month's exits and hires are scheduled, count the
        exact month-end headcount they give, then add hires in the largest departments or move
        some of the month's hires to early next month until it equals the target."""
        rng = self.rng
        end = D.month_end(month)
        leaving = sum(
            1 for p in self.active.values() if p.planned_exit is not None and p.planned_exit < end
        )
        successors = sum(
            1
            for p in self.active.values()
            if p.role == "manager"
            and p.planned_exit is not None
            and p.planned_exit < end
            and not self.frozen(p.dept, p.planned_exit + D.DAY)
        )
        hires = [
            (day, action)
            for day, actions in self.agenda.items()
            if month <= day <= end
            for action in actions
            if action[0] in ("hire", "manager_gone")
            and (action[0] == "hire" or not self.frozen(action[1].dept, day))
        ]
        gap = target - (len(self.active) - leaving + successors + len(hires))
        open_depts = [
            d
            for d in self.dept_ids
            if not self.frozen(d, month) and (d != "ai_automation" or month > self.ai_start)
        ]
        largest = sorted(open_depts, key=lambda d: (-self.plan[d][self.months.index(month)], d))
        days = self.start_days(month, end)
        for i in range(max(0, gap)):
            dept = largest[i % 4]
            day = rng.choice(days)
            self.schedule(day, "hire", dept, "new_position")
            self.pipeline[dept].append(day)
        movable = sorted(
            ((day, a) for day, a in hires if a[0] == "hire" and a[1] in open_depts),
            key=lambda h: (h[0], h[1][1]),
            reverse=True,
        )
        nxt = D.add_months(month, 1)
        later = self.start_days(nxt, D.month_end(nxt))
        for day, action in movable[: max(0, -gap)]:
            self.agenda[day].remove(action)
            self.pipeline[action[1]].remove(day)
            new_day = rng.choice(later[:10])
            self.schedule(new_day, *action)
            self.pipeline[action[1]].append(new_day)

    # --- monthly simulation ------------------------------------------------------------------

    def run(self) -> None:
        """Simulate twice from the same seed: a dry run gives each window its months'
        denominators, then the run that counts plants each window's total up front."""
        dry = Careers(self.scenario, self.seed)
        dry.simulate()
        self.expected = dry.realized
        self.simulate()

    def simulate(self) -> None:
        self.build_initial()
        self.build_plan()
        self.build_windows()
        self.initial_pipeline()
        for index, month in enumerate(self.months):
            self.simulate_month(index, month)

    def segment(self, person: Person) -> tuple[str, str]:
        return person.site_key, person.job.pay_basis

    def candidates(self, month: dt.date) -> list[Person]:
        return [
            p
            for p in self.active.values()
            if p.role in ("ic", "manager")
            and p.hire < month
            and p is not self.key_person
            and (p.protected_until is None or p.protected_until <= month)
            and p.busy_month != month
            and p.planned_exit is None
        ]

    def balanced_weights(self, people: list[Person], month: dt.date) -> list[float]:
        """Exit weights by tenure within each department, scaled so each department's share
        of the segment's leavers follows its size: a stable team still loses people."""
        weights = [self.exit_weight(p, month) for p in people]
        totals: dict[str, list[float]] = {}
        for p, w in zip(people, weights, strict=True):
            entry = totals.setdefault(p.dept, [0.0, 0.0])
            entry[0] += w
            entry[1] += 1
        return [
            w * totals[p.dept][1] / totals[p.dept][0] for p, w in zip(people, weights, strict=True)
        ]

    def exit_weight(self, person: Person, month: dt.date) -> float:
        years = (month - person.hire).days / 365.25
        if years < 0.5:
            return 2.0
        if years < 1:
            return 1.5
        if years < 3:
            return 1.0
        return 0.55

    def msp(self, person: Person, day: dt.date) -> int:
        return D.whole_months(person.last_promotion(day), day)

    def plan_exit(
        self, person: Person, month: dt.date, last: dt.date, voluntary: bool, wave: bool
    ) -> None:
        """An exit date in the month, mostly on a working day, and never one whose whole-month
        tenure (dates.whole_months) would read differently by a calendar-month count (11
        against 12 months)."""
        rng = self.rng
        first = max(month, person.hire + D.DAY)
        days = [first + dt.timedelta(days=i) for i in range((last - first).days + 1)]
        days = [d for d in days if d not in person.event_dates]
        clear = [
            d
            for d in days
            if not (months_apart(person.hire, d) == 12 and D.whole_months(person.hire, d) < 12)
        ]
        days = clear or days
        working = [d for d in days if self.working_day(d)]
        day = rng.choice(working if working and rng.random() < 0.9 else days)
        person.planned_exit = day
        person.busy_month = month
        if voluntary:
            reason = _choice(rng, WAVE_REASONS if wave else VOLUNTARY_REASONS)
        elif person.hourly and month.month == 1:
            reason = _choice(rng, JANUARY_RELEASES)
        else:
            reason = _choice(rng, INVOLUNTARY_REASONS[person.job.pay_basis])
        self.schedule(day, "exit", person, "voluntary" if voluntary else "involuntary", reason)

    def simulate_month(self, index: int, month: dt.date) -> None:
        rng = self.rng
        last = D.month_end(month)
        at_start = {k for k, p in self.active.items() if p.hire <= month}
        moves: dict[str, int] = {d: 0 for d in self.dept_ids}
        if self.frozen("customer_support", month):
            self.plan_support_decline(index, month)
        if month == (self.freeze[1] + D.DAY).replace(day=1):
            # Support hires again, only to replace leavers, and not all of them: it steps down
            # to the scenario's planned size by the last month.
            count = len(self.dept_people["customer_support"])
            end = self.story.departments["customer_support"]["headcount_end"]
            left = len(self.months) - index
            steps = [round(count + (end - count) * (i + 1) / left) for i in range(left)]
            self.plan["customer_support"][index:] = steps
            self.budget_plan["customer_support"][index:] = list(steps)
        # 1. Scripted transfers into the AI team.
        for day, source, raise_ in self.ai_transfers:
            if day.replace(day=1) != month:
                continue
            pool = [
                p
                for p in self.dept_people[source].values()
                if p.role == "ic"
                and (day - p.hire).days >= 365
                and p.busy_month != month
                and p.protected_until is None
                and day not in p.event_dates
            ]
            first = "ai_automation" not in self.heads and not any(
                a[0] == "ai_transfer" and a[4] for v in self.agenda.values() for a in v
            )
            if first:
                pool = [p for p in pool if p.job.level == 3] or pool
            person = rng.choice(pool)
            person.busy_month = month
            self.schedule(day, "ai_transfer", person, raise_, source, first)
            moves[source] -= 1
            moves["ai_automation"] += 1
        # 2. Transfers between departments of the same fulfilment centre.
        for site in ("north", "south"):
            if (
                site == "south"
                and self.streak_window[0].replace(day=1) <= month <= self.quarter[-1]
            ):
                continue
            if rng.random() > 0.8:
                continue
            depts = [d for d in self.dept_ids if SITE_OF[d] == site]
            pool = [
                p
                for d in depts
                for p in self.dept_people[d].values()
                if p.role == "ic"
                and p.hourly
                and (month - p.hire).days >= 180
                and p.busy_month != month
                and p.protected_until is None
                and (p.team is None or p.team.pinned is None)
            ]
            if not pool:
                continue
            person = rng.choice(pool)
            target = rng.choice([d for d in depts if d != person.dept])
            day = rng.choice(
                [
                    d
                    for d in self.working_days(month, last)
                    if d not in person.event_dates and not (d.month == 4 and d.day == 1)
                ]
            )
            person.busy_month = month
            self.schedule(day, "transfer", person, target)
            moves[person.dept] -= 1
            moves[target] += 1
        # 3. Exits by quota, per (site, pay basis).
        pool = self.candidates(month)
        by_segment: dict[tuple[str, str], list[Person]] = {}
        counts: dict[tuple[str, str], int] = {}
        for p in self.active.values():
            if p.key in at_start:
                counts[self.segment(p)] = counts.get(self.segment(p), 0) + 1
        for p in pool:
            by_segment.setdefault(self.segment(p), []).append(p)
        exits: list[Person] = []
        protected: set[int] = set()
        key_seg = (SITE_OF[self.story.key_department], "hourly")
        for seg in sorted(counts):
            people = [p for p in by_segment.get(seg, []) if p.planned_exit is None]
            window = self.window_for("quit", seg, month)
            n = window.draw(rng, month, counts[seg])
            if seg == key_seg and month in self.key_team_rates:
                chosen = self.wave(month, last, people, n, protected)
            elif seg == key_seg and month >= self.settled_from:
                chosen = self.settled_quits(month, last, people, n, counts[seg])
            else:
                chosen = _weighted_pick(rng, people, self.balanced_weights(people, month), n)
                for p in chosen:
                    self.plan_exit(p, month, last, True, False)
            window.record(len(chosen))
            exits += chosen
            people = [
                p
                for p in by_segment.get(seg, [])
                if p.planned_exit is None and p.key not in protected
            ]
            if (
                seg == key_seg
                and self.streak_window[0].replace(day=1) <= month <= self.wave_months[-1]
            ):
                people = [p for p in people if not p.heavy]
            window = self.window_for("dismissal", seg, month)
            n = window.draw(rng, month, counts[seg])
            chosen = _weighted_pick(rng, people, self.balanced_weights(people, month), n)
            for p in chosen:
                self.plan_exit(p, month, last, False, False)
            window.record(len(chosen))
            exits += chosen
        for p in exits:
            moves[p.dept] -= 1
            if p.role == "manager" and p.planned_exit is not None:
                gone = p.planned_exit + D.DAY
                if gone <= last and not self.frozen(p.dept, gone):
                    moves[p.dept] += 1  # the successor starts the next day
        # Successors of managers who left on the last day of last month start today.
        for action in self.agenda.get(month, []):
            if action[0] == "manager_gone" and not self.frozen(action[1].dept, month):
                moves[action[1].dept] += 1
        # 4. Promotions by quota. Each pay basis's share above level 1 is kept near January
        # 2023's: a basis that has drifted up is promoted less this month, one that drifted
        # down more, so the seniority mix holds while teams grow, shrink and turn over.
        balance = self.seniority_balance()
        window = self.window_for("promotion", None, month)
        n = window.draw(rng, month, len(self.active))
        pool = [
            p
            for p in self.active.values()
            if p.role == "ic"
            and p.job.level < 3
            and job_at(p.job.family, p.job.level + 1) is not None
            and p.busy_month != month
            and p.planned_exit is None
            and D.whole_months(p.last_move(month), month) >= MONTHS_BEFORE_PROMOTION
            and not (
                p.heavy
                and p.site_key == key_seg[0]
                and self.streak_window[0].replace(day=1) <= month <= self.wave_months[-1]
            )
        ]
        weights = [
            (0.35 if p.heavy else 1.0)
            * (0.6 if p.job.level == 2 else 1.0)
            * (FROZEN_PROMOTION_WEIGHT if self.frozen(p.dept, month) else 1.0)
            * balance.get(self.seniority_group(p), 1.0)
            for p in pool
        ]
        chosen = _weighted_pick(rng, pool, weights, n)
        window.record(len(chosen))
        for p in chosen:
            days = [
                d
                for d in self.working_days(month, last)
                if d not in p.event_dates and not (d.month == 4 and d.day == 1)
            ]
            p.busy_month = month
            self.schedule(rng.choice(days), "promotion", p)
        # 5. Hires towards the plan. Each opening takes time to fill: the new person starts
        # this month, next month or the month after, so headcount trails the plan a little.
        for dept in self.dept_ids:
            pipeline = [d for d in self.pipeline[dept] if d >= month]
            self.pipeline[dept] = pipeline
            planned = self.plan[dept][index]
            need = planned - (len(self.dept_people[dept]) + moves[dept] + len(pipeline))
            before = self.plan[dept][index - 1] if index else self.start_headcount[dept]
            growth = max(0, planned - before)
            for i in range(max(0, need)):
                # Time to fill: this month, next or the one after. Small teams fill fast:
                # teams under 20 within the month, or a single opening would be over 5%.
                if planned < 20:
                    # A small team (10 or more) carries at most one vacancy at a time, for a
                    # month or two, when replacing a leaver; new positions start in their month.
                    carried = any(d > D.month_end(month) for d in self.pipeline[dept])
                    can_wait = planned >= 10 and i >= growth and not carried
                    odds = (0.25, 0.5, 0.25) if can_wait else (1.0, 0.0, 0.0)
                elif planned < 30:
                    odds = (0.85, 0.15, 0.0)
                else:
                    odds = (0.55, 0.38, 0.07)
                delay = rng.choices((0, 1, 2), odds)[0]
                target = D.add_months(month, delay)
                if target > D.END:
                    continue  # the opening is still being filled when the data ends
                first, end = target, D.month_end(target)
                if dept == "ai_automation":
                    first = max(first, self.ai_start + D.DAY)
                if self.frozen(dept, end):
                    continue
                if self.frozen(dept, first):
                    first = self.freeze[1] + D.DAY
                days = self.start_days(first, end) or self.working_days(first, end)
                if not days:
                    continue
                reason = "new_position" if i < growth else "replacement"
                day = rng.choice(days)
                self.schedule(day, "hire", dept, reason)
                self.pipeline[dept].append(day)
        if month in self.headcount_targets:
            self.land_headcount(month, self.headcount_targets[month])
        # 6. The days of the month, in order.
        day = month
        while day <= last:
            self.process_day(day)
            day += D.DAY
        # 7. Month-end bookkeeping: realized denominators settle the windows.
        rows = [
            (p, p.key in at_start)
            for p in self.persons
            if p.hire <= last and (p.exit is None or p.exit >= month)
        ]
        self.month_rows[month] = rows
        averages: dict[tuple[str, str], float] = {}
        end_count = 0
        for p, started in rows:
            seg = self.segment(p)
            active_end = p.exit is None or p.exit > last
            averages[seg] = averages.get(seg, 0) + 0.5 * started + 0.5 * active_end
            end_count += active_end
        for seg in counts:
            for kind in ("quit", "dismissal"):
                self.window_for(kind, seg, month).settle(averages.get(seg, 0.0))
        self.window_for("promotion", None, month).settle(end_count)
        for seg in counts:
            self.realized.setdefault(seg, {})[month] = averages.get(seg, 0.0)
        self.realized.setdefault("promotion", {})[month] = float(end_count)

    def plan_support_decline(self, index: int, month: dt.date) -> None:
        """Finance's plan for support under the freeze, re-forecast each month: today's people,
        less the month's expected leavers at the scenario's office rates and its scheduled
        moves into the AI team."""
        rate = self.quit_rate["support"] + self.dismissal_rate["support"]
        count = len(self.dept_people["customer_support"])
        moves = sum(
            1
            for d, src, _ in self.ai_transfers
            if src == "customer_support" and month <= d <= D.month_end(month)
        )
        planned = round(count * (1 - rate)) - moves
        self.plan["customer_support"][index] = planned
        self.budget_plan["customer_support"][index] = planned

    def settled_quits(
        self, month: dt.date, last: dt.date, people: list[Person], n: int, count: int
    ) -> list[Person]:
        """South's hourly resignations once it has settled: the key person's team gets its
        headcount's share of the month's count (a running remainder keeps it exact over time),
        so its rate matches the rest of South instead of running high with new replacements."""
        rng = self.rng
        pinned = next(t for t in self.teams[self.story.key_department] if t.pinned is not None)
        expected = n * len(pinned.members) / count if count else 0.0
        # Scattered like a real count around what's due (this month's share plus what earlier
        # months left), so the running remainder keeps the team on South's rate over time.
        due = max(0.0, expected + self.settled_carry)
        want = rng.binomialvariate(math.ceil(2 * due), due / math.ceil(2 * due)) if due else 0
        self.settled_carry += expected - want
        team = [p for p in people if p.team is pinned]
        rest = [p for p in people if p.team is not pinned]
        chosen = _weighted_pick(rng, team, self.balanced_weights(team, month), min(want, n))
        others = n - len(chosen)
        chosen += _weighted_pick(rng, rest, self.balanced_weights(rest, month), others)
        for p in chosen:
            self.plan_exit(p, month, last, True, False)
        return chosen

    def frozen(self, dept: str, day: dt.date) -> bool:
        return dept == "customer_support" and self.freeze[0] <= day <= self.freeze[1]

    def wave(
        self, month: dt.date, last: dt.date, people: list[Person], total: int, protected: set[int]
    ) -> list[Person]:
        """South's resignations in the wave quarter, concentrated in the key person's team and
        in the streak group (long overtime streaks, no promotion in 24 months)."""
        rng = self.rng
        in_window = month in self.wave_months
        need_months = self.streak_months
        # The streak group at month end: the key site's hourly heavy-overtime workers with
        # 24+ months since a promotion. Only those already at 25+ months on the 1st may leave
        # as members, so their membership holds whatever the exit date.
        group = [
            p
            for p in self.active.values()
            if p.site_key == SITE_OF[self.story.key_department]
            and p.hourly
            and p.heavy
            and p.hire < month
            and self.msp(p, last) >= need_months
        ]
        protected.update(p.key for p in group)
        group_keys = {p.key for p in group}
        safe = {p.key for p in group if self.msp(p, month) >= need_months + 1}
        group_quits = 0
        if in_window:
            expected = self.streak_rate * len(group) / (1 + self.streak_rate / 2)
            group_quits = math.floor(expected + self.streak_carry + 0.5)
            self.streak_carry += expected - group_quits
        team = [p for p in people if p.team is not None and p.team.pinned is not None]
        team_safe = [p for p in team if p.key in safe]
        team_other = [p for p in team if p.key not in group_keys]
        # The team's average size this month is about its size now, less a quarter of its
        # leavers (replacements trail them), so q = rate * (size - q / 4).
        pinned = next(t for t in self.teams[self.story.key_department] if t.pinned is not None)
        rate = self.key_team_rates[month]
        expected = rate * len(pinned.members) / (1 + rate / 4)
        want = math.floor(expected + self.key_team_carry + 0.5)
        self.key_team_carry += expected - want
        chosen: list[Person] = []
        if in_window:
            from_group = min(
                len(team_safe), group_quits, max(round(want * 0.8), want - len(team_other))
            )
            chosen += rng.sample(team_safe, from_group)
            chosen += rng.sample(team_other, min(len(team_other), want - from_group))
            others = [p for p in people if p.key in safe and p not in chosen and p not in team]
            chosen += rng.sample(others, min(len(others), max(0, group_quits - from_group)))
            outside = [
                p for p in people if p.key not in group_keys and p not in chosen and p not in team
            ]
        else:
            chosen += rng.sample(team, min(len(team), want))
            outside = [p for p in people if p not in chosen and p not in team]
        remaining = max(0, total - len(chosen))
        chosen += _weighted_pick(
            rng, outside, [self.exit_weight(p, month) for p in outside], remaining
        )
        for p in chosen:
            if p.key in safe and in_window:
                p.streak_protect = True
            self.plan_exit(p, month, last, True, True)
            self.wave_quitters.append(p)
        return chosen

    # --- one day -----------------------------------------------------------------------------

    def process_day(self, day: dt.date) -> None:
        actions = self.agenda.pop(day, [])
        order = {"manager_gone": 0, "ai_transfer": 1, "transfer": 1, "promotion": 1, "hire": 2}
        for action in sorted((a for a in actions if a[0] != "exit"), key=lambda a: order[a[0]]):
            getattr(self, f"do_{action[0]}")(day, *action[1:])
        if day.month == 4 and day.day == 1:
            self.reviews(day)
        for action in actions:
            if action[0] == "exit":
                self.do_exit(day, *action[1:])

    def do_manager_gone(self, day: dt.date, team: Team) -> None:
        if self.frozen(team.dept, day):
            others = [t for t in self.teams[team.dept] if t is not team]
            if not others:
                team.manager = self.heads[team.dept]
                for member in team.members:
                    self.set_state(member, day)
                return
            self.teams[team.dept].remove(team)
            for member in list(team.members):
                target = min(others, key=lambda t: len(t.members))
                member.team = target
                target.members.append(member)
                self.set_state(member, day)
            team.members.clear()
            return
        successor = self.new_person(day, team.dept, manager_job(team.dept), "manager")
        successor.pattern = self.rng.randrange(3)
        self.start(successor, day, "replacement")
        team.manager = successor
        for member in team.members:
            self.set_state(member, day)

    def start(self, person: Person, day: dt.date, reason: str) -> None:
        self.active[person.key] = person
        self.dept_people[person.dept][person.key] = person
        self.set_state(person, day)
        self.set_pay(person, day, self.hire_pay(person.job, day), "hire")
        self.add_event(person, day, "hire", reason)

    def entry_level(self, family: str) -> int:
        """The level a new individual contributor starts at: some experienced hires start one
        level up (none in support). The same odds for every hire, before 2023 too."""
        return 2 if self.rng.random() < ENTRY_LEVEL_2.get(family, 0.2) else 1

    def do_hire(self, day: dt.date, dept: str, reason: str) -> None:
        family = FAMILY[dept]
        job = job_at(family, self.entry_level(family))
        assert job is not None
        person = self.new_person(day, dept, job, "ic")
        self.join_team(person)
        person.heavy = person.hourly and self.rng.random() < self.heavy_share(person)
        person.pattern = self.rng.randrange(3)
        self.start(person, day, reason)

    def do_promotion(self, day: dt.date, person: Person) -> None:
        job = job_at(person.job.family, person.job.level + 1)
        assert job is not None
        old = person.base_pay()
        rate = self.toward_band(person, job, day, *PROMOTION_RAISE)
        amount = self.raised(person, rate)
        person.job = job
        assert amount > old
        person.promotions.append(day)
        self.set_state(person, day)
        self.set_pay(person, day, amount, "promotion")
        self.add_event(person, day, "promotion", "career_progression")

    def move(self, person: Person, dept: str, job: Job, role: str = "ic") -> None:
        if person.team is not None:
            person.team.members.remove(person)
            person.team = None
        del self.dept_people[person.dept][person.key]
        person.dept, person.job, person.role = dept, job, role
        self.dept_people[dept][person.key] = person
        if role == "ic":
            self.join_team(person)

    def do_transfer(self, day: dt.date, person: Person, dept: str) -> None:
        self.move(person, dept, person.job)
        self.set_state(person, day)
        self.add_event(person, day, "transfer", "internal_move")

    def do_ai_transfer(
        self, day: dt.date, person: Person, raise_: float | None, source: str, first: bool
    ) -> None:
        if first:
            job = JOBS["head_of_ai_automation_5"]
        elif source == "customer_support":
            job = JOBS["ai_operations_specialist_1"]
        elif source == "technology":
            job = JOBS["senior_ai_engineer_3"]
        else:
            job = JOBS["ai_automation_engineer_2"]
        if raise_ is None:
            raise_ = self.toward_band(person, job, day, 0.04, 0.20)
        amount = self.raised(person, raise_)
        if source == "customer_support":
            # The support-to-AI fact is the average of these changes: keep it off an exact
            # 4-decimal half, where summing in another order would round it the other way.
            old = person.annualized()
            while True:
                change = pct_e4(old, amount)
                total = sum(self.support_moves) + change
                if (2 * total) % (2 * (len(self.support_moves) + 1)) != len(self.support_moves) + 1:
                    break
                amount += 10000
            self.support_moves.append(change)
        if first:
            self.move(person, "ai_automation", job, "head")
            self.heads["ai_automation"] = person
            self.teams["ai_automation"].append(Team("ai_automation", person))
        else:
            self.move(person, "ai_automation", job)
        self.set_state(person, day)
        self.set_pay(person, day, amount, "transfer")
        self.add_event(person, day, "transfer", "ai_team_staffing")

    def do_exit(self, day: dt.date, person: Person, kind: str, reason: str) -> None:
        person.exit, person.exit_type, person.exit_reason = day, kind, reason
        person.periods[-1][1] = day
        person.pay[-1][1] = day
        self.add_event(person, day, "exit", reason)
        del self.active[person.key]
        del self.dept_people[person.dept][person.key]
        if person.team is not None:
            person.team.members.remove(person)
        if person.role == "manager":
            team = next(t for t in self.teams[person.dept] if t.manager is person)
            if day + D.DAY <= D.END:
                self.schedule(day + D.DAY, "manager_gone", team)

    def reviews(self, day: dt.date) -> None:
        """The yearly pay review on 1 April: one salary_adjustment per person employed since
        60 days before, 0% raises included (#40), calibrated so the year's average realized
        change is the scenario's salary budget."""
        people = [
            p
            for p in self.active.values()
            if p.hire <= day - dt.timedelta(days=60)
            and (p.planned_exit is None or p.planned_exit > day)
            and day not in p.event_dates
        ]
        drawn = [self.review_raise() for _ in people]
        rates = [r for r, _ in drawn]
        for _ in range(6):
            realized = [
                pct_e4(p.annualized(), self.annualized_after(p, r)) / 10000
                for p, r in zip(people, rates, strict=True)
            ]
            gap = self.salary_budget - sum(realized) / len(realized)
            if abs(gap) < 0.00002:
                break
            rates = [r + gap if r > 0 else r for r in rates]
        for person, rate, (_, reason) in zip(people, rates, drawn, strict=True):
            if rate > 0:
                self.set_pay(person, day, self.raised(person, rate), reason)
            self.add_event(person, day, "salary_adjustment", reason)

    def annualized_after(self, person: Person, rate: float) -> int:
        amount = self.raised(person, rate)
        return amount * HOURS_PER_YEAR if person.hourly else amount
