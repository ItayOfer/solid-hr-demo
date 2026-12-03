"""Gate G5: every planted fact and every rate, recomputed from the marts in Snowflake.

Usage: make truth

Facts come from spec/scenario.yml and are computed by their glossary metric, table and filters;
rates by the rate table in docs/phases/P2.md. Both use the SQL in hr_datagen.truth. One line per
fact and per rate, `pass fact <id>: …` or `fail rate <id>: …`, then a summary; exit 1 if any
misses. Nothing here names the account, user, role or warehouse.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hr_datagen import truth  # noqa: E402
from hr_datagen.spec import load  # noqa: E402
from sfconn import ROOT, connect  # noqa: E402

SETUP = ("alter session set WEEK_START = 1", "use schema TEST_SANDBOX.ASSIGNMENT_ITAY")


def shown(value: float | None) -> str:
    return "no value" if value is None else f"{value:.4f}"


def problem(exc: Exception) -> str:
    """The error's type, its first line and the first sentence of its second: Snowflake puts the
    useful part (which object, which column) there, and names the role in the next sentence, which
    is never printed."""
    lines = [line.strip() for line in str(exc).strip().splitlines()[:2]] or [""]
    detail = lines[0]
    if len(lines) > 1:
        detail += " " + lines[1].split(". ")[0].rstrip(".") + "."
    return f"error {type(exc).__name__}: {detail[:200]}"


def tolerance(fact: dict[str, Any]) -> str:
    tol = fact["tolerance"]
    return f"± {tol['abs']}" if "abs" in tol else f"± {tol['rel']:.0%}"


def check_facts(conn: Any, facts: list[dict[str, Any]]) -> int:
    passed = 0
    for fact in facts:
        try:
            value, note = truth.fact_value(conn, fact), ""
        except Exception as exc:  # one bad fact must not hide the others
            value, note = None, f"; {problem(exc)}"
        ok = truth.fact_passes(value, fact)
        passed += ok
        print(
            f"{'pass' if ok else 'fail'} fact {fact['id']}: {shown(value)} "
            f"(target {fact['target']} {tolerance(fact)}){note}",
            flush=True,
        )
    return passed


def check_rates(conn: Any, rates: list[dict[str, Any]]) -> int:
    passed = 0
    for rate in rates:
        try:
            value, note = truth.rate_value(conn, rate["id"]), ""
        except Exception as exc:
            value, note = None, f"; {problem(exc)}"
        ok = truth.rate_passes(value, rate)
        passed += ok
        low, high = rate["benchmark"]["low"], rate["benchmark"]["high"]
        print(
            f"{'pass' if ok else 'fail'} rate {rate['id']}: {shown(value)} "
            f"(range {low} to {high}){note}",
            flush=True,
        )
    return passed


def main() -> int:
    scenario = load(ROOT / "spec" / "scenario.yml")
    facts, rates = scenario["planted_facts"], scenario["rates"]
    try:
        conn = connect()
    except Exception as exc:
        print(f"fail: could not connect to Snowflake ({type(exc).__name__})")
        return 1
    try:
        cursor = conn.cursor()
        for statement in SETUP:
            cursor.execute(statement)
        facts_ok = check_facts(conn, facts)
        rates_ok = check_rates(conn, rates)
    finally:
        conn.close()
    print(f"{facts_ok} of {len(facts)} facts pass; {rates_ok} of {len(rates)} rates pass")
    return 0 if facts_ok == len(facts) and rates_ok == len(rates) else 1


if __name__ == "__main__":
    sys.exit(main())
