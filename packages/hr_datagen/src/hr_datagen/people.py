"""Who works at Parcelo and how their careers move (docs/phases/P2.md, P2-T2).

Builds the people employed on 1 January 2023, each with a career back to their hire date, then
simulates January 2023 to November 2026 month by month: exits, promotions and transfers are
planted by quota (the count each rate or planted fact implies), and hires fill each department
to its planned headcount. Days are processed in order, so every assignment period has a manager
employed on each of its days and every pay review lands once a year.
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

KEY_PERSON_ID = 4012
KEY_TEAM_SIZE = 40
KEY_PERSON_HIRE = dt.date(2019, 8, 19)
SALARY_BUDGET = 0.038  # the salary_increase_budget rate's target
PROMOTION_RATE = 0.08  # promotions per employee per year
HOURS_PER_YEAR = 2080

# Monthly voluntary and involuntary exit rates by (site, pay basis), from scenario rates.
QUIT_RATE = {"north": 0.025, "south": 0.025, "head_office": 0.027, "support": 0.027}
INVOLUNTARY_RATE = {"north": 0.014, "south": 0.014, "head_office": 0.0115, "support": 0.0115}
# South's planted turnover wave (beat "cost") and its slow settling before the planner.
SOUTH_QUITS = {
    dt.date(2025, 1, 1): 0.075,
    dt.date(2025, 2, 1): 0.075,
    dt.date(2025, 3, 1): 0.030,
}
SOUTH_SETTLING = (dt.date(2025, 4, 1), dt.date(2025, 12, 1), 0.028)
KEY_TEAM_QUITS = {dt.date(2025, 1, 1): 7, dt.date(2025, 2, 1): 7, dt.date(2025, 3, 1): 3}
STREAK_GROUP_RATE = 0.15  # fact streak_no_promotion_voluntary_turnover_jan_feb_2025
WAVE_MONTHS = (dt.date(2025, 1, 1), dt.date(2025, 2, 1))
# South's overworked group keeps its streaks through the wave: no vacation, no full week off.
STREAK_WINDOW = (dt.date(2024, 11, 11), dt.date(2025, 3, 2))
SUPPORT_FREEZE = (dt.date(2025, 1, 1), dt.date(2025, 12, 31))
AI_TEAM_START = dt.date(2024, 5, 1)

# The AI and Automation team fills partly by transfers (fact transfers_into_ai_team: 16).
# (date, source department, raise). Support agents average a 12% raise (support_to_ai_pay_change).
AI_TRANSFERS = (
    (dt.date(2024, 5, 6), "technology", 0.10),  # becomes the team's head
    (dt.date(2024, 5, 6), "technology", 0.05),
    (dt.date(2024, 5, 20), "operations", 0.08),
    (dt.date(2024, 6, 17), "customer_support", 0.10),
    (dt.date(2024, 7, 15), "operations", 0.08),
    (dt.date(2024, 8, 12), "customer_support", 0.14),
    (dt.date(2024, 9, 9), "technology", 0.05),
    (dt.date(2024, 10, 14), "customer_support", 0.11),
    (dt.date(2024, 11, 11), "operations", 0.08),
    (dt.date(2024, 12, 2), "customer_support", 0.13),
    (dt.date(2025, 1, 13), "customer_support", 0.12),
    (dt.date(2025, 2, 10), "customer_support", 0.09),
    (dt.date(2025, 4, 7), "customer_support", 0.15),
    (dt.date(2025, 6, 9), "customer_support", 0.12),
    (dt.date(2025, 8, 11), "customer_support", 0.11),
    (dt.date(2025, 10, 6), "customer_support", 0.13),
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


def inflation(year: int) -> float:
    """Pay scales are in 2023 dollars; each year moves them about 3.5%."""
    return 1.035 ** (year - 2023)


def pct_e4(old: int, new: int) -> int:
    """(new - old) / old in ten-thousandths, rounded half away from zero (NUMBER(7,4))."""
    diff = new - old
    sign = -1 if diff < 0 else 1
    return sign * ((2 * abs(diff) * 10000 + old) // (2 * old))


@dataclass(eq=False)
class Team:
    dept: str
    manager: Person
    pinned: int | None = None  # a fixed size (employee 4012's team)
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

    def annualized(self) -> int:
        """Current yearly base pay in cents."""
        row = self.pay[-1]
        return row[2] * HOURS_PER_YEAR if row[2] is not None else row[3]

    def last_promotion(self, day: dt.date) -> dt.date:
        found = [p for p in self.promotions if p <= day]
        return max(found) if found else self.hire

    def employed_on(self, day: dt.date) -> bool:
        return self.hire <= day and (self.exit is None or self.exit >= day)


SITE_OF: dict[str, str] = {}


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
    """The simulation. After run(): persons (everyone in the data), plans and budgets inputs."""

    def __init__(self, scenario: dict[str, Any], seed: int) -> None:
        self.scenario = scenario
        self.seed = seed
        self.rng = random.Random(f"{seed}:careers")
        self.names = random.Random(f"{seed}:names")
        SITE_OF.clear()
        SITE_OF.update({d["id"]: d["site"] for d in scenario["departments"]})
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
        self.carry: dict[Any, float] = {}
        self.month_rows: dict[dt.date, list[tuple[Person, bool]]] = {}
        self.next_key = 0
        self.holidays = D.public_holidays()
        self.wave_quitters: list[Person] = []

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
        old = person.pay[-1][2] if person.hourly else person.pay[-1][3]
        if person.hourly:
            return _round_rate(old * (1 + rate))
        return _round_salary(old * (1 + rate))

    def join_team(self, person: Person, day: dt.date, team: Team | None = None) -> None:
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

    def tenure_hire(self, mean_years: float, latest: dt.date = dt.date(2022, 12, 30)) -> dt.date:
        years = self.rng.expovariate(1 / mean_years)
        day = latest - dt.timedelta(days=int(years * 365.25))
        if day < D.FOUNDED:
            day = D.FOUNDED + dt.timedelta(days=self.rng.randrange(0, 400))
        return day

    def build_initial(self) -> None:
        rng = self.rng
        start = {d["id"]: d["headcount_start"] for d in self.scenario["departments"]}
        # Executive office: the founder-CEO and five chiefs.
        ceo = self.new_person(D.FOUNDED, "executive", JOBS["chief_executive_officer"], "exec")
        ceo.chief = "ceo"
        self.ceo = ceo
        for chief, job_id in CHIEFS.items():
            hire = D.FOUNDED + dt.timedelta(days=rng.randrange(0, 7 * 365))
            person = self.new_person(hire, "executive", JOBS[job_id], "exec")
            person.chief = chief
            self.chiefs[chief] = person
        assert start["executive"] == 1 + len(CHIEFS)
        for dept in self.dept_ids:
            if dept == "executive" or start[dept] == 0:
                continue
            head_hire = dt.date(2010, 6, 1) + dt.timedelta(days=rng.randrange(0, 9 * 365))
            head = self.new_person(head_hire, dept, head_job(dept), "head")
            self.heads[dept] = head
            count = TEAMS[dept]
            if count == 1:
                self.teams[dept].append(Team(dept, head))
            else:
                for index in range(count):
                    if dept == "south_picking" and index == 0:
                        hire = KEY_PERSON_HIRE
                    else:
                        hire = self.tenure_hire(4.5, dt.date(2022, 6, 30))
                    manager = self.new_person(hire, dept, manager_job(dept), "manager")
                    team = Team(dept, manager)
                    if dept == "south_picking" and index == 0:
                        team.pinned = KEY_TEAM_SIZE
                        self.key_person = manager
                    self.teams[dept].append(team)
            ics = start[dept] - 1 - (count if count > 1 else 0)
            family = FAMILY[dept]
            mean = {"fulfilment": 2.6, "support": 2.3}.get(family, 3.6)
            for _ in range(ics):
                hire = self.tenure_hire(mean)
                level = 1
                tenure = (D.START - hire).days / 365.25
                if tenure >= 1.0 and rng.random() < 0.45:
                    level = 2
                    if tenure >= 2.5 and rng.random() < 0.4:
                        level = 3
                job = job_at(family, level)
                assert job is not None
                person = self.new_person(hire, dept, job, "ic")
                self.join_team(person, D.START)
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
        """The career before 2023: promotions to today's level, yearly pay reviews, and
        managers who were already employed at the time (only people still employed on
        1 January 2023 are in the data, so a period's manager is the nearest one up the
        2023 chain who was already hired)."""
        rng = self.rng
        level = person.job.level
        family = person.job.family
        promos: list[dt.date] = []
        if person.role == "ic" and level > 1:
            for _ in range(20):
                earliest = person.hire + dt.timedelta(days=270)
                span = (dt.date(2022, 12, 15) - earliest).days
                if span <= 0:
                    break
                picks = sorted(
                    earliest + dt.timedelta(days=rng.randrange(span)) for _ in range(level - 1)
                )
                gaps = all((b - a).days >= 240 for a, b in zip(picks, picks[1:], strict=False))
                if gaps and all(p.month != 4 or p.day != 1 for p in picks):
                    promos = picks
                    break
            if len(promos) != level - 1:
                level = 1 + len(promos)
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
                person.job = job
                person.promotions.append(day)
                amount = max(
                    self.raised(person, rng.uniform(0.07, 0.12)),
                    self.hire_pay(job, day) if job.pay_basis == "salaried" else 0,
                )
                if amount <= (person.pay[-1][2] or person.pay[-1][3]):
                    amount = self.raised(person, 0.08)
                self.set_pay(person, day, amount, "promotion")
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
        (index 46). 2023 carries the most growth; headcount reaches 860 in December 2023."""
        departments = {d["id"]: d for d in self.scenario["departments"]}
        n = len(self.months)
        growing = [
            d for d in self.dept_ids if d not in ("customer_support", "ai_automation", "executive")
        ]

        def curve(g1: float) -> list[float]:
            points = [(-1, 0.0), (11, g1), (23, 0.55), (35, 0.79), (n - 1, 1.0)]
            values = []
            for m in range(n):
                for (a, va), (b, vb) in zip(points, points[1:], strict=False):
                    if a <= m <= b:
                        values.append(va + (vb - va) * (m - a) / (b - a))
                        break
            return values

        support = departments["customer_support"]["headcount_start"]
        fixed = departments["executive"]["headcount_start"] + support
        g1 = 0.25
        while True:
            g = curve(g1)
            total = fixed + sum(
                round(
                    departments[d]["headcount_start"]
                    + (departments[d]["headcount_end"] - departments[d]["headcount_start"]) * g[11]
                )
                for d in growing
            )
            if total >= 860 or g1 > 0.6:
                break
            g1 += 0.0005
        g = curve(g1)
        for dept in self.dept_ids:
            spec = departments[dept]
            a, b = spec["headcount_start"], spec["headcount_end"]
            if dept in growing or dept == "executive":
                self.plan[dept] = [round(a + (b - a) * g[m]) for m in range(n)]
            elif dept == "ai_automation":
                first = self.months.index(AI_TEAM_START)
                self.plan[dept] = [
                    0 if m < first else round(b * ((m - first + 1) / (n - first)) ** 0.6)
                    for m in range(n)
                ]
            else:  # customer support: flat, frozen in 2025, then replaces leavers (set later)
                self.plan[dept] = [a] * n

    # --- monthly simulation ------------------------------------------------------------------

    def run(self) -> None:
        self.build_initial()
        self.build_plan()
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

    def exit_weight(self, person: Person, month: dt.date) -> float:
        years = (month - person.hire).days / 365.25
        if years < 0.5:
            return 2.0
        if years < 1:
            return 1.5
        if years < 3:
            return 1.0
        return 0.55

    def quota(self, key: Any, expected: float) -> int:
        """Round a planned count with a running remainder, so totals land on the rate."""
        carry = self.carry.get(key, 0.0)
        count = max(0, math.floor(expected + carry + 0.5))
        self.carry[key] = carry + expected - count
        return count

    def settle(self, key: Any, expected: float, realized: float) -> None:
        """Replace a month's expected count with the one its realized denominator implies."""
        self.carry[key] = self.carry.get(key, 0.0) + realized - expected

    def msp(self, person: Person, day: dt.date) -> int:
        return D.whole_months(person.last_promotion(day), day)

    def plan_exit(
        self, person: Person, month: dt.date, last: dt.date, voluntary: bool, wave: bool
    ) -> None:
        rng = self.rng
        first = max(month, person.hire + D.DAY)
        options = [
            first + dt.timedelta(days=i)
            for i in range((last - first).days + 1)
            if first + dt.timedelta(days=i) not in person.event_dates
        ]
        day = rng.choice(options)
        person.planned_exit = day
        person.busy_month = month
        if voluntary:
            reason = _choice(rng, WAVE_REASONS if wave else VOLUNTARY_REASONS)
        else:
            reason = _choice(rng, INVOLUNTARY_REASONS[person.job.pay_basis])
        self.schedule(day, "exit", person, "voluntary" if voluntary else "involuntary", reason)

    def simulate_month(self, index: int, month: dt.date) -> None:
        rng = self.rng
        last = D.month_end(month)
        at_start = {k for k, p in self.active.items() if p.hire <= month}
        moves: dict[str, int] = {d: 0 for d in self.dept_ids}
        # 1. Scripted transfers into the AI team.
        for day, source, raise_ in AI_TRANSFERS:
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
            if site == "south" and dt.date(2024, 11, 1) <= month <= dt.date(2025, 3, 1):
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
        wave_protected: set[int] = set()
        if month in KEY_TEAM_QUITS:
            exits += self.wave(month, last, by_segment, counts, wave_protected)
        for seg in sorted(counts):
            site, basis = seg
            people = [p for p in by_segment.get(seg, []) if p.planned_exit is None]
            rate = QUIT_RATE[site]
            if site == "south" and month in SOUTH_QUITS:
                rate = SOUTH_QUITS[month]
            elif site == "south" and SOUTH_SETTLING[0] <= month <= SOUTH_SETTLING[1]:
                rate = SOUTH_SETTLING[2]
            if not (site == "south" and basis == "hourly" and month in KEY_TEAM_QUITS):
                n = self.quota(("quit", seg), rate * counts[seg])
                chosen = _weighted_pick(
                    rng, people, [self.exit_weight(p, month) for p in people], n
                )
                for p in chosen:
                    self.plan_exit(p, month, last, True, False)
                exits += chosen
            # involuntary
            people = [
                p
                for p in by_segment.get(seg, [])
                if p.planned_exit is None and p.key not in wave_protected
            ]
            if (
                site == "south"
                and basis == "hourly"
                and STREAK_WINDOW[0] <= month < dt.date(2025, 3, 1)
            ):
                people = [p for p in people if not p.heavy]
            n = self.quota(("invol", seg), INVOLUNTARY_RATE[site] * counts[seg])
            chosen = _weighted_pick(rng, people, [self.exit_weight(p, month) for p in people], n)
            for p in chosen:
                self.plan_exit(p, month, last, False, False)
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
        # 4. Promotions by quota.
        expected = PROMOTION_RATE / 12 * sum(self.plan[d][index] for d in self.dept_ids)
        n = self.quota("promotion", expected)
        pool = [
            p
            for p in self.active.values()
            if p.role == "ic"
            and p.job.level < 3
            and job_at(p.job.family, p.job.level + 1) is not None
            and p.busy_month != month
            and p.planned_exit is None
            and D.whole_months(p.last_promotion(month), month) >= 9
            and not (
                p.heavy
                and p.site_key == "south"
                and dt.date(2024, 11, 1) <= month <= dt.date(2025, 2, 1)
            )
        ]
        weights = [(0.35 if p.heavy else 1.0) * (0.6 if p.job.level == 2 else 1.0) for p in pool]
        for p in _weighted_pick(rng, pool, weights, n):
            days = [
                d
                for d in self.working_days(month, last)
                if d not in p.event_dates and not (d.month == 4 and d.day == 1)
            ]
            p.busy_month = month
            self.schedule(rng.choice(days), "promotion", p)
        # 5. Hires to the planned headcount.
        for dept in self.dept_ids:
            if dept == "customer_support" and month == dt.date(2026, 1, 1):
                self.plan[dept] = [len(self.dept_people[dept])] * len(self.months)
            if self.frozen(dept, month) or (dept == "ai_automation" and month < AI_TEAM_START):
                continue
            projected = len(self.dept_people[dept]) + moves[dept]
            need = self.plan[dept][index] - projected
            before = self.plan[dept][index - 1] if index else self.start_headcount[dept]
            growth = max(0, self.plan[dept][index] - before)
            days = self.working_days(month, last)
            if dept == "ai_automation":
                days = [d for d in days if d > dt.date(2024, 5, 6)]
            for i in range(max(0, need)):
                reason = "new_position" if i < growth else "replacement"
                self.schedule(rng.choice(days), "hire", dept, reason)
        # 6. The days of the month, in order.
        day = month
        while day <= last:
            self.process_day(day)
            day += D.DAY
        # 7. Month-end bookkeeping: realized denominators settle the quotas.
        rows = [
            (p, p.key in at_start)
            for p in self.persons
            if p.hire <= last and (p.exit is None or p.exit >= month)
        ]
        self.month_rows[month] = rows
        start_counts: dict[tuple[str, str], float] = {}
        end_count = 0
        for p, started in rows:
            seg = self.segment(p)
            active_end = p.exit is None or p.exit > last
            start_counts[seg] = (
                start_counts.get(seg, 0) + (0.5 if started else 0) + (0.5 if active_end else 0)
            )
            end_count += active_end
        for seg, count in counts.items():
            site, basis = seg
            rate = QUIT_RATE[site]
            if site == "south" and month in SOUTH_QUITS:
                rate = SOUTH_QUITS[month]
            elif site == "south" and SOUTH_SETTLING[0] <= month <= SOUTH_SETTLING[1]:
                rate = SOUTH_SETTLING[2]
            realized = start_counts.get(seg, 0.0)
            self.settle(("quit", seg), rate * count, rate * realized)
            self.settle(
                ("invol", seg), INVOLUNTARY_RATE[site] * count, INVOLUNTARY_RATE[site] * realized
            )
        self.settle("promotion", expected, PROMOTION_RATE / 12 * end_count)

    def frozen(self, dept: str, day: dt.date) -> bool:
        return dept == "customer_support" and SUPPORT_FREEZE[0] <= day <= SUPPORT_FREEZE[1]

    def wave(
        self,
        month: dt.date,
        last: dt.date,
        by_segment: dict[tuple[str, str], list[Person]],
        counts: dict[tuple[str, str], int],
        protected: set[int],
    ) -> list[Person]:
        """South's resignations in Q1 2025, concentrated in employee 4012's team and in the
        group with long overtime streaks and no promotion in 24 months (the streak group)."""
        rng = self.rng
        seg = ("south", "hourly")
        people = [p for p in by_segment.get(seg, []) if p.planned_exit is None]
        total = self.quota(("quit", seg), SOUTH_QUITS[month] * counts[seg])
        in_window = month in WAVE_MONTHS
        # The streak group at month end: South hourly, heavy overtime, 24+ months since a
        # promotion. Only those at 25+ months on the 1st may leave as members.
        group = [
            p
            for p in self.active.values()
            if p.site_key == "south"
            and p.hourly
            and p.heavy
            and p.hire < month
            and self.msp(p, last) >= 24
        ]
        protected.update(p.key for p in group)
        safe = {p.key for p in group if self.msp(p, month) >= 25}
        group_quits = 0
        if in_window:
            group_quits = self.quota(
                "streak_group", STREAK_GROUP_RATE * len(group) / (1 + STREAK_GROUP_RATE / 2)
            )
        team = [p for p in people if p.team is not None and p.team.pinned is not None]
        team_safe = [p for p in team if p.key in safe]
        team_other = [p for p in team if p.key not in {g.key for g in group}]
        want = KEY_TEAM_QUITS[month]
        chosen: list[Person] = []
        if in_window:
            from_group = min(
                len(team_safe), group_quits, max(round(want * 0.8), want - len(team_other))
            )
            chosen += rng.sample(team_safe, from_group)
            chosen += rng.sample(team_other, min(len(team_other), want - from_group))
            others = [p for p in people if p.key in safe and p not in chosen and p not in team]
            more = max(0, group_quits - from_group)
            chosen += rng.sample(others, min(len(others), more))
            outside = [
                p
                for p in people
                if p.key not in {g.key for g in group} and p not in chosen and p not in team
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

    def do_hire(self, day: dt.date, dept: str, reason: str) -> None:
        family = FAMILY[dept]
        level = 1
        if family not in ("fulfilment", "support") and self.rng.random() < 0.2:
            level = 2
        elif family == "fulfilment" and self.rng.random() < 0.08:
            level = 2
        job = job_at(family, level)
        assert job is not None
        person = self.new_person(day, dept, job, "ic")
        self.join_team(person, day)
        person.heavy = person.hourly and self.rng.random() < self.heavy_share(person)
        person.pattern = self.rng.randrange(3)
        self.start(person, day, reason)

    def do_promotion(self, day: dt.date, person: Person) -> None:
        job = job_at(person.job.family, person.job.level + 1)
        assert job is not None
        old = person.pay[-1][2] or person.pay[-1][3]
        person.job = job
        amount = self.raised(person, self.rng.uniform(0.07, 0.12))
        if not person.hourly:
            amount = max(amount, _round_salary(job.pay * inflation(day.year) * 0.94))
        assert amount > old
        person.promotions.append(day)
        self.set_state(person, day)
        self.set_pay(person, day, amount, "promotion")
        self.add_event(person, day, "promotion", "career_progression")

    def move(self, person: Person, day: dt.date, dept: str, job: Job, role: str = "ic") -> None:
        if person.team is not None:
            person.team.members.remove(person)
            person.team = None
        del self.dept_people[person.dept][person.key]
        person.dept, person.job, person.role = dept, job, role
        self.dept_people[dept][person.key] = person
        if role == "ic":
            self.join_team(person, day)

    def do_transfer(self, day: dt.date, person: Person, dept: str) -> None:
        self.move(person, day, dept, person.job)
        self.set_state(person, day)
        self.add_event(person, day, "transfer", "internal_move")

    def do_ai_transfer(
        self, day: dt.date, person: Person, raise_: float, source: str, first: bool
    ) -> None:
        if first:
            job = JOBS["head_of_ai_automation_5"]
            self.move(person, day, "ai_automation", job, "head")
            self.heads["ai_automation"] = person
            self.teams["ai_automation"].append(Team("ai_automation", person))
        else:
            job = JOBS[
                "ai_operations_specialist_1"
                if source == "customer_support"
                else "senior_ai_engineer_3"
                if person.job.level == 3
                else "ai_automation_engineer_2"
            ]
            self.move(person, day, "ai_automation", job)
        self.set_state(person, day)
        self.set_pay(person, day, self.raised(person, raise_), "transfer")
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
        change is the salary budget."""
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
            gap = SALARY_BUDGET - sum(realized) / len(realized)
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
