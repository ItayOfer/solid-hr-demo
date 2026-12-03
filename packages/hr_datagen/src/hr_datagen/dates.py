"""Calendar helpers for the generator: the scenario's dates, months, weeks and public holidays.

Weeks run Monday to Sunday. Everything stops on the scenario's end date, 30 November 2026.
"""

from __future__ import annotations

import datetime as dt

FOUNDED = dt.date(2010, 3, 1)
START = dt.date(2023, 1, 1)  # daily history starts here
END = dt.date(2026, 11, 30)  # the last day of data
FIRST_MONDAY = dt.date(2023, 1, 2)  # the first full week of daily data
DAY = dt.timedelta(days=1)


def add_months(month: dt.date, count: int) -> dt.date:
    """The first day of the month `count` months after the month of `month`."""
    years, index = divmod(month.month - 1 + count, 12)
    return dt.date(month.year + years, index + 1, 1)


def month_end(day: dt.date) -> dt.date:
    return add_months(day, 1) - DAY


def months(first: dt.date, last: dt.date) -> list[dt.date]:
    """Month starts from the month of `first` to the month of `last`, inclusive."""
    result, month = [], first.replace(day=1)
    while month <= last:
        result.append(month)
        month = add_months(month, 1)
    return result


def whole_months(start: dt.date, end: dt.date) -> int:
    """Complete months from `start` to `end`: the calendar months between them, less one when
    `end`'s day of the month is before `start`'s, unless `end` is the last day of its month (a
    month that runs out of days still counts). 15 January to 14 March is 1; 31 January to
    28 February is 1. 0 when `end` is before the first complete month."""
    count = (end.year - start.year) * 12 + end.month - start.month
    if end.day < start.day and end != month_end(end):
        count -= 1
    return max(count, 0)


def monday(day: dt.date) -> dt.date:
    return day - dt.timedelta(days=day.weekday())


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> dt.date:
    """The n-th given weekday (0 Monday) of a month; n = -1 for the last one."""
    if n > 0:
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))
    last = month_end(dt.date(year, month, 1))
    return last - dt.timedelta(days=(last.weekday() - weekday) % 7)


def _observed(day: dt.date) -> dt.date:
    """A fixed-date holiday on a Saturday is observed on the Friday, on a Sunday on the Monday."""
    if day.weekday() == 5:
        return day - DAY
    if day.weekday() == 6:
        return day + DAY
    return day


def public_holidays(first_year: int = 2010, last_day: dt.date = END) -> dict[dt.date, str]:
    """The holidays every Parcelo site observes, by date, sorted, up to `last_day`.

    US federal holidays except Columbus Day, on their observed dates. Juneteenth from 2021.
    """
    found: dict[dt.date, str] = {}

    def fixed(day: dt.date, name: str) -> None:
        observed = _observed(day)
        found[observed] = name if observed == day else f"{name} (observed)"

    for year in range(first_year, last_day.year + 2):
        fixed(dt.date(year, 1, 1), "New Year's Day")
        found[_nth_weekday(year, 1, 0, 3)] = "Martin Luther King Jr. Day"
        found[_nth_weekday(year, 2, 0, 3)] = "Presidents' Day"
        found[_nth_weekday(year, 5, 0, -1)] = "Memorial Day"
        if year >= 2021:
            fixed(dt.date(year, 6, 19), "Juneteenth")
        fixed(dt.date(year, 7, 4), "Independence Day")
        found[_nth_weekday(year, 9, 0, 1)] = "Labor Day"
        fixed(dt.date(year, 11, 11), "Veterans Day")
        found[_nth_weekday(year, 11, 3, 4)] = "Thanksgiving Day"
        fixed(dt.date(year, 12, 25), "Christmas Day")
    first = dt.date(first_year, 1, 1)
    return {d: found[d] for d in sorted(found) if first <= d <= last_day}
