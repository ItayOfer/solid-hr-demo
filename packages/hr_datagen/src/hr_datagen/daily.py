"""Daily life from 1 January 2023: rosters, leave, clock punches and overtime (P2-T2).

Works on the careers simulated by hr_datagen.people. Each rate the daily data carries is planted
exactly over its window on the denominators the marts will use, then spread over weeks, months
and days with seasons and seeded noise, so single weeks and months vary:

- sick leave: person-weeks with a sick day, winter higher than summer, with flu waves, so the
  illness absence rate at the rostered sites over the whole history is the scenario's;
- unpaid leave: added to hourly person-weeks without sick leave until the absence rate of
  hourly workers at North and South is the scenario's;
- missing clock-outs: the scenario's baseline, exactly over South's 2024, scattered elsewhere,
  and its post-replacement level over the weeks after South's clocks change;
- overtime: hours per worker-week exactly over January to October and over each planted peak,
  varying by month and week; heavy-overtime workers on manual rosters work overtime every week
  they work, so their streaks hold.

The fulfilment centres run seven days a week: hourly workers have five rotating days a week, six
in some peak weeks. Support and site managers work Monday to Friday. Everyone at North, South and
support is rostered (#41); head-office staff have no shifts and no punches. Salaried staff never
clock more than their scheduled hours, so they log no overtime.
"""

from __future__ import annotations

import datetime as dt
import math
import random
from dataclasses import dataclass, field
from pathlib import Path

from hr_datagen import dates as D
from hr_datagen.org import JOBS
from hr_datagen.people import SITE_OF, Careers, Person

START_ORD = D.START.toordinal()
END_ORD = D.END.toordinal()
MON0 = dt.date(2022, 12, 26).toordinal()  # week 0; week 1 starts on 2 January 2023
SITES = ("head_office", "north", "south", "support")
SITE_CODE = {s: i for i, s in enumerate(SITES)}
NORTH, SOUTH, SUPPORT = 1, 2, 3

UNIT = 0.05  # overtime is planted in 3-minute units
MAX_UNITS_PER_DAY = 68  # 3.4 hours: a late shift still ends before midnight
HEAVY_FLOOR = 30  # 1.5 hours: a heavy worker's overtime week always counts as one
# The generator's choices for the peaks the scenario plants no fact for.
OTHER_PEAKS = {(NORTH, 2025): 4.4, (NORTH, 2026): 4.3, (SOUTH, 2026): 4.5}
# January to October overtime per worker-week, before the whole period is scaled to the
# scenario's rate: by site and period, then by month. The AI planner cuts everyday overtime by
# about a fifth, more than the gentle build-up to the peak, so the drop shows month by month;
# South, still planning by hand after North's planner, runs higher until its own.
OT_LEVEL = {"by_hand": {NORTH: 4.0, SOUTH: 3.85}, "by_hand_after_north": 4.2, "planner": 3.2}
OT_SEASON = (0.92, 0.94, 0.98, 0.99, 1.0, 1.01, 1.0, 1.02, 1.04, 1.1)
PLANNER_SEASON_CAP = 1.02  # under the planner, no overtime build-up from August to October
SICK_SEASON_AMPLITUDE = 0.2713  # winter about 1.66 times summer
# Days off for rotating rosters (Monday 0): a pair per week, rotating every two weeks.
OFF_PAIRS = ((5, 6), (6, 0), (0, 1), (1, 2), (2, 3), (3, 4), (4, 5))

# Shift patterns: (start, end) in minutes after midnight, 30-minute unpaid break, 8 paid hours.
PATTERNS = {
    "hourly": ((360, 870), (480, 990), (720, 1230)),
    "site_salaried": ((420, 930), (480, 990), (540, 1050)),
    "support": ((480, 990), (600, 1110), (720, 1230)),
}
SHIFT_CLASSES = ("hourly", "site_salaried", "support")
BREAK = 30
DEVICES = {
    NORTH: ("N-TC-01", "N-TC-02", "N-TC-03", "N-TC-04"),
    SOUTH: ("S-TC-01", "S-TC-02", "S-TC-03", "S-TC-04"),
    -SOUTH: ("S-TC2-01", "S-TC2-02", "S-TC2-03", "S-TC2-04"),  # after the replacement
    SUPPORT: ("SUP-TC-01", "SUP-TC-02"),
}


def week_of(ordinal: int) -> int:
    return (ordinal - MON0) // 7


def month_index(day: dt.date) -> int:
    return (day.year - 2023) * 12 + day.month - 1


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


@dataclass
class Calendar:
    """One person's days from max(hire, 1 January 2023) to min(exit, 30 November 2026)."""

    d0: int
    d1: int
    site: bytearray
    hourly: bytearray
    duty: bytearray
    leave: dict[int, str] = field(default_factory=dict)  # working days of approved leave
    blocked: set[int] = field(default_factory=set)  # every day inside an approved request
    missing: set[int] = field(default_factory=set)
    overtime: dict[int, int] = field(default_factory=dict)  # day -> 3-minute units
    requests: list[LeaveRequest] = field(default_factory=list)

    def on_duty(self, o: int) -> bool:
        return self.d0 <= o <= self.d1 and self.duty[o - self.d0] == 1

    def shift(self, o: int) -> bool:
        return self.on_duty(o) and (o not in self.blocked or self.leave.get(o) == "sick")

    def worked(self, o: int) -> bool:
        return self.on_duty(o) and o not in self.blocked


@dataclass
class LeaveRequest:
    employee_id: int
    leave_type: str
    start: int
    end: int
    days: int
    status: str
    requested: int


class Daily:
    def __init__(self, careers: Careers, seed: int) -> None:
        self.careers = careers
        self.story = careers.story
        self.seed = seed
        self.rng = random.Random(f"{seed}:daily")
        self.noise = random.Random(f"{seed}:daily-seasons")
        self.holidays = {d.toordinal() for d in careers.holidays}
        days = [dt.date.fromordinal(o) for o in range(START_ORD, END_ORD + 1)]
        self.weekday = bytes(d.weekday() for d in days)
        self.work = bytearray(
            1 if d.weekday() < 5 and d.toordinal() not in self.holidays else 0 for d in days
        )
        self.peak = bytearray(
            1 if d.month == 12 or (d.month == 11 and d.day >= 15) else 0 for d in days
        )
        self.month_of = [month_index(d) for d in days]
        self.people = [p for p in careers.persons if p.exit is None or p.exit >= D.START]
        self.cal: dict[int, Calendar] = {}
        self.requests: list[LeaveRequest] = []
        self.weeks: dict[str, dict[int, list[int]]] = {"h": {}, "r": {}, "o": {}}
        self.pw_group: dict[tuple[int, int], str] = {}
        self.marked: dict[str, set[tuple[int, int]]] = {"sick": set(), "unpaid": set()}
        self.by_key = {p.key: p for p in self.people}
        self._story_values()

    def _story_values(self) -> None:
        s = self.story
        self.planner = {
            NORTH: s.event("north_planner_live").toordinal(),
            SOUTH: s.event("south_planner_live").toordinal(),
        }
        assert s.events["north_planner_live"]["site"] == "north"
        assert s.events["south_planner_live"]["site"] == "south"
        assert s.events["south_clocks_replaced"]["site"] == "south"
        self.clocks_replaced = s.event("south_clocks_replaced").toordinal()
        first, last = s.window("south_missing_clock_out_after_replacement", "work_date")
        assert first == s.event("south_clocks_replaced")
        self.wrinkle = (first.toordinal(), last.toordinal())
        self.wrinkle_rate = s.fact("south_missing_clock_out_after_replacement")
        self.missing_rate = s.fact("south_missing_clock_out_baseline_2024")
        first, last = s.window("south_missing_clock_out_baseline_2024", "work_date")
        self.missing_window = (first.toordinal(), last.toordinal())
        self.illness_rate = s.rates["illness_absence_rate_weekly"]
        self.absence_rate = s.rates["absence_rate_weekly"]
        self.overtime_rate = s.rates["overtime_hours_weekly"]
        self.peaks = dict(OTHER_PEAKS)
        for fact in s.scenario["planted_facts"]:
            if fact["metric"] != "avg_weekly_overtime_hours":
                continue
            months = s.months(fact["id"])
            assert [m.month for m in months] == [11, 12], fact["id"]
            self.peaks[(SITE_CODE[fact["filters"]["site_id"]], months[0].year)] = fact["target"]
        self.key_site = SITE_CODE[SITE_OF[s.key_department]]
        first, last = self.careers.streak_window
        self.window = (first.toordinal(), last.toordinal())

    # --- calendars and rosters ---------------------------------------------------------------

    def build_calendars(self) -> None:
        for p in self.people:
            d0 = max(p.hire, D.START).toordinal()
            d1 = min(p.exit or D.END, D.END).toordinal()
            n = d1 - d0 + 1
            site, hourly = bytearray(n), bytearray(n)
            for start, end, dept, job_id, _ in p.periods:
                a = max(start.toordinal(), d0)
                b = min((end or D.END).toordinal(), d1)
                if a > b:
                    continue
                code = SITE_CODE[SITE_OF[dept]]
                flag = 1 if JOBS[job_id].pay_basis == "hourly" else 0
                site[a - d0 : b - d0 + 1] = bytes([code]) * (b - a + 1)
                hourly[a - d0 : b - d0 + 1] = bytes([flag]) * (b - a + 1)
            cal = Calendar(d0, d1, site, hourly, self.roster(p, d0, d1, site, hourly))
            self.cal[p.key] = cal
            for o in range(d0, d1 + 1):
                i = o - d0
                if site[i] == 0:
                    if not self.work[o - START_ORD]:
                        continue
                    group = "o"
                elif cal.duty[i]:
                    group = "h" if hourly[i] and site[i] != SUPPORT else "r"
                else:
                    continue
                w = week_of(o)
                if (p.key, w) not in self.pw_group:
                    self.pw_group[(p.key, w)] = group
                    self.weeks[group].setdefault(w, []).append(p.key)

    def roster(self, p: Person, d0: int, d1: int, site: bytearray, hourly: bytearray) -> bytearray:
        """The days a person is on duty at a rostered site, holidays excepted. Hourly workers at
        the fulfilment centres rotate two days off a week; in the peak some work six days."""
        rng = random.Random(f"{self.seed}:roster:{p.key}")
        offset = rng.randrange(7)
        six_days: dict[int, bool] = {}
        duty = bytearray(d1 - d0 + 1)
        for o in range(d0, d1 + 1):
            i = o - d0
            if site[i] == 0 or o in self.holidays:
                continue
            day = self.weekday[o - START_ORD]
            if hourly[i] and site[i] != SUPPORT:
                w = week_of(o)
                off = OFF_PAIRS[(offset + w // 2) % 7]
                if self.peak[o - START_ORD]:
                    if w not in six_days:
                        six_days[w] = rng.random() < 0.5
                    if six_days[w]:
                        off = off[:1]
                duty[i] = day not in off
            else:
                duty[i] = day < 5
        return duty

    def group_of_day(self, cal: Calendar, o: int) -> str:
        code = cal.site[o - cal.d0]
        if code == 0:
            return "o"
        return "h" if cal.hourly[o - cal.d0] and code != SUPPORT else "r"

    def in_window(self, p: Person, cal: Calendar, o: int) -> bool:
        """South's overworked hourly group during the streak window keeps two working days
        a week and takes no vacation."""
        return (
            p.heavy
            and self.window[0] <= o <= self.window[1]
            and cal.site[o - cal.d0] == self.key_site
            and cal.hourly[o - cal.d0] == 1
        )

    def free(self, p: Person, cal: Calendar, o: int, kind: str) -> bool:
        if o < cal.d0 or o > cal.d1 or not self.work[o - START_ORD]:
            return False
        if o in cal.leave or o in cal.blocked:
            return False
        if p.streak_protect and p.exit is not None and o >= p.exit.toordinal() - 49:
            return False
        if kind == "vacation":
            if self.peak[o - START_ORD] and cal.site[o - cal.d0] in (NORTH, SOUTH):
                return False
            if self.in_window(p, cal, o):
                return False
        return True

    def keeps_two_days(self, p: Person, cal: Calendar, start: int, end: int) -> bool:
        """In the streak window, each week a request touches keeps two days on duty."""
        if not p.heavy:
            return True
        for w in range(week_of(start), week_of(end) + 1):
            monday = MON0 + 7 * w
            if not any(
                self.in_window(p, cal, o)
                for o in range(monday, monday + 7)
                if cal.d0 <= o <= cal.d1
            ):
                continue
            left = [o for o in range(monday, monday + 7) if cal.worked(o) and not start <= o <= end]
            if len(left) < 2:
                return False
        return True

    def take(self, p: Person, cal: Calendar, kind: str, days: list[int], requested: int) -> None:
        for o in days:
            cal.leave[o] = kind
        cal.blocked.update(range(days[0], days[-1] + 1))
        request = LeaveRequest(
            p.employee_id, kind, days[0], days[-1], len(days), "approved", requested
        )
        cal.requests.append(request)
        self.requests.append(request)

    def run_of(self, p: Person, cal: Calendar, start: int, length: int, kind: str) -> list[int]:
        """Up to `length` consecutive working days from `start` that are free for `kind`."""
        days, o = [], start
        while len(days) < length and o <= cal.d1:
            if self.work[o - START_ORD]:
                if not self.free(p, cal, o, kind):
                    break
                days.append(o)
            elif o in cal.blocked:
                break
            o += 1
        return days

    # --- vacation ----------------------------------------------------------------------------

    def vacations(self) -> None:
        rng = self.rng
        for p in self.people:
            cal = self.cal[p.key]
            first_year = dt.date.fromordinal(cal.d0).year
            last_year = dt.date.fromordinal(cal.d1).year
            for year in range(first_year, last_year + 1):
                ys = max(cal.d0, dt.date(year, 1, 1).toordinal())
                ye = min(cal.d1, dt.date(year, 12, 31).toordinal())
                tenure = (dt.date.fromordinal(ys) - p.hire).days / 365.25
                entitlement = 10 if tenure < 1 else (13 if tenure < 5 else 15)
                total = round(entitlement * (ye - ys + 1) / 365 * rng.uniform(0.85, 1.0))
                blocks = []
                if total >= 10 and rng.random() < 0.3:
                    blocks.append(10)
                    total -= 10
                while total >= 5 and len(blocks) < 2:
                    blocks.append(5)
                    total -= 5
                while total > 0:
                    size = min(total, rng.choice((1, 1, 2, 2, 3)))
                    blocks.append(size)
                    total -= size
                for size in blocks:
                    for _ in range(40):
                        if size >= 5:
                            start = MON0 + 7 * week_of(rng.randint(ys, ye))
                            span = range(start, start + (5 if size == 5 else 12))
                            days = [o for o in span if ys <= o <= ye and self.work[o - START_ORD]]
                            if len(days) < size - 2 or not all(
                                self.free(p, cal, o, "vacation") for o in days
                            ):
                                continue
                        else:
                            start = rng.randint(ys, ye)
                            days = self.run_of(p, cal, start, size, "vacation")
                            if len(days) < size or days[-1] > ye:
                                continue
                        requested = max(days[0] - rng.randint(10, 70), p.hire.toordinal())
                        self.take(p, cal, "vacation", days, requested)
                        break

    def refused(self) -> None:
        """Vacation requests that were rejected or cancelled: spans clear of approved leave,
        with their working days counted as for approved ones. No leave is taken."""
        rng = self.rng
        for p in self.people:
            cal = self.cal[p.key]
            for _ in [r for r in cal.requests if r.leave_type == "vacation"]:
                if rng.random() >= 0.06:
                    continue
                for _ in range(20):
                    start = rng.randint(cal.d0, cal.d1)
                    days = []
                    o = start
                    size = rng.randint(1, 5)
                    while len(days) < size and o <= cal.d1 and o not in cal.blocked:
                        if self.work[o - START_ORD]:
                            days.append(o)
                        o += 1
                    if len(days) < size or not self.work[start - START_ORD]:
                        continue
                    status = "rejected" if rng.random() < 0.6 else "cancelled"
                    requested = max(days[0] - rng.randint(10, 60), p.hire.toordinal())
                    self.requests.append(
                        LeaveRequest(
                            p.employee_id,
                            "vacation",
                            days[0],
                            days[-1],
                            len(days),
                            status,
                            requested,
                        )
                    )
                    break

    # --- sick and unpaid leave by quota ------------------------------------------------------

    @staticmethod
    def season(w: int) -> float:
        """Winter runs higher than summer (sick_days_winter / sick_days_summer facts)."""
        month = dt.date.fromordinal(MON0 + 7 * w).month
        return 1 + SICK_SEASON_AMPLITUDE * math.cos(2 * math.pi * (month - 1) / 12)

    def flu_waves(self, weeks: list[int]) -> dict[int, float]:
        """A slowly moving week-to-week factor: some weeks bring a wave of illness."""
        level, result = 0.0, {}
        for w in weeks:
            level = 0.6 * level + 0.4 * self.noise.gauss(0, 0.3)
            result[w] = math.exp(level)
        return result

    def mark(self, kind: str, key: int, days: list[int]) -> None:
        for o in days:
            self.marked[kind].add((key, week_of(o)))

    def sick_leave(self) -> None:
        rng = self.rng
        base = {"h": 1.12, "r": 0.80, "o": 0.75}
        weeks = sorted({w for g in self.weeks for w in self.weeks[g] if w >= 1})
        waves = self.flu_waves(weeks)
        weight = {
            (g, w): base[g] * self.season(w) * waves[w] * len(self.weeks[g].get(w, []))
            for g in ("h", "r", "o")
            for w in weeks
        }
        rostered = sum(len(self.weeks[g].get(w, [])) for g in ("h", "r") for w in weeks)
        total = round(self.illness_rate * rostered)
        scale = total / sum(weight[(g, w)] for g in ("h", "r") for w in weeks)
        lengths = (1, 2, 3, 4, 5, 6, 7, 8, 10)
        length_weights = (22, 26, 26, 14, 6, 2, 2, 1, 1)
        carry = {"h": 0.0, "r": 0.0, "o": 0.0}
        for w in weeks:
            for g in ("h", "r", "o"):
                keys = self.weeks[g].get(w, [])
                expected = weight[(g, w)] * scale
                want = math.floor(expected + carry[g] + 0.5)
                carry[g] += expected - want
                already = sum(1 for k in keys if (k, w) in self.marked["sick"])
                need = want - already
                pool = [k for k in keys if (k, w) not in self.marked["sick"]]
                rng.shuffle(pool)
                for key in pool:
                    if need <= 0:
                        break
                    p, cal = self.by_key[key], self.cal[key]
                    monday = MON0 + 7 * w
                    starts = [
                        o
                        for o in range(monday, monday + 5)
                        if self.free(p, cal, o, "sick") and self.group_of_day(cal, o) == g
                    ]
                    on_duty = [o for o in starts if cal.on_duty(o)]
                    starts = on_duty or starts
                    if not starts:
                        continue
                    length = rng.choices(lengths, length_weights)[0]
                    if length <= len(starts):
                        # A short spell starts early enough to end within its week.
                        starts = starts[: len(starts) - length + 1]
                    days = self.run_of(p, cal, rng.choice(starts), length, "sick")
                    if not days or not self.keeps_two_days(p, cal, days[0], days[-1]):
                        days = days[:1]
                        if not days or not self.keeps_two_days(p, cal, days[0], days[-1]):
                            continue
                    requested = min(days[0] + rng.choice((0, 0, 0, 1, 1, 2)), END_ORD)
                    self.take(p, cal, "sick", days, requested)
                    self.mark("sick", key, days)
                    need -= 1

    def sick_days(self) -> None:
        """Land each sick-days fact exactly over its months: lengthen or shorten sick spells
        within their week, so the person-weeks off sick (the illness rate) stay as planted."""
        rng = self.rng
        for fact in self.story.scenario["planted_facts"]:
            if fact["metric"] != "sick_days_per_employee_month":
                continue
            assert set(fact["filters"]) == {"month_start_date"}, fact["id"]
            months = self.story.months(fact["id"])
            first = months[0].toordinal()
            last = D.month_end(months[-1]).toordinal()
            rows = sum(
                1
                for p in self.people
                for m in months
                if self.cal[p.key].d0 <= D.month_end(m).toordinal()
                and self.cal[p.key].d1 >= m.toordinal()
            )
            spells = [
                (p, r)
                for p in self.people
                for r in self.cal[p.key].requests
                if r.leave_type == "sick" and first <= r.start and r.end <= last
            ]
            rng.shuffle(spells)
            days = sum(
                1
                for p in self.people
                for o, kind in self.cal[p.key].leave.items()
                if kind == "sick" and first <= o <= last
            )
            gap = round(fact["target"] * rows) - days
            for p, request in spells:
                if gap == 0:
                    break
                cal = self.cal[p.key]
                if gap > 0:
                    o = request.end + 1
                    while o <= cal.d1 and not self.work[o - START_ORD]:
                        o += 1
                    if (
                        o > last
                        or week_of(o) != week_of(request.end)
                        or not self.free(p, cal, o, "sick")
                        or self.group_of_day(cal, o) != self.group_of_day(cal, request.end)
                        or not self.keeps_two_days(p, cal, request.start, o)
                    ):
                        continue
                    cal.leave[o] = "sick"
                    cal.blocked.update(range(request.end + 1, o + 1))
                    request.end, request.days, gap = o, request.days + 1, gap - 1
                else:
                    taken = [o for o in range(request.start, request.end + 1) if o in cal.leave]
                    if len(taken) < 2 or week_of(taken[-2]) != week_of(taken[-1]):
                        continue
                    del cal.leave[taken[-1]]
                    for o in range(taken[-2] + 1, request.end + 1):
                        cal.blocked.discard(o)
                    request.end, request.days, gap = taken[-2], request.days - 1, gap + 1

    def unpaid_leave(self) -> None:
        rng = self.rng
        weeks = sorted(w for w in self.weeks["h"] if w >= 1)
        hourly = sum(len(self.weeks["h"][w]) for w in weeks)
        sick = sum(1 for w in weeks for k in self.weeks["h"][w] if (k, w) in self.marked["sick"])
        total = round(self.absence_rate * hourly) - sick
        weights = [len(self.weeks["h"][w]) * self.noise.lognormvariate(0, 0.25) for w in weeks]
        planned = dict(zip(weeks, split(rng, total, weights), strict=True))
        for w in sorted({w for g in self.weeks for w in self.weeks[g] if w >= 1}):
            for g in ("h", "r", "o"):
                keys = self.weeks[g].get(w, [])
                if g == "h":
                    want = planned.get(w, 0)
                else:
                    want = sum(1 for _ in keys if rng.random() < 0.0025)
                pool = [
                    k
                    for k in keys
                    if (k, w) not in self.marked["sick"] and (k, w) not in self.marked["unpaid"]
                ]
                rng.shuffle(pool)
                for key in pool:
                    if want <= 0:
                        break
                    p, cal = self.by_key[key], self.cal[key]
                    monday = MON0 + 7 * w
                    starts = [
                        o
                        for o in range(monday, monday + 5)
                        if self.free(p, cal, o, "unpaid")
                        and self.group_of_day(cal, o) == g
                        and (g == "o" or cal.on_duty(o))
                    ]
                    if not starts:
                        continue
                    start = rng.choice(starts)
                    length = 1 if rng.random() < 0.7 else 2
                    days = [
                        o
                        for o in self.run_of(p, cal, start, length, "unpaid")
                        if week_of(o) == w and self.group_of_day(cal, o) == g
                    ]
                    if not days or not self.keeps_two_days(p, cal, days[0], days[-1]):
                        continue
                    requested = max(days[0] - rng.randint(3, 25), p.hire.toordinal())
                    self.take(p, cal, "unpaid", days, requested)
                    self.mark("unpaid", key, days)
                    want -= 1

    def keep_rosters(self) -> None:
        """#41: anyone at a rostered site on the 15th, not inside approved leave that day, has
        a shift that month. Where vacation or unpaid leave took every shift, give days back."""
        for p in self.people:
            cal = self.cal[p.key]
            for month in D.months(dt.date.fromordinal(cal.d0), dt.date.fromordinal(cal.d1)):
                day15 = month.replace(day=15).toordinal()
                if not (cal.d0 <= day15 <= cal.d1) or cal.site[day15 - cal.d0] == 0:
                    continue
                if day15 in cal.blocked:
                    continue
                first = max(month.toordinal(), cal.d0)
                last = min(D.month_end(month).toordinal(), cal.d1)
                if not any(cal.shift(o) for o in range(first, last + 1)):
                    self.give_back(cal, first, last)

    def give_back(self, cal: Calendar, first: int, last: int) -> None:
        """Shorten the person's vacation or unpaid requests in the month, from their ends,
        until a day on duty is free again."""
        requests = sorted(
            (
                r
                for r in cal.requests
                if r.leave_type in ("vacation", "unpaid") and r.start <= last and r.end >= first
            ),
            key=lambda r: r.end,
            reverse=True,
        )
        for request in requests:
            while True:
                taken = [o for o in range(request.start, request.end + 1) if o in cal.leave]
                dropped = taken[-1]
                new_end = taken[-2] if len(taken) > 1 else None
                for o in range((new_end or request.start - 1) + 1, request.end + 1):
                    cal.blocked.discard(o)
                del cal.leave[dropped]
                request.days -= 1
                if new_end is None:
                    cal.requests.remove(request)
                    self.requests.remove(request)
                else:
                    request.end = new_end
                if any(cal.shift(o) for o in range(first, last + 1)):
                    return
                if new_end is None:
                    break

    # --- missing clock-outs and overtime -----------------------------------------------------

    def missing_clock_outs(self) -> None:
        """The scenario's baseline, exactly over the fact's window (South in 2024) and scattered
        month by month elsewhere; the post-replacement level exactly over its weeks, worst at
        first."""
        rng, noise = self.rng, self.noise
        buckets: dict[tuple[int, int, int], list[tuple[int, int]]] = {}
        for p in self.people:
            cal = self.cal[p.key]
            for o in range(cal.d0, cal.d1 + 1):
                if not cal.worked(o):
                    continue
                site = cal.site[o - cal.d0]
                if site == SOUTH and self.wrinkle[0] <= o <= self.wrinkle[1]:
                    key = (site, -1, week_of(o))
                else:
                    key = (site, self.month_of[o - START_ORD], 0)
                buckets.setdefault(key, []).append((p.key, o))
        wants: dict[tuple[int, int, int], int] = {}
        exact = [
            b
            for b in buckets
            if b[0] == SOUTH
            and b[1] >= 0
            and self.missing_window[0] <= min(o for _, o in buckets[b]) <= self.missing_window[1]
        ]
        days = sum(len(buckets[b]) for b in exact)
        counts = split(
            rng,
            round(self.missing_rate * days),
            [len(buckets[b]) * noise.lognormvariate(0, 0.3) for b in exact],
        )
        wants.update(zip(exact, counts, strict=True))
        wrinkle = sorted(b for b in buckets if b[1] == -1)
        days = sum(len(buckets[b]) for b in wrinkle)
        fade = [1.6, 1.4, 1.2, 1.0, 0.8, 0.6, 0.5]
        weights = [
            len(buckets[b]) * fade[min(i, len(fade) - 1)] * noise.lognormvariate(0, 0.15)
            for i, b in enumerate(wrinkle)
        ]
        wants.update(
            zip(wrinkle, split(rng, round(self.wrinkle_rate * days), weights), strict=True)
        )
        for bucket in sorted(buckets):
            if bucket not in wants:
                rate = self.missing_rate * noise.lognormvariate(0, 0.3)
                wants[bucket] = rng.binomialvariate(len(buckets[bucket]), min(rate, 1.0))
        for bucket in sorted(buckets):
            want, entries = wants[bucket], buckets[bucket]
            order = list(range(len(entries)))
            rng.shuffle(order)
            for i in order:
                if want <= 0:
                    break
                key, o = entries[i]
                p, cal = self.by_key[key], self.cal[key]
                if self.in_window(p, cal, o):
                    monday = MON0 + 7 * week_of(o)
                    others = [
                        d
                        for d in range(monday, monday + 7)
                        if d != o and cal.worked(d) and d not in cal.missing
                    ]
                    if len(others) < 2:
                        continue
                cal.missing.add(o)
                want -= 1

    def coins(self, p: Person, cal: Calendar) -> dict[int, bool]:
        """Whether a worker works overtime in a week when it isn't a given: about a third of
        weeks for most, more under the AI planner for those who used to work every week, most
        weeks in the peak. In the streak window at the key site, never more than 4 in a row, so
        the streak group is exactly the heavy-overtime workers."""
        rng = random.Random(f"{self.seed}:coins:{p.key}")
        result, run = {}, 0
        for w in range(week_of(cal.d0), week_of(cal.d1) + 1):
            monday = MON0 + 7 * w
            month = dt.date.fromordinal(monday).month
            if p.heavy:
                chance = 0.9 if month >= 11 else 0.6
            else:
                chance = 0.85 if month >= 11 else 0.35
            on = rng.random() < chance
            o = min(max(monday, cal.d0), cal.d1)
            capped = (
                self.window[0] <= monday + 6
                and monday <= self.window[1]
                and cal.site[o - cal.d0] == self.key_site
            )
            if on and capped and run >= 4:
                on = False
            run = run + 1 if on else 0
            result[w] = on
        return result

    def overtime_targets(
        self, planned: dict[tuple[int, dt.date], float]
    ) -> dict[tuple[int, dt.date], float]:
        """Average weekly overtime per site and month: January to October varies by site,
        period, season and month, scaled so the whole period lands on the scenario's rate;
        each peak's November and December land together on its target."""
        noise = self.noise
        targets: dict[tuple[int, dt.date], float] = {}
        for site, month in sorted(planned):
            if month.month >= 11:
                continue
            live = month.toordinal() >= self.planner[site] - 14
            season = OT_SEASON[month.month - 1]
            if live:
                # The planner staffs for forecast demand: no overtime build-up to the peak.
                level, season = OT_LEVEL["planner"], min(season, PLANNER_SEASON_CAP)
            elif site == SOUTH and month.toordinal() >= self.planner[NORTH]:
                level = OT_LEVEL["by_hand_after_north"]
            else:
                level = OT_LEVEL["by_hand"][site]
            targets[(site, month)] = level * season * noise.lognormvariate(0, 0.07)
        weeks = sum(planned[k] for k in targets)
        hours = sum(targets[k] * planned[k] for k in targets)
        for k in targets:
            targets[k] *= self.overtime_rate * weeks / hours
        for (site, year), level in sorted(self.peaks.items()):
            months = [m for s, m in planned if s == site and m.year == year and m.month >= 11]
            months.sort()
            if not months:
                continue
            raw = {
                m: (0.93 if m.month == 11 else 1.07) * noise.lognormvariate(0, 0.05) for m in months
            }
            weeks = sum(planned[(site, m)] for m in months)
            hours = sum(raw[m] * planned[(site, m)] for m in months)
            for m in months:
                targets[(site, m)] = raw[m] * level * weeks / hours
        return targets

    def week_factors(self) -> dict[tuple[int, int], float]:
        """Week-to-week swings in overtime at each site, building through the peak."""
        result = {}
        for site in (NORTH, SOUTH):
            for w in range(0, week_of(END_ORD) + 1):
                monday = dt.date.fromordinal(MON0 + 7 * w)
                factor = self.noise.lognormvariate(0, 0.12)
                if monday.month == 11:
                    factor *= 0.8 + 0.4 * monday.day / 30
                elif monday.month == 12:
                    factor *= 0.7 if monday.day >= 21 else 1.15
                result[(site, w)] = factor
        return result

    def overtime(self) -> None:
        """Plant overtime per (site, month) on the hourly workers placed there at month end."""
        rng = self.rng
        groups: dict[tuple[int, dt.date], list[tuple[Person, Calendar, int, int]]] = {}
        for p in self.people:
            cal = self.cal[p.key]
            for month in D.months(dt.date.fromordinal(cal.d0), dt.date.fromordinal(cal.d1)):
                first = max(month.toordinal(), cal.d0)
                last = min(D.month_end(month).toordinal(), cal.d1)
                site = cal.site[last - cal.d0]
                if site in (NORTH, SOUTH) and cal.hourly[last - cal.d0]:
                    groups.setdefault((site, month), []).append((p, cal, first, last))
        planned = {
            key: sum(last - first + 1 for _, _, first, last in rows) / 7
            for key, rows in groups.items()
        }
        targets = self.overtime_targets(planned)
        factors = self.week_factors()
        coins: dict[int, dict[int, bool]] = {}
        for site, month in sorted(groups):
            rows = groups[(site, month)]
            units = round(targets[(site, month)] * planned[(site, month)] / UNIT)
            segments = []  # [days, weight, floor, calendar]
            for p, cal, first, last in rows:
                by_week: dict[int, list[int]] = {}
                for o in range(first, last + 1):
                    if cal.worked(o) and o not in cal.missing:
                        by_week.setdefault(week_of(o), []).append(o)
                for w, wdays in by_week.items():
                    factor = factors[(site, w)]
                    if p.heavy and wdays[0] < self.planner[site]:
                        segments.append([wdays, 1.7 * factor * len(wdays), HEAVY_FLOOR, cal])
                        continue
                    if p.key not in coins:
                        coins[p.key] = self.coins(p, cal)
                    if coins[p.key][w]:
                        segments.append([wdays, factor * len(wdays), 0, cal])
            self.allocate(rng, segments, units)

    def allocate(self, rng: random.Random, segments: list[list], units: int) -> None:
        if not segments or units <= 0:
            return
        caps = [MAX_UNITS_PER_DAY * len(s[0]) for s in segments]
        amounts = [0.0] * len(segments)
        fixed = [False] * len(segments)
        for _ in range(8):
            free_units = units - sum(a for a, f in zip(amounts, fixed, strict=True) if f)
            weight = sum(s[1] for s, f in zip(segments, fixed, strict=True) if not f)
            if weight <= 0:
                break
            changed = False
            for i, s in enumerate(segments):
                if fixed[i]:
                    continue
                amounts[i] = free_units * s[1] / weight
                if amounts[i] > caps[i]:
                    amounts[i], fixed[i], changed = caps[i], True, True
                elif amounts[i] < s[2]:
                    amounts[i], fixed[i], changed = min(s[2], caps[i]), True, True
            if not changed:
                break
        whole = [math.floor(a) for a in amounts]
        rest = units - sum(whole)
        order = sorted(range(len(segments)), key=lambda i: amounts[i] - whole[i], reverse=True)
        for i in order:
            if rest <= 0:
                break
            if whole[i] < caps[i]:
                whole[i] += 1
                rest -= 1
        for (days, _, _, cal), total in zip(segments, whole, strict=True):
            self.spread(rng, cal, days, total)

    def spread(self, rng: random.Random, cal: Calendar, days: list[int], total: int) -> None:
        """Split a week's overtime units over its days, each at most the daily cap."""
        weights = [rng.uniform(0.4, 1.6) for _ in days]
        scale = sum(weights)
        parts = [min(MAX_UNITS_PER_DAY, math.floor(total * w / scale)) for w in weights]
        rest = total - sum(parts)
        i = 0
        while rest > 0 and i < 10 * len(days):
            j = i % len(days)
            if parts[j] < MAX_UNITS_PER_DAY:
                parts[j] += 1
                rest -= 1
            i += 1
        for o, units in zip(days, parts, strict=True):
            if units > 0:
                cal.overtime[o] = units

    # --- shifts and punches ----------------------------------------------------------------

    @staticmethod
    def jitter(rng: random.Random) -> int:
        """Seconds to move an overtime day's clock-out off the planted minute: -17 to 17, so
        worked hours rounded to 2 decimals are unchanged. 0 (same seconds as the clock-in) comes
        up about as often as on other days, not one time in 35."""
        seconds = rng.randint(-17, 17)
        if seconds == 0 and rng.random() < 0.4:
            seconds = rng.choice((-1, 1)) * rng.randint(1, 17)
        return seconds

    def emit(self, day_csv: Path) -> None:
        """Make the rosters and punches (packed into integers, sorted when written) and the
        day-level facts the self-check needs: mart_fct_employee_day's columns to `day_csv`,
        overtime by month and week, and leave days by month."""
        rng = random.Random(f"{self.seed}:punches")
        self.shifts: list[int] = []
        self.punches: list[int] = []
        self.ot_month: dict[int, dict[int, int]] = {}
        self.ot_week: dict[int, dict[int, int]] = {}
        self.leave_month: dict[int, dict[tuple[int, str], int]] = {}
        dates = {o: dt.date.fromordinal(o).isoformat() for o in range(START_ORD, END_ORD + 1)}
        basis = ("salaried", "hourly")
        with day_csv.open("w", encoding="utf-8", newline="") as out:
            out.write(
                "employee_id,work_date,site_id,pay_basis,is_scheduled,is_on_leave,"
                "leave_type_id,punch_count,is_missing_clock_out,overtime_hours\n"
            )
            for p in self.people:
                emp = p.employee_id
                assert 0 < emp < 16384
                cal = self.cal[p.key]
                months = self.ot_month[p.key] = {}
                weeks = self.ot_week[p.key] = {}
                leave = self.leave_month[p.key] = {}
                lines = []
                for o in range(cal.d0, cal.d1 + 1):
                    i = o - cal.d0
                    site, hourly = cal.site[i], cal.hourly[i]
                    kind = cal.leave.get(o)
                    if kind is not None:
                        m = (self.month_of[o - START_ORD], kind)
                        leave[m] = leave.get(m, 0) + 1
                    if not cal.shift(o):
                        if kind is not None:
                            lines.append(
                                f"{emp},{dates[o]},{SITES[site]},{basis[hourly]},"
                                f"false,true,{kind},0,false,\n"
                            )
                        continue
                    shift_class = 0 if hourly else (2 if site == SUPPORT else 1)
                    start, end = PATTERNS[SHIFT_CLASSES[shift_class]][p.pattern]
                    method = 1 if site in self.planner and o >= self.planner[site] else 0
                    self.shifts.append(
                        ((((o * 16384 + emp) * 4 + site) * 4 + shift_class) * 4 + p.pattern) * 2
                        + method
                    )
                    count, missing, units = 0, False, 0
                    if kind != "sick":
                        missing = o in cal.missing
                        units = cal.overtime.get(o, 0) if hourly and not missing else 0
                        if units:
                            t_in = start * 60 - rng.randint(60, 420)
                            # The planted hours, give or take up to 17 seconds: worked hours are
                            # rounded to 2 decimals (0.01 h is 36 s), so they still come out
                            # exactly as planted, and the clock-out's seconds are its own.
                            t_out = t_in + (end - start) * 60 + units * 180 + self.jitter(rng)
                        elif rng.random() < (0.06 if hourly else 0.03):  # a late arrival
                            t_in = start * 60 + rng.randint(6, 28) * 60 + rng.randint(0, 59)
                            t_out = end * 60 + rng.randint(-180, 180)
                        else:
                            t_in = start * 60 - rng.randint(60, 420)
                            t_out = t_in + (end - start) * 60 - rng.randint(0, 240)
                        times = [(t_in, 0)]
                        double = not missing and rng.random() < 0.006
                        if double and rng.random() < 0.7:
                            times.append((t_in + rng.randint(5, 100), 0))
                        if not missing:
                            times.append((t_out, 1))
                            if double and len(times) == 2:
                                times.append((t_out + rng.randint(5, 100), 1))
                        replaced = site == SOUTH and o >= self.clocks_replaced
                        devices = DEVICES[-SOUTH if replaced else site]
                        for t, punch_type in times:
                            assert 0 < t < 86400
                            device = rng.randrange(len(devices))
                            self.punches.append(
                                ((((o * 86400 + t) * 16384 + emp) * 4 + site) * 4 + device) * 2
                                + punch_type
                            )
                        count = len(times)
                        if units:
                            m = self.month_of[o - START_ORD]
                            months[m] = months.get(m, 0) + units
                            w = week_of(o)
                            weeks[w] = weeks.get(w, 0) + units
                    overtime = "" if missing else f"{units * UNIT:.2f}"
                    lines.append(
                        f"{emp},{dates[o]},{SITES[site]},{basis[hourly]},true,"
                        f"{'true' if kind else 'false'},{kind or ''},{count},"
                        f"{'true' if missing else 'false'},{overtime}\n"
                    )
                out.write("".join(lines))

    def run(self) -> None:
        self.build_calendars()
        self.vacations()
        self.sick_leave()
        self.sick_days()
        self.unpaid_leave()
        self.keep_rosters()
        self.refused()
        self.missing_clock_outs()
        self.overtime()
