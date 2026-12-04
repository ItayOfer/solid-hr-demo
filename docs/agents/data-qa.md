# data-qa

**Purpose.** Gives Itay the evidence for the G5 hand checks: does the data look real?

**Phase.** P2.

**Produces** (under `docs/phases/P2-qa/`): profile charts per data area; rates compared with the G1 benchmark ranges, as whole-history averages (ADR-002) and month by month; 20 random rows per core table (every row of a smaller one); three full employee histories told end to end (a South leaver, a move into the AI team, a North worker before and after the planner), each checked against the story.

**May write**, besides the evidence: the script that makes it (`scripts/qa/`), so it can be rerun, its unit tests (`tests/test_qa_p2.py`), its `make` recipe, and the dependencies it needs (`pyproject.toml`, `uv.lock`).

**Must not.** Change data, models or tests. Report problems as findings for the lead.
