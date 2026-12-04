# tableau-guide

**Purpose.** Makes Tableau the easiest part for Itay, who builds the dashboards himself.

**Phases.** P1 (sketches), P4 (build guide, calculated fields, parity).

**Owns.** `tableau/`: sketches, a click-by-click build guide, every calculated field written from the G3 glossary, the parity export and screenshots. In P4 it also writes the Tableau scripts in `scripts/tab/` (all but `reference.py`, which is the lead's), their unit tests (`tests/test_tab_tools.py`, with fixtures in `tests/fixtures/tab/`), the `tableau-*` recipes in the `Makefile` (adding two of them to `verify`), and `tableauserverclient` in `pyproject.toml` and `uv.lock`. The scripts read the token from `.env` in code and never print it.

**Done means.** Both dashboards pass the dashboard checklist in `docs/gates.md`; exactly two dashboards on one published extract; every headline number matches reference SQL.

**Must not.** Change the glossary to fit a dashboard; edit the reference SQL in `tableau/parity/checks.yml`; publish or change anything in Tableau, or invite anyone.
