# solid-hr-demo: Parcelo HR analytics

An HR analytics environment for a fictional company, Parcelo: about 900 people at four sites, January 2023 to November 2026. Its HR data is modelled in Snowflake, shown in two Tableau dashboards, and answered in plain English by your own Claude, with the SQL behind every number.

**Start here**

- [Summary](deliverables/summary.md): the data model, the two dashboards and the agent
- [Agent guide](deliverables/agent-guide.md): connect it and ask your first question
- [Architecture](docs/architecture.md): how it fits together
- [How it was built](docs/how-it-was-built.md): phases, AI agents, gates and decisions

<!-- quickstart:start -->
## Quickstart: ask the agent yourself

Your own Claude asks a small MCP server on your machine, which holds 31 certified HR metrics. Every number comes back with the SQL that produced it, run with your own Snowflake sign-in; nothing is hosted. The [agent guide](deliverables/agent-guide.md) explains the rest.

You need `git`, [uv](https://docs.astral.sh/uv/), Claude Code or Claude Desktop, and a Snowflake role that can read `TEST_SANDBOX.ASSIGNMENT_ITAY`.

**1. Add your Snowflake connection** to `~/.snowflake/connections.toml` and keep the file private (`chmod 0600`). `<connection>` is any name you like. On macOS, if your connections are in `~/Library/Application Support/snowflake/`, add it there.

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

**2. Clone and install.**

```bash
git clone https://github.com/ItayOfer/solid-hr-demo.git
cd solid-hr-demo
uv sync --frozen
```

**3. Connect Claude Code.** In a new, empty folder (not your home folder, nor one that holds the clone), run this with the clone's full path and your connection's name:

```bash
# in the new, empty folder
claude mcp add parcelo-hr -- uv run --frozen --directory <clone> semantic-mcp serve --connection <connection>
```

Start `claude` there: `/mcp` shows the server connected, and the first data question opens your Snowflake sign-in. If it says *Not logged in*, type `/login`. To set up again, run `claude mcp remove parcelo-hr` there first.

<details>
<summary><b>Claude Desktop</b> instead of Claude Code</summary>

In Settings → Developer → Edit Config, add this to `claude_desktop_config.json`, with `<clone>` (a full path), `<connection>` and `<uv>` (the path `which uv` prints) filled in, then restart Claude Desktop. If the first answer times out while you sign in, ask again.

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

**Try these** (the data runs through 30 November 2026):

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
The proof is in the [eval report](evals/reports/2026-12-05.md), the [gate reports](docs/phases/) and [traceability](docs/traceability.md); the full story is in [how it was built](docs/how-it-was-built.md).
