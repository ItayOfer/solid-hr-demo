# solid-hr-demo: Parcelo HR analytics

An HR analytics environment for a fictional company, Parcelo: about 900 people at four sites, from January 2023 to November 2026. It has three parts.

- **The data:** five HR source systems simulated day by day and modelled in Snowflake, `raw_` → `stg_` → `core_` → `mart_`, in `TEST_SANDBOX.ASSIGNMENT_ITAY`. See the [ERD and table guide](deliverables/summary.md#d1-data-model).
- **Two Tableau dashboards** on one published extract of the marts: *Attendance and overtime anomalies* and *Retention and turnover risk*. See the [overview and links](deliverables/summary.md#d2-dashboards).
- **An AI agent:** your own Claude, connected to an MCP server that serves 31 certified HR metrics and returns the SQL behind every number. Try it with the [quickstart](#quickstart-ask-the-agent-yourself) below.

**Start with the [summary document](deliverables/summary.md).**

**How we know it works:**

- **The data model:** `dbt build` passes 421 models and tests, including 14 invariant tests for the five HR data areas ([P2 gate report](docs/phases/P2-gate.md)).
- **The dashboards:** every number in the dashboards' views equals SQL on Snowflake, 51 of 51 checks ([P4 gate report](docs/phases/P4-gate.md)).
- **The agent:** it matched the dashboards on 22 of 22 questions and passed 57 of 63 eval questions in one scored run; in the questions scored by their numbers, it gave no wrong number ([eval report](evals/reports/2026-12-05.md)).

<!-- quickstart:start -->
## Quickstart: ask the agent yourself

The agent is your own Claude, connected to a small MCP server that runs on your machine. The server holds a semantic layer of 31 certified HR metrics (headcount, turnover, overtime, absence, pay changes and more): 23 defined from the approved glossary and 8 drafted from the warehouse's columns, each certified by a person. Claude asks the server for a metric; the server compiles it to SQL, checks it, runs it on the marts in `TEST_SANDBOX.ASSIGNMENT_ITAY` with your own Snowflake sign-in, and returns the number with the SQL that produced it. For questions no metric answers, Claude can send one guarded, read-only SELECT. Nothing is hosted and no credential is stored: it reads what your Snowflake role can read.

You need `git`, [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 itself), a Snowflake role that can read `TEST_SANDBOX.ASSIGNMENT_ITAY`, and Claude Code or Claude Desktop.

**1. Your Snowflake connection.** Add an entry to `~/.snowflake/connections.toml` and fill in your own values. If your connections already live in `~/Library/Application Support/snowflake/` (macOS, for example from Snowflake CLI), add the entry there instead. `<connection>` is any name you choose; you will use it again below. Keep the file private (`chmod 0600`).

```toml
[<connection>]
account = "<your account>"
user = "<your user>"
# your own sign-in, for example externalbrowser (single sign-on in your browser)
authenticator = "<your sign-in>"
warehouse = "<your warehouse>"
role = "<your role>"
database = "TEST_SANDBOX"
schema = "ASSIGNMENT_ITAY"
```

The server signs in through the Snowflake connector with whatever this entry says. It was tested with a programmatic access token; browser sign-in (`externalbrowser`) goes through the same connector but hasn't been tested here.

**2. Clone and install.**

```bash
git clone https://github.com/ItayOfer/solid-hr-demo.git
cd solid-hr-demo
uv sync --frozen
```

**3a. Claude Code.** Make a new, empty folder for Claude Code, for example `mkdir -p ~/parcelo-agent`, and open a terminal there. Not your home folder, nor any folder the clone is in. Run this there, with `<clone>` replaced by the clone's full path (for example `/Users/you/solid-hr-demo`) and `<connection>` by your entry's name. In a folder that doesn't contain the clone, Claude answers from the server rather than by reading the repository's files.

```bash
# in the new, empty folder
claude mcp add parcelo-hr -- uv run --frozen --directory <clone> semantic-mcp serve --connection <connection>
```

Then start `claude` in that folder. `/mcp` shows the server as connected. The first question that needs data opens your Snowflake sign-in; later questions reuse that session.

If Claude Code says *Not logged in*, type `/login` and sign in with your Claude account. To set the server up again later, run `claude mcp remove parcelo-hr` in that folder first, then the `claude mcp add` line above.

**3b. Claude Desktop.** Open Settings → Developer → Edit Config, add this to `claude_desktop_config.json` with the same two replacements (`<clone>` as a full path), and replace `<uv>` with the full path that `which uv` prints (Claude Desktop may not see your shell's `PATH`). Then restart Claude Desktop. If the first answer times out while you sign in to Snowflake, ask again.

```json
{
  "mcpServers": {
    "parcelo-hr": {
      "command": "<uv>",
      "args": ["run", "--frozen", "--directory", "<clone>", "semantic-mcp", "serve", "--connection", "<connection>"]
    }
  }
}
```

**Three questions to start with.** The data runs through 30 November 2026.

1. What was headcount at each site at the end of November 2026? Show me the SQL.
2. How did voluntary turnover at South change by quarter in 2025?
3. Did the customer support centre hire anyone in 2025, and which company event explains it?

**What the guardrails refuse.** These are enforced in the server's code, not left to Claude:

- A metric that isn't certified, or whose computation changed since it was certified.
- Any SQL but one read-only SELECT: writes, table changes, several statements, `select … into`.
- Any table but a `mart_` table in `TEST_SANDBOX.ASSIGNMENT_ITAY`; table functions, stages, system functions and user-defined functions.
- Personal and contact columns (names, birth dates, gender, emails, phone numbers, home addresses), anywhere, and `select *` over a table that has one.
- One person's pay. Ad hoc SQL can't read pay columns. A pay metric can't be grouped or filtered by person, and any group of fewer than 5 people in person-level pay is hidden, with a note saying so. Department-month pay cost and budget variance count as organisational finance, so they are shown for every department, however small.
- Results over 1,000 rows, and statements running over 60 seconds.

Every statement carries the query tag `semantic_mcp`, so you can find it in your query history. How the layer is drafted, corrected and certified: [`packages/semantic_mcp/README.md`](packages/semantic_mcp/README.md).
<!-- quickstart:end -->

## Other MCP clients

The server speaks MCP over stdio, so any MCP client can start it, for example Cursor or VS Code's agent mode. Use the same server command as the quickstart: `uv run --frozen --directory <clone> semantic-mcp serve --connection <connection>`.

The quickstart above is the tested path, with Claude. Other clients get the same four tools and the same guardrails, but their answers weren't evaluated. The evals ran on Claude: [`evals/reports/2026-12-05.md`](evals/reports/2026-12-05.md).

## How it fits together

```
spec ─► generator ─► source files ─► Snowflake: raw_ ─► stg_ ─► core_ ─► mart_
                                                                     │
                                  Tableau extract ─► two dashboards ◄┘
                                                                     │
   warehouse metadata + dbt code + Tableau workbook + glossary ─► semantic layer builder
                                                                     │  (a human certifies)
                                                certified semantic layer ─► MCP server ─► any agent
```

See `docs/architecture.md` for the full picture and `docs/traceability.md` for how each requirement of the assignment is met and checked.

## Repository map

| Path | What it holds |
| --- | --- |
| `packages/semantic_mcp/` | Reusable: introspect → draft → certify → serve over MCP |
| `packages/hr_datagen/` | The demo company: simulation and source-file writers |
| `pipeline/` | dbt project: `raw_` → `stg_` → `core_` → `mart_`, with tests |
| `spec/` | Table definitions and the scenario, the single source for both |
| `semantic/` | The certified semantic layer for this demo |
| `evals/` | Question sets, the harness, dated reports |
| `tableau/` | Sketches, calculated fields, parity checks, screenshots |
| `deliverables/` | The summary document and the ERD pictures |
| `docs/` | Architecture, traceability, phases, gates, decisions, process, agent roles |

## How it was built

It was built with Claude Code, in phases, by a small team of AI agents with a person at every checkpoint.

**The full story, with pictures:** [`docs/how-it-was-built.md`](docs/how-it-was-built.md): the lifecycle, the agents and their models, every `make` command, and the key decisions. The system design is in [`docs/architecture.md`](docs/architecture.md).

- **Agents with one job each.** A lead session ran each phase. Specialist agents built the parts in their own worktrees: data engineer, semantic engineer, MCP engineer, Tableau guide, eval author, data QA and docs writer. A reviewer agent read every pull request without the builder's reasoning, and a phase auditor checked each phase at its start and its end. The rules are in [`AGENTS.md`](AGENTS.md); the role cards, with each agent's model and effort, are in [`docs/agents/`](docs/agents/README.md) and [`.claude/agents/`](.claude/agents/).
- **Spec and tests first.** Each phase started from a written spec. Its acceptance tests were committed, failing, before any code, with the few exceptions recorded in [ADR-008](docs/decisions/ADR-008-delivery-process.md) and [ADR-016](docs/decisions/ADR-016-p5-one-scored-run.md). No table, column or metric exists unless the spec or the certified layer defines it.
- **Gates with a person in the loop.** Each phase ended at a gate. Automated checks ran first, then hand checks by a person ([`docs/gates.md`](docs/gates.md)). Only a person certified the semantic layer's metrics, and the server serves nothing else.
- **The assignment as the north star.** [`docs/traceability.md`](docs/traceability.md) maps every requirement to the check that proves it.

| Phase | What it delivered | Evidence |
| --- | --- | --- |
| P0 Setup | Access, CI, guards, a script sign-in to Snowflake | [Gate G0](docs/phases/P0-gate.md) |
| P1 Design | The story, the data model and ERD, the metric glossary, dashboard sketches | [Gates G1 to G4](docs/phases/P1-gate.md) |
| P2 Data | Generator, load, dbt models and invariant tests | [Gate G5](docs/phases/P2-gate.md), [QA evidence](docs/phases/P2-qa/README.md) |
| P3 Semantic layer and agent | The builder, the certified layer, the MCP server and its guardrails | [Gates G6 and G7](docs/phases/P3-gate.md) |
| P4 Dashboards | The extract and both dashboards, built by script | [Gate G8](docs/phases/P4-gate.md) |
| P5 Evals | One scored run of 63 questions | [Gates G9 and G10](docs/phases/P5-gate.md), [eval report](evals/reports/2026-12-05.md) |
| P6 Delivery | The summary document and this README | [Gate G11](docs/phases/P6-gate.md), [summary](deliverables/summary.md) |

Each phase's spec, with its handoff note at the end, is in [`docs/phases/`](docs/phases/README.md). The reasons behind each choice are in [`docs/decisions/`](docs/decisions/), and the dated record is in [`docs/journal.md`](docs/journal.md).
