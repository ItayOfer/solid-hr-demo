"""Employee numbers and work emails.

Employee numbers follow hire order, as an HR system hands them out. People who left before 2023
are not in the data, but they used numbers too, so the numbers of people hired before 2023 have
gaps. The gaps are sized so that the key person of spec/scenario.yml (key_people) gets their
employee id. People hired from 2023 on are all in the data and numbered without gaps.
"""

from __future__ import annotations

import random
import re
import unicodedata

from hr_datagen import dates as D
from hr_datagen.people import Careers

FIRST_ID = 1001


def assign_ids(careers: Careers, seed: int) -> None:
    rng = random.Random(f"{seed}:ids")
    before = sorted((p for p in careers.persons if p.hire < D.START), key=lambda p: (p.hire, p.key))
    after = sorted((p for p in careers.persons if p.hire >= D.START), key=lambda p: (p.hire, p.key))
    key = careers.key_person
    key_id = careers.story.key_id
    assert key is not None
    position = before.index(key)
    # Unused numbers (people who left before 2023) between the founder and the key person,
    # spread over the gaps by elapsed time, then the same density after the key person.
    ghosts = key_id - FIRST_ID - position
    assert ghosts >= 0
    spans = [(b.hire - a.hire).days for a, b in zip(before, before[1 : position + 1], strict=False)]
    per_day = ghosts / max(1, sum(spans))
    gaps, carry = [], 0.0
    for span in spans:
        exact = span * per_day + carry
        gaps.append(int(exact))
        carry = exact - int(exact)
    gaps[-1] += ghosts - sum(gaps)
    number = FIRST_ID
    before[0].employee_id = number
    for person, gap in zip(before[1 : position + 1], gaps, strict=True):
        number += 1 + gap
        person.employee_id = number
    assert key.employee_id == key_id
    for previous, person in zip(before[position:], before[position + 1 :], strict=False):
        expected = (person.hire - previous.hire).days * per_day * rng.uniform(0.6, 1.4)
        number += 1 + int(expected)
        person.employee_id = number
    for person in after:
        number += 1
        person.employee_id = number
    assign_emails(careers)


def _ascii(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", plain.lower())


def assign_emails(careers: Careers) -> None:
    """first.last@parcelo.example, with a number from 2 when the name is taken."""
    taken: set[str] = set()
    for person in sorted(careers.persons, key=lambda p: p.employee_id):
        stem = f"{_ascii(person.first_name)}.{_ascii(person.last_name)}"
        email, n = f"{stem}@parcelo.example", 1
        while email in taken:
            n += 1
            email = f"{stem}{n}@parcelo.example"
        taken.add(email)
        person.email = email
