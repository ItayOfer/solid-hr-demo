"""Gate G5's warehouse checks (scripts/gates/warehouse.py; docs/phases/P2.md, T1), on fake
information-schema rows and fake row counts. These tests need no Snowflake."""

import copy

from gates import warehouse
from hr_datagen.spec import tables
from p2_helpers import SCHEMA, load

# How Snowflake reports each spec type, for building a warehouse that matches.
REPORTED = {
    "INTEGER": ("NUMBER", 38, 0, None),
    "NUMBER": ("NUMBER", 38, 0, None),
    "VARCHAR": ("TEXT", None, None, 16777216),
    "FLOAT": ("FLOAT", None, None, None),
    "BOOLEAN": ("BOOLEAN", None, None, None),
    "DATE": ("DATE", None, None, None),
    "TIME": ("TIME", None, None, None),
    "TIMESTAMP_NTZ": ("TIMESTAMP_NTZ", None, None, None),
}


def reported(spec_type: str) -> tuple:
    if spec_type.startswith("NUMBER("):
        precision, scale = spec_type[7:-1].split(",")
        return ("NUMBER", int(precision), int(scale), None)
    if spec_type.startswith("VARCHAR("):
        return ("TEXT", None, None, int(spec_type[8:-1]))
    return REPORTED[spec_type]


def expected() -> dict:
    return tables(load(SCHEMA))


def fake_warehouse(spec: dict) -> tuple[list[dict], list[dict]]:
    """Information-schema rows for a warehouse that matches the spec exactly (upper-case names,
    as Snowflake reports unquoted identifiers)."""
    objects, columns = [], []
    for name, table in spec.items():
        objects.append(
            {
                "table_name": name.upper(),
                "table_type": warehouse.KIND[table["layer"]],
                "comment": table["comment"],
            }
        )
        for position, column in enumerate(table["columns"], start=1):
            data_type, precision, scale, length = reported(column["type"])
            columns.append(
                {
                    "table_name": name.upper(),
                    "column_name": column["name"].upper(),
                    "ordinal_position": position,
                    "data_type": data_type,
                    "numeric_precision": precision,
                    "numeric_scale": scale,
                    "character_maximum_length": length,
                    "comment": column["comment"],
                }
            )
    return objects, columns


def at(row: dict, table: str, column: str) -> bool:
    return (row["table_name"], row["column_name"]) == (table, column)


def line_for(lines: list[str], name: str) -> str:
    return next(line for line in lines if line.split()[1].rstrip(":") == name)


def test_matching_warehouse_passes() -> None:
    spec = expected()
    assert len(spec) == 55, "14 raw_, 14 stg_, 14 core_ and 13 mart_ objects"
    lines = warehouse.compare(spec, *fake_warehouse(spec))
    assert lines == [f"ok {name}" for name in spec]


def test_missing_or_extra_object_fails() -> None:
    spec = expected()
    objects, columns = fake_warehouse(spec)
    objects = [o for o in objects if o["table_name"] != "CORE_JOBS"]
    objects.append({"table_name": "ZZ_PROBE_LEFTOVER", "table_type": "BASE TABLE", "comment": None})
    others = [("stage", "ZZ_LOAD_STAGE")]
    lines = warehouse.compare(spec, objects, columns, others)
    assert "missing core_jobs" in lines
    assert lines[-2:] == ["unexpected zz_probe_leftover", "unexpected stage zz_load_stage"]
    assert sum(line.startswith("ok ") for line in lines) == 54


def test_wrong_kind_type_or_order_fails() -> None:
    spec = expected()
    objects, columns = fake_warehouse(spec)
    for obj in objects:
        if obj["table_name"] == "CORE_SITES":
            obj["table_type"] = "VIEW"
    for column in columns:
        if at(column, "CORE_EMPLOYEES", "EMPLOYEE_ID"):
            column.update(data_type="TEXT", numeric_precision=None, numeric_scale=None)
        if at(column, "MART_FCT_EMPLOYEE_MONTH", "PAY_COST_USD"):
            column.update(numeric_scale=3)
    order = [c for c in columns if c["table_name"] == "STG_HR_SITES"]
    order[0]["ordinal_position"], order[1]["ordinal_position"] = 2, 1
    columns = [c for c in columns if not at(c, "RAW_HR_JOBS", "LOADED_AT")]
    lines = warehouse.compare(spec, objects, columns)
    assert "is a VIEW, expected a BASE TABLE" in line_for(lines, "core_sites")
    assert "employee_id is TEXT, expected NUMBER(38,0)" in line_for(lines, "core_employees")
    assert "pay_cost_usd is NUMBER(12,3), expected NUMBER(12,2)" in line_for(
        lines, "mart_fct_employee_month"
    )
    assert "in another order" in line_for(lines, "stg_hr_sites")
    assert "missing loaded_at" in line_for(lines, "raw_hr_jobs")
    assert sum(line.startswith("ok ") for line in lines) == 50


def test_wrong_comment_fails() -> None:
    spec = expected()
    objects, columns = fake_warehouse(spec)
    for obj in objects:
        if obj["table_name"] == "MART_DIM_SITE":
            obj["comment"] = None
    for column in columns:
        if at(column, "STG_TIME_CLOCK_PUNCHES", "IS_DOUBLE_PUNCH"):
            column["comment"] = "A double punch."
    lines = warehouse.compare(spec, objects, columns)
    assert "table comment differs" in line_for(lines, "mart_dim_site")
    assert "is_double_punch's comment differs" in line_for(lines, "stg_time_clock_punches")
    assert sum(line.startswith("ok ") for line in lines) == 53


def test_type_mapping() -> None:
    cases = {
        "INTEGER": "NUMBER(38,0)",
        "NUMBER": "NUMBER(38,0)",
        "NUMBER(12,2)": "NUMBER(12,2)",
        "VARCHAR": "TEXT",
        "VARCHAR(10)": "TEXT(10)",
        "FLOAT": "FLOAT",
        "BOOLEAN": "BOOLEAN",
        "DATE": "DATE",
        "TIME": "TIME",
        "TIMESTAMP_NTZ": "TIMESTAMP_NTZ",
    }
    for spec_type, shown in cases.items():
        assert str(warehouse.expected_type(spec_type)) == shown, spec_type
    text = {"data_type": "TEXT", "character_maximum_length": 16777216}
    assert warehouse.type_matches("VARCHAR", text)
    assert not warehouse.type_matches("VARCHAR(10)", text)
    assert warehouse.type_matches("VARCHAR(10)", {**text, "character_maximum_length": 10})
    number = {"data_type": "NUMBER", "numeric_precision": 12, "numeric_scale": 2}
    assert warehouse.type_matches("NUMBER(12,2)", number)
    assert not warehouse.type_matches("NUMBER(12,3)", number)
    assert not warehouse.type_matches("INTEGER", number)
    assert not warehouse.type_matches("DATE", {"data_type": "TIMESTAMP_NTZ"})
    every_type = {c["type"] for t in expected().values() for c in t["columns"]}
    for spec_type in every_type:
        warehouse.expected_type(spec_type)  # every type the spec uses has a mapping


def passing_counts(spec: dict) -> tuple[dict, dict]:
    """Row counts that satisfy every rule, and the matching file rows."""
    counts: dict[str, int] = {}
    files: dict[str, int] = {}
    for name in spec:
        low_high = warehouse.RANGES.get(name)
        counts[name] = warehouse.FIXED.get(name, low_high[0] if low_high else 100)
    for name, table in spec.items():
        if table["layer"] == "raw":
            files[table["source"]] = counts[name]
            counts[f"stg_{table['source']}"] = counts[name]
    for core, stg in warehouse.CORE_FROM.items():
        counts[core] = counts[stg]
    for mart, core in warehouse.SAME_AS.items():
        counts[mart] = counts[core]
    return counts, files


def test_row_count_rules() -> None:
    spec = expected()
    for name, table in spec.items():
        assert warehouse.rules(name, table), f"{name} has no row-count rule"
    assert set(warehouse.CORE_FROM) == {n for n, t in spec.items() if t["layer"] == "core"}
    counts, files = passing_counts(spec)
    lines = warehouse.check_counts(spec, counts, files)
    assert all(line.startswith("ok ") for line in lines) and len(lines) == 55, lines

    broken = copy.deepcopy(counts)
    broken_files = dict(files)
    broken_files["hr_jobs"] += 1  # raw_ differs from its file
    broken["stg_hr_sites"] = 5  # staging differs from raw (and from its fixed count's source)
    broken["core_employees"] += 1  # core differs from staging, and the dimension from core
    broken["mart_dim_date"] = 6177  # a fixed count
    broken["mart_fct_employee_month"] = 37_999  # below its range
    broken["mart_fct_leave_day"] = None  # not counted
    lines = warehouse.check_counts(spec, broken, broken_files)
    failed = {line.split()[1].rstrip(":") for line in lines if line.startswith("fail ")}
    assert failed == {
        "raw_hr_jobs",
        "stg_hr_sites",
        "core_sites",
        "core_employees",
        "mart_dim_employee",
        "mart_dim_date",
        "mart_fct_employee_month",
        "mart_fct_leave_day",
    }
