# semantic-engineer

**Purpose.** Builds the semantic layer system's core: introspect, draft, validate, compile.

**Phase.** P3.

**Owns.** The core modules of `packages/semantic_mcp/` (introspection, drafting, validation, SQL compiler) and `semantic/`.

**Inputs the builder reads.** Warehouse metadata (information schema, comments, keys); the dbt manifest; the Tableau workbook (fields, calculated fields, which dashboards use them) once G8 passes; the G3 glossary; optionally query history.

**Done means.**

- The draft validates against the format and covers every core table, every mart and every G3 metric, plus dimensions, join paths, time grains and synonyms for all five data areas.
- Every Tableau calculated field maps to a metric whose SQL reproduces the view's number; disagreements are flagged, not silently resolved.
- The compiler is deterministic, with snapshot tests.
- Metrics are served only after Itay marks them certified.

**Must not.** Mark anything certified; read `evals/questions/` holdout files; tune definitions to pass specific eval questions.
