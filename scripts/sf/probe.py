"""`make sf-probe`: what may we do inside TEST_SANDBOX.ASSIGNMENT_ITAY? Try it, then clean up.

Every object is created inside TEST_SANDBOX.ASSIGNMENT_ITAY with a name starting `zz_probe_`
(the one exception to "spec first", AGENTS.md and ADR-007), and this script drops all of them.
It tries nine steps, prints one line per step (`allowed`, `refused`, or `skipped` when a step it
needs was refused) and exits 1 unless all nine are allowed. It also records the role's grants and
the warehouse's size and auto-suspend in .private/snowflake-access.md, which git never tracks.

Run it with input closed (`make sf-probe < /dev/null`): a sign-in prompt then fails, never waits.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gates"))
from sfconn import ROOT, connect  # noqa: E402

SCHEMA = "TEST_SANDBOX.ASSIGNMENT_ITAY"
STAGE = f"{SCHEMA}.ZZ_PROBE_STAGE"
FORMAT = f"{SCHEMA}.ZZ_PROBE_CSV"
TABLE = f"{SCHEMA}.ZZ_PROBE_TABLE"
VIEW = f"{SCHEMA}.ZZ_PROBE_VIEW"
ACCESS = ROOT / ".private" / "snowflake-access.md"
HOST = re.compile(r"[A-Za-z0-9_.-]+\.snowflakecomputing\.(com|cn)", re.IGNORECASE)
CSV = "id,name\n1,alpha\n2,beta\n3,gamma\n"


MASK: list[str] = []  # the live user, role and warehouse, once signed in


def short_error(exc: Exception) -> str:
    """The error, with the account host, URL query strings, quoted names and the live user, role
    and warehouse masked, so a failing run can't put them into a committed gate report."""
    text = HOST.sub("<account>", str(exc).replace("\n", " "))
    text = re.sub(r"\?\S*", "?<masked>", text)
    text = re.sub(r"'[^']*'", "'<masked>'", text)
    for value in MASK:
        text = re.sub(re.escape(value), "<set>", text, flags=re.IGNORECASE)
    return text[:160]


class Probe:
    def __init__(self, cur: Any) -> None:
        self.cur = cur
        self.results: dict[str, str] = {}

    def step(self, name: str, sql: str, needs: tuple[str, ...] = ()) -> bool:
        if any(self.results.get(n) != "allowed" for n in needs):
            self.results[name] = "skipped"
            print(f"{name}: skipped (needs {', '.join(needs)})")
            return False
        try:
            self.cur.execute(sql)
        except Exception as exc:
            self.results[name] = "refused"
            print(f"{name}: refused ({short_error(exc)})")
            return False
        self.results[name] = "allowed"
        print(f"{name}: allowed")
        return True

    def run(self, csv_path: Path) -> None:
        self.step("create stage", f"CREATE STAGE {STAGE} COMMENT = 'P0 privilege probe; dropped'")
        self.step(
            "create file format",
            f"CREATE FILE FORMAT {FORMAT} TYPE = CSV SKIP_HEADER = 1 "
            "COMMENT = 'P0 privilege probe; dropped'",
        )
        self.step(
            "put",
            f"PUT 'file://{csv_path}' @{STAGE} AUTO_COMPRESS = TRUE OVERWRITE = TRUE",
            needs=("create stage",),
        )
        self.step("create table", f"CREATE TABLE {TABLE} (id INTEGER, name STRING)")
        self.step(
            "copy into",
            f"COPY INTO {TABLE} FROM @{STAGE} FILE_FORMAT = (FORMAT_NAME = '{FORMAT}')",
            needs=("create file format", "put", "create table"),
        )
        self.step(
            "create view",
            f"CREATE VIEW {VIEW} (id COMMENT 'Row number', name COMMENT 'A probe value') "
            f"AS SELECT id, name FROM {TABLE}",
            needs=("create table",),
        )
        self.comment()
        self.select()

    def comment(self) -> None:
        name, needs = "comment", ("create table", "create view")
        statements = [
            f"COMMENT ON TABLE {TABLE} IS 'P0 privilege probe: three rows; dropped by the probe'",
            f"COMMENT ON COLUMN {TABLE}.id IS 'Row number'",
            f"COMMENT ON COLUMN {TABLE}.name IS 'A probe value'",
            f"COMMENT ON VIEW {VIEW} IS 'P0 privilege probe view; dropped by the probe'",
        ]
        if any(self.results.get(n) != "allowed" for n in needs):
            self.results[name] = "skipped"
            print(f"{name}: skipped (needs {', '.join(needs)})")
            return
        for sql in statements:  # all four must work; the step prints exactly one line
            try:
                self.cur.execute(sql)
            except Exception as exc:
                self.results[name] = "refused"
                print(f"{name}: refused ({short_error(exc)})")
                return
        self.results[name] = "allowed"
        print(f"{name}: allowed")

    def select(self) -> None:
        name = "select"
        if (
            self.results.get("copy into") != "allowed"
            or self.results.get("create view") != "allowed"
        ):
            self.results[name] = "skipped"
            print(f"{name}: skipped (needs copy into, create view)")
            return
        try:
            (count,) = self.cur.execute(f"SELECT COUNT(*) FROM {VIEW}").fetchone()
        except Exception as exc:
            self.results[name] = "refused"
            print(f"{name}: refused ({short_error(exc)})")
            return
        self.results[name] = "allowed" if count == 3 else "refused"
        print(f"{name}: {self.results[name]} ({count} rows through the view)")

    def clear_leftovers(self) -> None:
        """Before step 1, quietly drop anything an interrupted earlier run left behind."""
        for kind, name in (
            ("VIEW", VIEW),
            ("TABLE", TABLE),
            ("FILE FORMAT", FORMAT),
            ("STAGE", STAGE),
        ):
            try:
                self.cur.execute(f"DROP {kind} IF EXISTS {name}")
            except Exception:
                pass  # if dropping is refused, the probe's own drop step reports it

    def drop_all(self) -> None:
        """Always runs. Drops in dependency order; every drop must succeed for `drop` to pass."""
        failures = []
        for kind, name in (
            ("VIEW", VIEW),
            ("TABLE", TABLE),
            ("FILE FORMAT", FORMAT),
            ("STAGE", STAGE),
        ):
            try:
                self.cur.execute(f"DROP {kind} IF EXISTS {name}")
            except Exception as exc:
                failures.append(f"{kind.lower()}: {short_error(exc)}")
        self.results["drop"] = "refused" if failures else "allowed"
        detail = f" ({'; '.join(failures)})" if failures else ""
        print(f"drop: {self.results['drop']}{detail}")


def record_access(cur: Any) -> None:
    """Grants and warehouse facts, written only to .private/ (never printed, never tracked)."""
    role, warehouse = cur.execute("select current_role(), current_warehouse()").fetchone()
    lines = [
        "# Snowflake access (written by make sf-probe; private, never committed)",
        "",
        f"- Recorded: {dt.datetime.now().astimezone():%Y-%m-%d %H:%M %Z}",
        f"- Role: {role}",
        f"- Warehouse: {warehouse}",
        "",
        "## Warehouse",
        "",
    ]
    try:
        rows = cur.execute(f"SHOW WAREHOUSES LIKE '{warehouse}'").fetchall()
        cols = [c[0] for c in cur.description]
        for row in rows:
            facts = dict(zip(cols, row, strict=False))
            for key in ("size", "auto_suspend", "auto_resume", "state", "type"):
                lines.append(f"- {key}: {facts.get(key)}")
    except Exception as exc:
        lines.append(f"- not visible: {type(exc).__name__}")
    lines += ["", "## Grants to the role", "", "| privilege | on | name |", "| --- | --- | --- |"]
    try:
        cur.execute(f'SHOW GRANTS TO ROLE "{role}"')
        cols = [c[0] for c in cur.description]
        for row in cur.fetchall():
            g = dict(zip(cols, row, strict=False))
            lines.append(f"| {g.get('privilege')} | {g.get('granted_on')} | {g.get('name')} |")
    except Exception as exc:
        lines.append(f"| not visible | {type(exc).__name__} | |")
    ACCESS.parent.mkdir(exist_ok=True)
    ACCESS.write_text("\n".join(lines) + "\n")
    ACCESS.chmod(0o600)


def main() -> int:
    try:
        conn = connect()
    except Exception as exc:
        print(f"sign-in failed: {type(exc).__name__}: {short_error(exc)}")
        return 1
    with conn, tempfile.TemporaryDirectory() as tmp:
        cur = conn.cursor()
        csv_path = Path(tmp) / "zz_probe.csv"
        csv_path.write_text(CSV)
        probe = Probe(cur)
        try:
            live = cur.execute("select current_user(), current_role(), current_warehouse()")
            MASK.extend(str(v) for v in live.fetchone() if v)
        except Exception:
            pass  # masking then falls back to hosts, query strings and quoted names
        probe.clear_leftovers()
        try:
            probe.run(csv_path)
        finally:
            probe.drop_all()
        try:
            record_access(cur)
            print("grants and warehouse recorded in .private/snowflake-access.md")
        except Exception as exc:
            print(f"could not record grants: {type(exc).__name__}")
            return 1
    expected = [
        "create stage", "create file format", "put", "create table", "copy into",
        "create view", "comment", "select", "drop",
    ]  # fmt: skip
    missing = [s for s in expected if probe.results.get(s) != "allowed"]
    if missing:
        print(f"not allowed: {', '.join(missing)}")
        return 1
    print("all nine steps allowed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
