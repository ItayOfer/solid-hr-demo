"""The gate's own checks for P3 (scripts/gates/; docs/phases/P3.md, T1). These pass in T1: they
test the gate tools, not the package. No Snowflake, Tableau or LLM."""

from __future__ import annotations

import pytest

README_OK = (
    """# Title

<!-- quickstart:start -->
Add a connection to `~/.snowflake/connections.toml`:

```toml
[<connection>]
account = "<your account>"
```

```bash
git clone https://github.com/example/solid-hr-demo.git
cd solid-hr-demo
uv sync --frozen
# from a folder outside the clone:
claude mcp add parcelo-hr -- uv run --frozen --directory <clone> SERVE
```
<!-- quickstart:end -->

```bash
make help
```
"""
).replace("SERVE", "semantic-mcp serve --connection <connection>")


def test_extracts_quickstart_commands():
    from gates.fresh_clone import extract_quickstart, fill

    commands, server = extract_quickstart(README_OK)
    assert commands == ["uv sync --frozen"]
    assert server == [
        "uv",
        "run",
        "--frozen",
        "--directory",
        "<clone>",
        "semantic-mcp",
        "serve",
        "--connection",
        "<connection>",
    ]
    from pathlib import Path

    assert fill(" ".join(server), Path("/tmp/c"), "solid_hr").endswith("--connection solid_hr")


def test_refuses_readme_without_quickstart():
    from gates.fresh_clone import QuickstartError, extract_quickstart

    with pytest.raises(QuickstartError):
        extract_quickstart("# Title\n\n```bash\nuv sync\n```\n")
    no_server = README_OK.replace("claude mcp add parcelo-hr -- uv run", "uv run")
    with pytest.raises(QuickstartError):
        extract_quickstart(no_server)


def test_translates_fact_filters_into_a_request():
    from gates.layer_facts import TranslationError, to_request
    from oracle import MINI_LAYER, load_yaml

    layer = load_yaml(MINI_LAYER)
    # pay_basis = 'hourly' is built into avg_weekly_overtime_hours, so it is dropped.
    request = to_request(
        layer,
        "avg_weekly_overtime_hours",
        {
            "site_id": "south",
            "pay_basis": "hourly",
            "month_start_date": {"from": "2023-11-01", "to": "2023-12-01"},
        },
    )
    assert request == {
        "metric": "avg_weekly_overtime_hours",
        "filters": [{"dimension": "site", "op": "eq", "values": ["south"]}],
        "time_from": "2023-11-01",
        "time_to": "2023-12-01",
    }
    # event_type = 'transfer' is built into transfers; to_department_id becomes a dimension.
    request = to_request(
        layer,
        "transfers",
        {
            "event_type": "transfer",
            "to_department_id": "ai_automation",
            "event_date": {"from": "2024-05-01", "to": "2025-12-31"},
        },
    )
    assert request["filters"] == [
        {"dimension": "to_department", "op": "eq", "values": ["ai_automation"]}
    ]
    # On avg_pay_change_pct, event_type is not built in, so it stays as a filter; a range on a
    # number column is `between`.
    request = to_request(layer, "avg_pay_change_pct", {"event_type": "transfer"})
    assert request["filters"] == [{"dimension": "event_type", "op": "eq", "values": ["transfer"]}]
    request = to_request(
        layer, "voluntary_turnover_rate", {"tenure_months": {"from": 24, "to": 600}}
    )
    assert request["filters"] == [
        {"dimension": "tenure_months", "op": "between", "values": [24, 600]}
    ]
    with pytest.raises(TranslationError):
        to_request(layer, "headcount", {"is_hired_this_month": True})


def test_compares_answers_within_tolerance():
    import datetime as dt
    import decimal

    from gates.eval_questions import compare_answer

    assert compare_answer([(decimal.Decimal("0.05834"),)], {"value": 0.0583, "tolerance": 0.0001})[
        0
    ]
    assert not compare_answer([(0.0590,)], {"value": 0.0583, "tolerance": 0.0001})[0]
    assert compare_answer([(830,)], {"value": 830, "tolerance": 0})[0]
    assert not compare_answer([], {"value": 830, "tolerance": 0})[0]
    rows = [("south", dt.date(2025, 1, 1), 0.0841), ("north", dt.date(2025, 1, 1), 0.021)]
    answer = {
        "rows": [["south", "2025-01-01", 0.0841], ["north", "2025-01-01", 0.0210]],
        "tolerance": 0.0001,
    }
    assert compare_answer(rows, answer)[0]
    assert not compare_answer(rows[:1], answer)[0]
    assert not compare_answer(list(reversed(rows)), answer)[0]
