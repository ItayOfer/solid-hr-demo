"""`make sf-probe-tableau ACTION=create|drop`: the table Tableau Cloud opens in P0-T6.

`create` makes TEST_SANDBOX.ASSIGNMENT_ITAY.ZZ_PROBE_TABLEAU with 3 rows and a comment on the table
and each column; `drop` removes it. The same code creates and drops it (ADR-007): it is a
`zz_probe_` object, the one exception to "spec first" (AGENTS.md). It lives only while Itay checks
that Tableau Cloud shows the 3 rows (G0 hand check 1), and must be gone before `make gate-p0` runs.

Run it with input closed (`… < /dev/null`): a sign-in prompt then fails, never waits.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gates"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ping import masked  # noqa: E402  (masks host, URL query strings and quoted names)
from sfconn import connect  # noqa: E402

TABLE = "TEST_SANDBOX.ASSIGNMENT_ITAY.ZZ_PROBE_TABLEAU"
CREATE = [
    f"CREATE TABLE {TABLE} (id INTEGER COMMENT 'Row number', "
    "label STRING COMMENT 'A probe value Tableau should show') "
    "COMMENT = 'P0-T6 Tableau connection probe: three rows; dropped after the check'",
    f"INSERT INTO {TABLE} (id, label) VALUES (1, 'alpha'), (2, 'beta'), (3, 'gamma')",
]
DROP = [f"DROP TABLE IF EXISTS {TABLE}"]


def main(argv: list[str]) -> int:
    action = argv[1] if len(argv) > 1 else ""
    if action not in {"create", "drop"}:
        print("usage: make sf-probe-tableau ACTION=create|drop")
        return 2
    try:
        with connect() as conn:
            cur = conn.cursor()
            try:
                for sql in CREATE if action == "create" else DROP:
                    cur.execute(sql)
            except Exception:
                if action == "create":  # never leave a half-made table for the gate to trip on
                    cur.execute(DROP[0])
                raise
            rows = cur.execute(
                "SHOW TABLES LIKE 'ZZ_PROBE_TABLEAU' IN SCHEMA TEST_SANDBOX.ASSIGNMENT_ITAY"
            ).fetchall()
    except Exception as exc:
        print(f"{action} failed: {masked(exc)}")
        return 1
    exists = len(rows) == 1
    if action == "create":
        print(f"created {TABLE} with 3 rows" if exists else "create ran, but the table is missing")
        return 0 if exists else 1
    print(f"dropped {TABLE}" if not exists else "drop ran, but the table still exists")
    return 0 if not exists else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
