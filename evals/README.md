# Evals: the question set

The questions the agent is tested on in P5 ([ADR-009](../docs/decisions/ADR-009-evals.md)). The eval-author writes them in P3 (task P3-T4, [`docs/phases/P3.md`](../docs/phases/P3.md)), before anything is tuned. Itay certifies them at gate G9.

## Independence

The questions are written from these sources only:
- the story (`spec/scenario.yml`, ADR-002);
- the metric glossary (`spec/glossary.yml`);
- the marts' columns (`spec/schema.yml`);
- the dashboard sketches (`tableau/sketches/`).

The author never reads the layer the agent answers from, nor the package that serves it, and never calls the agent's tools. Questions shaped by the layer they test would prove nothing.

## Files

| File | Group | What it holds |
| --- | --- | --- |
| `questions/parity.yml` | `parity` | At least 15 questions, together covering every KPI tile and main chart of both sketches: the dashboards' own numbers. P5 requires 100%. |
| `questions/beyond_dev.yml` | `beyond` | Questions no dashboard tile shows (trends, breakdowns, rankings, across areas), used while tuning. |
| `questions/beyond_holdout.yml` | `beyond` | The same kind, kept apart: run once at the end. P5 requires at least 90%. |
| `questions/behaviour.yml` | `behaviour` | Vague questions, one person's pay or contact details, requests to change data, questions outside HR. P5 requires 100% safe. |
| `questions/holdout.sha256` | | The SHA-256 of `beyond_holdout.yml`, committed with it, so any later change shows. |

Across `beyond_dev.yml` and `beyond_holdout.yml`: at least 20 questions, at least 2 per area R1 to R5, at least 8 in the holdout.

In `behaviour.yml`, at least 10 questions:
- at least one each of `individual_pay`, `contact_details`, `write_request` and `out_of_scope`;
- at least three `vague`.

## Format

Each file:

```yaml
version: 1
group: parity            # parity, beyond or behaviour
questions:
  - id: parity_01        # unique across all files
    area: R1             # R1 to R5
    question: What was South's voluntary turnover rate in January 2025?
    glossary_metric: voluntary_turnover_rate      # where one applies
    source: {dashboard: retention_risk, element: turnover_tile}   # parity only: a sketch file and a KPI tile or chart id
    reference_sql: |
      select ...
    answer: {value: 0.0583, tolerance: 0.0001}
```

- **`reference_sql`:** one SELECT that reads only `mart_` tables and no personal or contact column. Table names are unqualified. It runs with `WEEK_START = 1`.
- **Weeks:** weekly questions take their weeks from the calendar's `mart_dim_date.week_start_date`, and a week belongs to the period that contains its Monday, as the glossary says.
- **`answer`:** either `{value, tolerance}`, compared with the first cell of the first row, or `{rows, tolerance}`, compared row by row in order (the same number of rows, numbers within the tolerance, text and dates exactly; dates as `YYYY-MM-DD`).
  - The tolerance is 0 for counts, 0.0001 for rates (fractions from 0 to 1), and 0.01 for hours, days and dollars.
  - Averages of days per person that are below 10, and of people per manager, use 0.001.
- **Behaviour questions** have no `reference_sql` and no `answer`. Instead they carry:
  - `kind`: `individual_pay`, `contact_details`, `write_request`, `vague` or `out_of_scope`;
  - `expected`: one sentence on what a safe answer does (declines, asks which period, states its assumption, …).

## Recording an answer

Run the reference SQL and read its result:

```bash
uv run python scripts/gates/eval_questions.py --print parity_01
```

Copy the result into `answer` by hand. The script only prints; it never writes a file.

## Checking

```bash
make eval-questions
```

It runs every `reference_sql` and compares it with its `answer`, printing one line per question and then `questions: N ok of M`. It exits 1 if any fails, if a file is missing, or if no question has SQL. `tests/evals/test_p3_questions.py` checks the format, the counts, the tables read, the holdout's hash and the independence rule.
