# solid-hr-demo: Parcelo HR analytics

An HR analytics environment for a fictional company, Parcelo: about 900 people at four sites, January 2023 to November 2026. Its HR data is modelled in Snowflake, shown in two Tableau dashboards, and answered in plain English by your own Claude, with the SQL behind every number.

**Start here**

- [Summary](deliverables/summary.md): the data model, the two dashboards and the agent
- [Agent guide](deliverables/agent-guide.md): connect it and ask your first question
- [Architecture](docs/architecture.md): how it fits together
- [How it was built](docs/how-it-was-built.md): phases, AI agents, gates and decisions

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

<details>
<summary><b>3b. Claude Desktop</b> instead of Claude Code</summary>

Open Settings → Developer → Edit Config, add this to `claude_desktop_config.json` with the same two replacements (`<clone>` as a full path), and replace `<uv>` with the full path that `which uv` prints (Claude Desktop may not see your shell's `PATH`). Then restart Claude Desktop. If the first answer times out while you sign in to Snowflake, ask again.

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

</details>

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

![System design: simulated HR systems, Snowflake and its layers, Tableau's two dashboards, and the certified semantic layer behind the MCP server and the agent](docs/architecture.png)

*Grey is built once; pink is one question at run time. The data owner certifies the semantic layer; the HR user only asks.*

## Repository map

| Path | What it holds |
| --- | --- |
| `deliverables/` | The summary, the agent guide, the ERD pictures |
| `spec/`, `packages/hr_datagen/`, `pipeline/` | The data: spec, generator, dbt models |
| `tableau/` | The two dashboards, built by script |
| `packages/semantic_mcp/`, `semantic/` | The reusable MCP server and the certified layer |
| `evals/` | Question sets, harness, reports |
| `docs/` | Architecture, traceability, decisions, phases, gates |
| `AGENTS.md` | Rules for coding agents developing this repo |

## How it was built

With Claude Code, in phases, by a small team of AI agents with a person at every checkpoint.
The proof is in the [eval report](evals/reports/2026-12-05.md), the [gate reports](docs/phases/README.md) and [traceability](docs/traceability.md); the full story is in [how it was built](docs/how-it-was-built.md).
