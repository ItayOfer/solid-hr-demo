"""Daily life from 1 January 2023: leave, rosters, clock punches and overtime (P2-T2).

Works on the careers simulated by hr_datagen.people. Every rate the daily data carries is
planted by quota on the exact denominators the marts will use:

- sick leave: person-weeks with a sick day, by week, with winter higher than summer, so the
  illness absence rate at the rostered sites is 2.4% over the whole history;
- unpaid leave: added to hourly person-weeks without sick leave until the absence rate of hourly
  workers at North and South is 3.3%;
- missing clock-outs: 0.8% of clocked-in days, 6% at South from 10 March to 20 April 2025;
- overtime: hours per worker-week per site and month, exactly as planned; workers with heavy
  overtime (and no AI planner yet) work overtime every week they work, so their streaks hold.

Everyone at North, South and support is rostered on every working day they are not on vacation
or unpaid leave (#41); head-office staff have no shifts and no punches. Salaried staff never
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
from hr_datagen.people import SITE_OF, STREAK_WINDOW, Careers, Person

START_ORD = D.START.toordinal()
END_ORD = D.END.toordinal()
MON0 = dt.date(2022, 12, 26).toordinal()  # week 0; week 1 starts on 2 January 2023
SITES = ("head_office", "north", "south", "support")
SITE_CODE = {s: i for i, s in enumerate(SITES)}
NORTH, SOUTH, SUPPORT = 1, 2, 3
PLANNER_LIVE = {NORTH: dt.date(2024, 7, 1).toordinal(), SOUTH: dt.date(2025, 6, 2).toordinal()}
CLOCKS_REPLACED = dt.date(2025, 3, 10).toordinal()
WRINKLE = (dt.date(2025, 3, 10).toordinal(), dt.date(2025, 4, 20).toordinal())
WINDOW = (STREAK_WINDOW[0].toordinal(), STREAK_WINDOW[1].toordinal())

ILLNESS_RATE = 0.024  # illness_absence_rate_weekly
ABSENCE_RATE = 0.033  # absence_rate_weekly
MISSING_RATE = 0.008
MISSING_RATE_WRINKLE = 0.06
UNIT = 0.05  # overtime is planted in 3-minute units
MAX_UNITS_PER_DAY = 68  # 3.4 hours: a late shift still ends before midnight
HEAVY_FLOOR = 30  # 1.5 hours: a heavy worker's overtime week always counts as one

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


def overtime_target(site: int, month: dt.date) -> float:
    """Average weekly overtime per hourly worker planned for a site and month, before scaling
    January to October to the rate's target. November and December are the planted peaks."""
    if month.month >= 11:
        return {
            (NORTH, 2023): 7.5,
            (SOUTH, 2023): 7.5,
            (NORTH, 2024): 4.5,
            (SOUTH, 2024): 9.5,
            (NORTH, 2025): 4.4,
            (SOUTH, 2025): 4.8,
            (NORTH, 2026): 4.3,
            (SOUTH, 2026): 4.5,
        }[(site, month.year)]
    if site == NORTH:
        return 3.85 if month < dt.date(2024, 7, 1) else 3.5
    if month < dt.date(2024, 7, 1):
        return 3.8
    return 4.0 if month < dt.date(2025, 6, 1) else 3.55


@dataclass
class Calendar:
    """One person's days from max(hire, 1 January 2023) to min(exit, 30 November 2026)."""

    d0: int
    d1: int
    site: bytearray
    hourly: bytearray
    leave: dict[int, str] = field(default_factory=dict)
    missing: set[int] = field(default_factory=set)
    overtime: dict[int, int] = field(default_factory=dict)  # day -> 3-minute units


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
        self.seed = seed
        self.rng = random.Random(f"{seed}:daily")
        self.holidays = {d.toordinal() for d in careers.holidays}
        self.work = bytearray(
            1 if (dt.date.fromordinal(o).weekday() < 5 and o not in self.holidays) else 0
            for o in range(START_ORD, END_ORD + 1)
        )
        self.peak = bytearray(
            1
            if (dt.date.fromordinal(o).month == 12)
            or (dt.date.fromordinal(o).month == 11 and dt.date.fromordinal(o).day >= 15)
            else 0
            for o in range(START_ORD, END_ORD + 1)
        )
        self.month_of = [month_index(dt.date.fromordinal(o)) for o in range(START_ORD, END_ORD + 1)]
        self.people = [p for p in careers.persons if p.exit is None or p.exit >= D.START]
        self.cal: dict[int, Calendar] = {}
        self.requests: list[LeaveRequest] = []
        self.weeks: dict[str, dict[int, list[int]]] = {"h": {}, "r": {}, "o": {}}
        self.pw_group: dict[tuple[int, int], str] = {}
        self.marked: dict[str, set[tuple[int, int]]] = {"sick": set(), "unpaid": set()}
        self.by_key = {p.key: p for p in self.people}

    # --- calendars ---------------------------------------------------------------------------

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
            cal = Calendar(d0, d1, site, hourly)
            self.cal[p.key] = cal
            for o in range(d0, d1 + 1):
                if not self.work[o - START_ORD]:
                    continue
                w = week_of(o)
                if (p.key, w) in self.pw_group:
                    continue
                code = site[o - d0]
                group = "o" if code == 0 else ("h" if hourly[o - d0] and code != SUPPORT else "r")
                self.pw_group[(p.key, w)] = group
                self.weeks[group].setdefault(w, []).append(p.key)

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
            and WINDOW[0] <= o <= WINDOW[1]
            and cal.site[o - cal.d0] == SOUTH
            and cal.hourly[o - cal.d0] == 1
        )

    def free(self, p: Person, cal: Calendar, o: int, kind: str) -> bool:
        if o < cal.d0 or o > cal.d1 or not self.work[o - START_ORD] or o in cal.leave:
            return False
        if p.streak_protect and p.exit is not None and o >= p.exit.toordinal() - 49:
            return False
        if kind == "vacation":
            if self.peak[o - START_ORD] and cal.site[o - cal.d0] in (NORTH, SOUTH):
                return False
            if self.in_window(p, cal, o):
                return False
        return True

    def keeps_two_days(self, p: Person, cal: Calendar, days: list[int]) -> bool:
        """In the streak window, each week touched keeps two working days without leave."""
        if not p.heavy:
            return True
        taken = set(days)
        for w in {week_of(o) for o in days if self.in_window(p, cal, o)}:
            monday = MON0 + 7 * w
            left = [
                o
                for o in range(monday, monday + 7)
                if cal.d0 <= o <= cal.d1
                and self.work[o - START_ORD]
                and o not in cal.leave
                and o not in taken
            ]
            if len(left) < 2:
                return False
        return True

    def take(self, p: Person, cal: Calendar, kind: str, days: list[int], requested: int) -> None:
        for o in days:
            cal.leave[o] = kind
        self.requests.append(
            LeaveRequest(p.employee_id, kind, days[0], days[-1], len(days), "approved", requested)
        )

    def run_of(self, p: Person, cal: Calendar, start: int, length: int, kind: str) -> list[int]:
        """Up to `length` consecutive working days from `start` that are free for `kind`."""
        days, o = [], start
        while len(days) < length and o <= cal.d1:
            if self.work[o - START_ORD]:
                if not self.free(p, cal, o, kind):
                    break
                days.append(o)
            elif o in cal.leave:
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
                if total >= 5:
                    blocks.append(5)
                    total -= 5
                    if total >= 5 and rng.random() < 0.5:
                        blocks.append(5)
                        total -= 5
                while total > 0:
                    size = min(total, rng.choice((1, 1, 2, 2, 3)))
                    blocks.append(size)
                    total -= size
                for size in blocks:
                    for _ in range(40):
                        if size == 5:
                            start = MON0 + 7 * week_of(rng.randint(ys, ye))
                            days = [
                                o
                                for o in range(start, start + 5)
                                if ys <= o <= ye and self.work[o - START_ORD]
                            ]
                            if len(days) < 3 or not all(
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
                        if rng.random() < 0.06:
                            self.refused(p, cal, ys, ye)
                        break

    def refused(self, p: Person, cal: Calendar, ys: int, ye: int) -> None:
        """A vacation request that was rejected or cancelled: no leave taken."""
        rng = self.rng
        start = rng.randint(ys, ye)
        days = [o for o in range(start, min(start + 7, ye + 1)) if self.work[o - START_ORD]]
        days = [o for o in days if o not in cal.leave][: rng.randint(1, 5)]
        if not days:
            return
        status = "rejected" if rng.random() < 0.6 else "cancelled"
        requested = max(days[0] - rng.randint(10, 60), p.hire.toordinal())
        self.requests.append(
            LeaveRequest(p.employee_id, "vacation", days[0], days[-1], len(days), status, requested)
        )

    # --- sick and unpaid leave by quota ------------------------------------------------------

    @staticmethod
    def season(w: int) -> float:
        """Winter runs higher than summer (sick_days_winter / sick_days_summer facts)."""
        month = dt.date.fromordinal(MON0 + 7 * w).month
        return 1 + 0.2713 * math.cos(2 * math.pi * (month - 1) / 12)

    def mark(self, kind: str, key: int, days: list[int]) -> None:
        for o in days:
            self.marked[kind].add((key, week_of(o)))

    def sick_leave(self) -> None:
        rng = self.rng
        base = {"h": 1.12, "r": 0.80, "o": 1.0}
        weeks = sorted({w for g in ("h", "r") for w in self.weeks[g] if w >= 1})
        rostered = sum(len(self.weeks[g].get(w, [])) for g in ("h", "r") for w in weeks)
        weighted = sum(
            base[g] * self.season(w) * len(self.weeks[g].get(w, []))
            for g in ("h", "r")
            for w in weeks
        )
        scale = {"h": ILLNESS_RATE * rostered / weighted, "o": 0.0185}
        scale["r"] = scale["h"]
        lengths = (1, 2, 3, 4, 5, 6, 7, 8, 10)
        length_weights = (22, 26, 26, 14, 6, 2, 2, 1, 1)
        carry = {"h": 0.0, "r": 0.0, "o": 0.0}
        for w in sorted({w for g in self.weeks for w in self.weeks[g] if w >= 1}):
            for g in ("h", "r", "o"):
                keys = self.weeks[g].get(w, [])
                expected = base[g] * scale[g] * self.season(w) * len(keys)
                if g == "o":
                    expected = scale["o"] * self.season(w) * len(keys)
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
                    if not starts:
                        continue
                    length = rng.choices(lengths, length_weights)[0]
                    if length <= len(starts):
                        # A short spell starts early enough to end within its week.
                        starts = starts[: len(starts) - length + 1]
                    days = self.run_of(p, cal, rng.choice(starts), length, "sick")
                    if not days or not self.keeps_two_days(p, cal, days):
                        days = days[:1]
                        if not days or not self.keeps_two_days(p, cal, days):
                            continue
                    requested = min(days[0] + rng.choice((0, 0, 0, 1, 1, 2)), END_ORD)
                    self.take(p, cal, "sick", days, requested)
                    self.mark("sick", key, days)
                    need -= 1

    def unpaid_leave(self) -> None:
        rng = self.rng
        weeks = sorted(w for w in self.weeks["h"] if w >= 1)
        hourly = sum(len(self.weeks["h"][w]) for w in weeks)
        sick = sum(1 for w in weeks for k in self.weeks["h"][w] if (k, w) in self.marked["sick"])
        total = round(ABSENCE_RATE * hourly) - sick
        carry = 0.0
        for w in sorted({w for g in self.weeks for w in self.weeks[g] if w >= 1}):
            for g in ("h", "r", "o"):
                keys = self.weeks[g].get(w, [])
                if g == "h":
                    expected = total * len(keys) / hourly
                    want = math.floor(expected + carry + 0.5)
                    carry += expected - want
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
                        if self.free(p, cal, o, "unpaid") and self.group_of_day(cal, o) == g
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
                    if not days or not self.keeps_two_days(p, cal, days):
                        continue
                    requested = max(days[0] - rng.randint(3, 25), p.hire.toordinal())
                    self.take(p, cal, "unpaid", days, requested)
                    self.mark("unpaid", key, days)
                    want -= 1

    def keep_rosters(self) -> None:
        """#41: anyone at a rostered site on the 15th, not on leave that day, has a shift that
        month. Where vacation or unpaid leave took every shift, give the last day back."""
        for p in self.people:
            cal = self.cal[p.key]
            for month in D.months(dt.date.fromordinal(cal.d0), dt.date.fromordinal(cal.d1)):
                day15 = month.replace(day=15).toordinal()
                if not (cal.d0 <= day15 <= cal.d1) or cal.site[day15 - cal.d0] == 0:
                    continue
                if day15 in cal.leave:
                    continue
                first = max(month.toordinal(), cal.d0)
                last = min(D.month_end(month).toordinal(), cal.d1)
                days = [
                    o
                    for o in range(first, last + 1)
                    if self.work[o - START_ORD] and cal.site[o - cal.d0] != 0
                ]
                if not days or any(cal.leave.get(o) in (None, "sick") for o in days):
                    continue
                self.give_back(p, cal, days)

    def give_back(self, p: Person, cal: Calendar, days: list[int]) -> None:
        """Shorten the vacation or unpaid request covering the last of `days` by that day."""
        target = days[-1]
        for request in self.requests:
            if (
                request.employee_id == p.employee_id
                and request.status == "approved"
                and request.start <= target <= request.end
            ):
                covered = [o for o in range(request.start, request.end + 1) if cal.leave.get(o)]
                if covered[-1] == target and len(covered) > 1:
                    request.end = covered[-2]
                elif covered[0] == target and len(covered) > 1:
                    request.start = covered[1]
                else:
                    continue
                request.days -= 1
                del cal.leave[target]
                return

    # --- shifts, missing clock-outs and overtime ---------------------------------------------

    def shift_days(self, cal: Calendar) -> list[int]:
        return [
            o
            for o in range(cal.d0, cal.d1 + 1)
            if self.work[o - START_ORD]
            and cal.site[o - cal.d0] != 0
            and cal.leave.get(o) not in ("vacation", "unpaid")
        ]

    def worked_days(self, cal: Calendar) -> list[int]:
        return [o for o in self.shift_days(cal) if cal.leave.get(o) != "sick"]

    def missing_clock_outs(self) -> None:
        rng = self.rng
        buckets: dict[tuple[int, int, bool], list[tuple[int, int]]] = {}
        for p in self.people:
            cal = self.cal[p.key]
            for o in self.worked_days(cal):
                site = cal.site[o - cal.d0]
                wrinkle = site == SOUTH and WRINKLE[0] <= o <= WRINKLE[1]
                key = (site, self.month_of[o - START_ORD], wrinkle)
                buckets.setdefault(key, []).append((p.key, o))
        carry: dict[tuple[int, bool], float] = {}
        for bucket in sorted(buckets):
            site, _, wrinkle = bucket
            days = buckets[bucket]
            expected = (MISSING_RATE_WRINKLE if wrinkle else MISSING_RATE) * len(days)
            c = carry.get((site, wrinkle), 0.0)
            want = math.floor(expected + c + 0.5)
            carry[(site, wrinkle)] = c + expected - want
            order = list(range(len(days)))
            rng.shuffle(order)
            for i in order:
                if want <= 0:
                    break
                key, o = days[i]
                p, cal = self.by_key[key], self.cal[key]
                if self.in_window(p, cal, o):
                    monday = MON0 + 7 * week_of(o)
                    others = [
                        d
                        for d in range(monday, monday + 7)
                        if d != o
                        and cal.d0 <= d <= cal.d1
                        and self.work[d - START_ORD]
                        and d not in cal.leave
                        and d not in cal.missing
                    ]
                    if len(others) < 2:
                        continue
                cal.missing.add(o)
                want -= 1

    def coins(self, p: Person, cal: Calendar) -> dict[int, bool]:
        """Whether a worker without heavy overtime (or under the AI planner) works overtime in
        a week: about a third of weeks, most weeks in the peak, never more than 4 in a row."""
        rng = random.Random(f"{self.seed}:coins:{p.key}")
        result, run = {}, 0
        for w in range(week_of(cal.d0), week_of(cal.d1) + 1):
            month = dt.date.fromordinal(MON0 + 7 * w).month
            on = rng.random() < (0.85 if month >= 11 else 0.35)
            if on and run >= 4:
                on = False
            run = run + 1 if on else 0
            result[w] = on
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
        planned: dict[tuple[int, dt.date], float] = {}
        worker_weeks = hours = 0.0
        for (site, month), rows in groups.items():
            ww = sum(last - first + 1 for _, _, first, last in rows) / 7
            planned[(site, month)] = ww
            if month.month <= 10:
                worker_weeks += ww
                hours += ww * overtime_target(site, month)
        # January to October average exactly 3.7 hours (overtime_hours_weekly).
        scale = 3.7 * worker_weeks / hours
        coins: dict[int, dict[int, bool]] = {}
        for site, month in sorted(groups):
            rows = groups[(site, month)]
            target = overtime_target(site, month) * (scale if month.month <= 10 else 1.0)
            units = round(target * planned[(site, month)] / UNIT)
            segments = []  # [days, weight, floor, calendar]
            for p, cal, first, last in rows:
                days = [
                    o
                    for o in range(first, last + 1)
                    if self.work[o - START_ORD]
                    and cal.site[o - cal.d0] != 0
                    and cal.leave.get(o) is None
                    and o not in cal.missing
                ]
                by_week: dict[int, list[int]] = {}
                for o in days:
                    by_week.setdefault(week_of(o), []).append(o)
                for w, wdays in by_week.items():
                    live = PLANNER_LIVE[site] <= wdays[0]
                    if p.heavy and not live:
                        segments.append([wdays, 1.7 * len(wdays), HEAVY_FLOOR, cal])
                        continue
                    if p.key not in coins:
                        coins[p.key] = self.coins(p, cal)
                    if coins[p.key][w]:
                        segments.append([wdays, 1.0 * len(wdays), 0, cal])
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
                    if not self.work[o - START_ORD]:
                        continue
                    i = o - cal.d0
                    site, hourly = cal.site[i], cal.hourly[i]
                    kind = cal.leave.get(o)
                    scheduled = site != 0 and kind not in ("vacation", "unpaid")
                    if kind is not None:
                        m = (self.month_of[o - START_ORD], kind)
                        leave[m] = leave.get(m, 0) + 1
                    if not scheduled:
                        if kind is not None:
                            lines.append(
                                f"{emp},{dates[o]},{SITES[site]},{basis[hourly]},"
                                f"false,true,{kind},0,false,\n"
                            )
                        continue
                    shift_class = 0 if hourly else (2 if site == SUPPORT else 1)
                    start, end = PATTERNS[SHIFT_CLASSES[shift_class]][p.pattern]
                    method = 1 if site in PLANNER_LIVE and o >= PLANNER_LIVE[site] else 0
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
                            t_out = t_in + (end - start) * 60 + units * 180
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
                        devices = DEVICES[
                            -SOUTH if site == SOUTH and o >= CLOCKS_REPLACED else site
                        ]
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
        self.unpaid_leave()
        self.keep_rosters()
        self.missing_clock_outs()
        self.overtime()
