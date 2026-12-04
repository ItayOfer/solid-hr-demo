# solid-hr-demo

An HR analytics demo environment: simulated company data modelled in Snowflake, two Tableau dashboards on one stored extract, and an AI agent that answers questions about the data through a certified semantic layer served over MCP.

> Status: the agent is ready to try: follow the quickstart below. This README is finished in phase 6.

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
| `tableau/` | Sketches, calculated fields, parity exports, screenshots |
| `deliverables/` | Summary document, ERD, agent guide |
| `docs/` | Architecture, traceability, phases, gates, decisions, process, agent roles |

## How this repo is built

Every task has an issue and a pull request into `dev`; each phase ends with a release into `main` and a tag. Decision records are in `docs/decisions/`, gate reports in `docs/phases/`.
