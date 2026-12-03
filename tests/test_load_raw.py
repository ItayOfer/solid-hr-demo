"""Unit tests for scripts/sf/load_raw.py (P2-T3). No Snowflake: the connection is a fake."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

import pytest
from hr_datagen.spec import RAW_LOAD_COLUMNS, load
from sf import load_raw

SPEC = load(load_raw.SPEC)
SOURCES = SPEC["sources"]
STARTED = dt.datetime(2026, 12, 3, 9, 30, 15, 123456)
LINE = re.compile(r"^raw_[a-z_]+: ([0-9]+) rows loaded, \1 in file$")


def write_files(folder: Path, rows: int = 2) -> dict[str, int]:
    """One file per source: the declared header, then `rows` data rows; the first source's last
    row holds a quoted comma, a doubled quote and a line break. Returns rows per raw_ table."""
    counts = {}
    for i, source in enumerate(SOURCES):
        names = [c["name"] for c in source["columns"]]
        lines = [",".join(names)]
        for r in range(rows):
            values = [f"v{r}"] * len(names)
            if i == 0 and r == rows - 1:
                values[-1] = '"a, ""b""\nc"'
            lines.append(",".join(values))
        (folder / source["file"]).write_text("\n".join(lines) + "\n", encoding="utf-8")
        counts[f"raw_{source['name']}"] = rows
    return counts


class FakeCursor:
    def __init__(self, loaded: dict[str, int], fail_on: str | None = None) -> None:
        self.loaded = loaded
        self.fail_on = fail_on
        self.executed: list[str] = []
        self.description: list[tuple[str, ...]] | None = None
        self.rows: list[tuple[Any, ...]] = []

    def execute(self, statement: str) -> FakeCursor:
        self.executed.append(statement)
        self.description, self.rows = None, []
        if self.fail_on and statement.startswith(self.fail_on):
            error = RuntimeError("SQL compilation error at /secret/folder/hr_sites.csv")
            error.errno, error.sqlstate = 2003, "42S02"
            raise error
        match = re.match(r"copy into (raw_\w+)", statement)
        if match:
            self.description = [("file",), ("status",), ("rows_parsed",), ("ROWS_LOADED",)]
            self.rows = [("f.csv", "LOADED", 0, self.loaded[match[1]])]
        return self

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self.rows


class FakeConnection:
    def __init__(self, cursor: FakeCursor) -> None:
        self._cursor = cursor

    def cursor(self) -> FakeCursor:
        return self._cursor

    def __enter__(self) -> FakeConnection:
        return self

    def __exit__(self, *_args: object) -> None:
        return None


@pytest.fixture
def sandbox(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(load_raw, "target", lambda: ("TEST_SANDBOX", "ASSIGNMENT_ITAY"))
    monkeypatch.setattr(load_raw, "utc_now", lambda: STARTED)


def use(monkeypatch: pytest.MonkeyPatch, cursor: FakeCursor) -> list[int]:
    calls: list[int] = []

    def fake_connect() -> FakeConnection:
        calls.append(1)
        return FakeConnection(cursor)

    monkeypatch.setattr(load_raw, "connect", fake_connect)
    return calls


# --- target ------------------------------------------------------------------------------------


def test_target_reads_env_file_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SNOWFLAKE_DATABASE", "OTHER_DB")
    monkeypatch.setenv("SNOWFLAKE_SCHEMA", "OTHER_SCHEMA")
    (tmp_path / ".env").write_text(
        '# comment\nSNOWFLAKE_DATABASE=TEST_SANDBOX\nSNOWFLAKE_SCHEMA = "ASSIGNMENT_ITAY"\n'
    )
    assert load_raw.target(tmp_path) == ("TEST_SANDBOX", "ASSIGNMENT_ITAY")


def test_target_falls_back_to_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text("SNOWFLAKE_DATABASE=\n")
    monkeypatch.setenv("SNOWFLAKE_DATABASE", "TEST_SANDBOX")
    monkeypatch.delenv("SNOWFLAKE_SCHEMA", raising=False)
    assert load_raw.target(tmp_path) == ("TEST_SANDBOX", "")


# --- plan --------------------------------------------------------------------------------------


def test_quote_escapes_quotes_and_backslashes() -> None:
    assert load_raw.quote("Parcelo's \\N") == "'Parcelo''s \\\\N'"


def test_plan_order_is_spec_order(tmp_path: Path) -> None:
    statements = load_raw.plan(SPEC, tmp_path, STARTED)
    assert statements[0] == "use schema TEST_SANDBOX.ASSIGNMENT_ITAY"
    assert statements[1].startswith("create or replace temporary stage zz_")
    assert statements[2].startswith("create or replace temporary file format zz_")
    body = statements[3:-2]
    assert len(body) == 3 * len(SOURCES)
    for i, source in enumerate(SOURCES):
        create, put, copy = body[3 * i : 3 * i + 3]
        assert create.startswith(f"create or replace table raw_{source['name']} (")
        assert put.startswith(f"put 'file://{tmp_path.resolve() / source['file']}' @zz_")
        assert copy.startswith(f"copy into raw_{source['name']} (")
    assert statements[-2:] == [
        f"drop stage if exists {load_raw.STAGE}",
        f"drop file format if exists {load_raw.FILE_FORMAT}",
    ]


def test_file_format_follows_the_csv_contract(tmp_path: Path) -> None:
    fmt = load_raw.plan(SPEC, tmp_path, STARTED)[2]
    for option in (
        "type = csv",
        "field_delimiter = ','",
        "skip_header = 1",
        "field_optionally_enclosed_by = '\"'",
        "empty_field_as_null = true",
        "null_if = ()",  # a literal \N stays text instead of turning into null
        "escape = none",
        "escape_unenclosed_field = none",
        "trim_space = false",
        "encoding = 'UTF8'",
    ):
        assert option in fmt, option


def test_tables_have_spec_columns_types_and_comments(tmp_path: Path) -> None:
    creates = [s for s in load_raw.plan(SPEC, tmp_path, STARTED) if " table raw_" in s]
    for source, create in zip(SOURCES, creates, strict=True):
        columns = re.findall(r"^  (\w+) (\w+) comment '((?:[^']|'')*)',?$", create, re.MULTILINE)
        expected = [(c["name"], "VARCHAR", c["comment"]) for c in source["columns"]]
        expected += [(c["name"], c["type"], c["comment"]) for c in RAW_LOAD_COLUMNS]
        assert [(n, t, c.replace("''", "'")) for n, t, c in columns] == expected
        assert create.endswith(f" comment = '{source['comment'].replace("'", "''")}'")


def test_copy_load_columns(tmp_path: Path) -> None:
    copies = [s for s in load_raw.plan(SPEC, tmp_path, STARTED) if s.startswith("copy into")]
    for source, copy in zip(SOURCES, copies, strict=True):
        names = [c["name"] for c in source["columns"]] + [c["name"] for c in RAW_LOAD_COLUMNS]
        assert f"raw_{source['name']} ({', '.join(names)})" in copy
        selected = ", ".join(f"${i}" for i in range(1, len(source["columns"]) + 1))
        # The row number is taken as it is, with no offset: the first real load (#55) showed it
        # is 1 on the first data row.
        loaded_at = "'2026-12-03 09:30:15.123456'::timestamp_ntz"
        load_columns = f"'{source['file']}', metadata$file_row_number, {loaded_at}"
        assert f"select {selected}, {load_columns} from" in copy
        assert f"files = ('{source['file']}')" in copy
        assert "on_error = abort_statement" in copy


def test_plan_defaults_to_one_start_time(tmp_path: Path) -> None:
    copies = [s for s in load_raw.plan(SPEC, tmp_path) if s.startswith("copy into")]
    stamps = {re.search(r"'([0-9: .-]+)'::timestamp_ntz", c)[1] for c in copies}
    assert len(stamps) == 1


# --- files -------------------------------------------------------------------------------------


def test_rows_are_counted_as_csv_not_lines(tmp_path: Path) -> None:
    counts = write_files(tmp_path, rows=3)
    first = tmp_path / SOURCES[0]["file"]
    assert first.read_text().count("\n") == 5  # header, 3 rows, one of them on two lines
    assert load_raw.read_file(first)[1] == 3
    assert load_raw.check_files(SPEC, tmp_path) == (counts, [])


def test_check_files_reports_missing_and_wrong_header(tmp_path: Path) -> None:
    write_files(tmp_path)
    (tmp_path / SOURCES[0]["file"]).unlink()
    (tmp_path / SOURCES[1]["file"]).write_text("wrong,header\n")
    _, problems = load_raw.check_files(SPEC, tmp_path)
    assert problems == [
        f"raw_{SOURCES[0]['name']}: no source file",
        f"raw_{SOURCES[1]['name']}: the file's header is not the spec's columns",
    ]


def test_check_files_refuses_a_row_with_the_wrong_number_of_fields(tmp_path: Path) -> None:
    counts = write_files(tmp_path, rows=3)
    short, long = SOURCES[2], SOURCES[3]
    for source, change in ((short, lambda r: r[:-1]), (long, lambda r: [*r, "extra"])):
        path = tmp_path / source["file"]
        lines = path.read_text().splitlines()
        lines[2] = ",".join(change(lines[2].split(",")))
        path.write_text("\n".join(lines) + "\n")
    found, problems = load_raw.check_files(SPEC, tmp_path)
    assert problems == [
        f"raw_{short['name']}: a row has the wrong number of fields",
        f"raw_{long['name']}: a row has the wrong number of fields",
    ]
    assert set(found) == set(counts) - {f"raw_{short['name']}", f"raw_{long['name']}"}


@pytest.mark.usefixtures("sandbox")
def test_main_refuses_a_row_with_the_wrong_number_of_fields_before_connecting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_files(tmp_path)
    path = tmp_path / SOURCES[4]["file"]
    path.write_text(path.read_text() + "only,two\n")
    calls = use(monkeypatch, FakeCursor({}))
    assert load_raw.main(["--from", str(tmp_path)]) == 1
    assert not calls
    assert capsys.readouterr().out == (
        f"raw_{SOURCES[4]['name']}: a row has the wrong number of fields\n"
    )


# --- main --------------------------------------------------------------------------------------


@pytest.mark.usefixtures("sandbox")
def test_main_runs_the_plan_and_reports_each_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    counts = write_files(tmp_path)
    cursor = FakeCursor(counts)
    use(monkeypatch, cursor)
    assert load_raw.main(["--from", str(tmp_path)]) == 0
    assert cursor.executed == load_raw.plan(SPEC, tmp_path, STARTED)
    lines = capsys.readouterr().out.splitlines()
    assert lines == [f"{name}: {n} rows loaded, {n} in file" for name, n in counts.items()]
    assert all(LINE.match(line) for line in lines)


@pytest.mark.usefixtures("sandbox")
def test_main_fails_when_a_count_differs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    counts = write_files(tmp_path)
    short = {**counts, f"raw_{SOURCES[3]['name']}": 1}
    use(monkeypatch, FakeCursor(short))
    assert load_raw.main(["--from", str(tmp_path)]) == 1
    assert f"raw_{SOURCES[3]['name']}: 1 rows loaded, 2 in file" in capsys.readouterr().out


@pytest.mark.usefixtures("sandbox")
def test_main_fails_on_a_statement_and_still_drops(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    counts = write_files(tmp_path)
    cursor = FakeCursor(counts, fail_on=f"copy into raw_{SOURCES[1]['name']}")
    use(monkeypatch, cursor)
    assert load_raw.main(["--from", str(tmp_path)]) == 1
    assert cursor.executed[-2:] == load_raw.plan(SPEC, tmp_path, STARTED)[-2:]
    assert not any(s.startswith(f"put 'file://{tmp_path.resolve() / SOURCES[2]['file']}'")
                   for s in cursor.executed)  # fmt: skip
    out = capsys.readouterr().out
    assert out.splitlines() == [
        f"raw_{SOURCES[0]['name']}: 2 rows loaded, 2 in file",
        f"raw_{SOURCES[1]['name']}: copy failed (RuntimeError, error 2003, state 42S02)",
    ]


@pytest.mark.usefixtures("sandbox")
def test_main_never_prints_paths_or_statements(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    counts = write_files(tmp_path)
    use(monkeypatch, FakeCursor(counts, fail_on="put"))
    assert load_raw.main(["--from", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert out == "put failed (RuntimeError, error 2003, state 42S02)\n"
    for secret in (str(tmp_path), "/secret/", "file://", "zz_", "select", "TEST_SANDBOX."):
        assert secret not in out


@pytest.mark.usefixtures("sandbox")
def test_main_checks_files_before_connecting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_files(tmp_path)
    (tmp_path / SOURCES[5]["file"]).unlink()
    calls = use(monkeypatch, FakeCursor({}))
    assert load_raw.main(["--from", str(tmp_path)]) == 1
    assert not calls
    assert capsys.readouterr().out == f"raw_{SOURCES[5]['name']}: no source file\n"


def test_main_refuses_another_target_before_connecting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_files(tmp_path)
    calls = use(monkeypatch, FakeCursor({}))
    monkeypatch.setattr(load_raw, "target", lambda: ("TEST_SANDBOX", "PUBLIC"))
    assert load_raw.main(["--from", str(tmp_path)]) == 1
    assert not calls
    assert "PUBLIC" not in capsys.readouterr().out


@pytest.mark.usefixtures("sandbox")
def test_main_reports_a_failed_sign_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_files(tmp_path)

    def refuse() -> None:
        raise ConnectionError("account xy12345 user someone")

    monkeypatch.setattr(load_raw, "connect", refuse)
    assert load_raw.main(["--from", str(tmp_path)]) == 1
    assert capsys.readouterr().out == "sign-in failed (ConnectionError)\n"
