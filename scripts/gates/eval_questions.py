"""The question set's reference SQL, run on Snowflake and compared with each recorded answer.

Usage:
  make eval-questions                                    check every question
  uv run python scripts/gates/eval_questions.py --print <id>   print one result, to record it

Reads evals/questions/{parity,beyond_dev,beyond_holdout,behaviour}.yml (format: evals/README.md).
Every question with `reference_sql` is run with `WEEK_START = 1`, and its result is compared with
its `answer`: `{value, tolerance}` against the first cell of the first row, or `{rows, tolerance}`
row by row in order (numbers within the tolerance, anything else exactly). One line per question,
`ok <id>` or `fail <id>: …`, then `questions: N ok of M`. Exits 1 if a file is missing, if no
question has reference SQL, or if any fails. It only reads; it never writes a file
(docs/phases/P3.md, T1). Nothing here names the account, user, role or warehouse.
"""

from __future__ import annotations

import argparse
import datetime as dt
import decimal
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "evals" / "questions"
FILES = ("parity.yml", "beyond_dev.yml", "beyond_holdout.yml", "behaviour.yml")
SETUP = ("alter session set WEEK_START = 1", "use schema TEST_SANDBOX.ASSIGNMENT_ITAY")


def plain(value: Any) -> Any:
    """A cell as a comparable value: numbers as float, dates as ISO text."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float, decimal.Decimal)):
        return float(value)
    if isinstance(value, dt.datetime):
        return value.date().isoformat() if value.time() == dt.time() else value.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    return value


def _same(a: Any, b: Any, tolerance: float) -> bool:
    a, b = plain(a), plain(b)
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= tolerance + 1e-12
    return a == b


def compare_answer(rows: list[tuple], answer: dict[str, Any]) -> tuple[bool, str]:
    """Whether a result matches a recorded answer, and why not."""
    tolerance = float(answer.get("tolerance", 0))
    if "value" in answer:
        if not rows or not rows[0]:
            return False, "no rows"
        got = rows[0][0]
        ok = _same(got, answer["value"], tolerance)
        return ok, "" if ok else f"got {plain(got)}, recorded {answer['value']}"
    if "rows" in answer:
        expected = answer["rows"]
        if len(rows) != len(expected):
            return False, f"got {len(rows)} rows, recorded {len(expected)}"
        for i, (got_row, want_row) in enumerate(zip(rows, expected, strict=True)):
            if len(got_row) != len(want_row) or not all(
                _same(g, w, tolerance) for g, w in zip(got_row, want_row, strict=True)
            ):
                return False, f"row {i + 1}: got {[plain(v) for v in got_row]}, recorded {want_row}"
        return True, ""
    return False, "the answer has neither value nor rows"


def load_questions() -> list[dict[str, Any]]:
    import yaml

    questions = []
    for name in FILES:
        path = FOLDER / name
        if not path.exists():
            raise FileNotFoundError(f"evals/questions/{name} does not exist yet (P3-T4)")
        data = yaml.safe_load(path.read_text()) or {}
        questions.extend(data.get("questions") or [])
    return questions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--print", dest="show", metavar="ID", help="print one question's result")
    args = parser.parse_args(argv)
    try:
        questions = [q for q in load_questions() if q.get("reference_sql")]
    except FileNotFoundError as exc:
        print(f"fail: {exc}")
        return 1
    if args.show:
        questions = [q for q in questions if q.get("id") == args.show]
        if not questions:
            print(f"fail: no question {args.show} with reference_sql")
            return 1
    if not questions:
        print("fail: no question has reference_sql")
        return 1

    from sfconn import connect

    conn = connect()
    ok_count = 0
    try:
        cur = conn.cursor()
        for statement in SETUP:
            cur.execute(statement)
        for q in questions:
            try:
                cur.execute(q["reference_sql"])
                columns = [c[0].lower() for c in cur.description]
                rows = cur.fetchall()
            except Exception as exc:  # noqa: BLE001 - one question's error must not stop the rest
                print(f"fail {q['id']}: error {type(exc).__name__}: {str(exc)[:160]}")
                continue
            if args.show:
                print(f"{q['id']}: {columns}")
                for row in rows:
                    print(f"  {[plain(v) for v in row]}")
                return 0
            ok, why = compare_answer(rows, q.get("answer") or {})
            ok_count += ok
            print(f"ok {q['id']}" if ok else f"fail {q['id']}: {why}")
    finally:
        conn.close()
    print(f"questions: {ok_count} ok of {len(questions)}")
    return 0 if ok_count == len(questions) else 1


if __name__ == "__main__":
    sys.exit(main())
