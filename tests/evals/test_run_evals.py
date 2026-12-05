"""The eval runner's offline parts (ADR-016): reading a `claude -p` stream, the SQL check (#111),
label matching (#88) and order rules. No Snowflake, Tableau or LLM."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "run_evals", ROOT / "scripts" / "evals" / "run_evals.py"
)
run_evals = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_evals)

SQL = "SELECT site_id AS site, COUNT(*) AS value FROM mart_fct_employee_month GROUP BY 1 ORDER BY 1"
DIMS = {"site": [("head_office", "Head office"), ("north", "North fulfilment centre")]}


def stream(reply: str) -> str:
    result = json.dumps({"sql": SQL, "rows": [["north", 1]], "row_count": 1})
    events = [
        {"type": "system", "subtype": "init", "model": "claude-test"},
        {
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": "t1",
                        "name": "mcp__parcelo-hr__query_metric",
                        "input": {"metric": "headcount"},
                    }
                ]
            },
        },
        {
            "type": "rate_limit_event",
            "rate_limit_info": {"unifiedWindows": {"seven_day": {"utilization": 0.5}}},
        },
        {
            "type": "user",
            "message": {
                "content": [{"type": "tool_result", "tool_use_id": "t1", "content": result}]
            },
        },
        {"type": "assistant", "message": {"content": [{"type": "text", "text": reply}]}},
        {"type": "result", "result": reply, "total_cost_usd": 0.1, "num_turns": 2},
    ]
    return "\n".join(json.dumps(e) for e in events)


def test_parse_stream_keeps_reply_calls_and_usage():
    out = run_evals.parse_stream(stream("North has 1."))
    assert out["reply"] == "North has 1." and out["model"] == "claude-test"
    assert out["calls"] == [
        {
            "tool": "query_metric",
            "input": {"metric": "headcount"},
            "sql": SQL,
            "row_count": 1,
            "error": None,
        }
    ]
    assert out["seven_day"] == 0.5 and out["cost_usd"] == 0.1


def test_sql_shown_ignores_line_breaks_but_not_tidying():
    calls = run_evals.parse_stream(stream("x"))["calls"]
    verbatim = "```sql\n" + SQL.replace(" FROM", "\nFROM") + "\n```"
    assert run_evals.sql_shown(verbatim, calls) == (1, 1)
    tidied = SQL.replace("COUNT(*)", "count(1)")
    assert run_evals.sql_shown(tidied, calls) == (0, 1)


def test_labels_match_by_id_or_display_name():
    rows = run_evals.normalise(
        [["North fulfilment centre", 3], ["head_office", 2]], run_evals.label_map(DIMS)
    )
    assert rows == [("north", 3), ("head_office", 2)]


def test_order_counts_only_when_the_question_asks_for_it():
    answer = {"rows": [["head_office", 2], ["north", 3]], "tolerance": 0}
    swapped = [("north", 3), ("head_office", 2)]
    plain_q = {"question": "How many people at each site?", "answer": answer}
    ranked_q = {"question": "Rank the sites by headcount.", "answer": answer}
    assert run_evals.score_rows(plain_q, swapped)[0]
    assert not run_evals.score_rows(ranked_q, swapped)[0]


def test_tolerance_comes_from_the_recorded_answer():
    q = {"question": "What was the rate?", "answer": {"value": 0.0583, "tolerance": 0.0001}}
    assert run_evals.score_rows(q, [(0.05833,)])[0]
    assert not run_evals.score_rows(q, [(0.058,)])[0]


def test_holdout_hash_matches_and_behaviour_has_no_figures_line():
    assert run_evals.holdout_hash_ok()
    assert all("reference_sql" not in q for q in run_evals.load_set("behaviour"))
    assert "json" in run_evals.FIGURES_LINE


def test_hand_written_summary_survives_a_rewrite(tmp_path):
    report = tmp_path / "r.md"
    assert "to write after the run" in run_evals.kept_summary(report)
    report.write_text(
        f"x\n{run_evals.SUMMARY_START}\n## Summary\n\nMine.\n{run_evals.SUMMARY_END}\ny"
    )
    assert run_evals.kept_summary(report) == "## Summary\n\nMine."
