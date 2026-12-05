# ADR-015 Tableau: the dashboards are built by script, from the spec

- **Status:** Accepted, 2026-12-04
- **Date:** 2026-12-04
- **Decided by:** Itay
- **Serves:** A2.1, A2.2, A2.3
- **Amends:** ADR-014's plan of a hand build, and the rule in `docs/phases/P4.md` and `AGENTS.md` that only Itay creates, changes or publishes anything in Tableau
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

P4 planned a hand build: Itay follows a click-by-click guide in Tableau Cloud's browser editor, about five hours of work. Starting part 1, Itay found it too heavy to do by hand, and asked whether the build could be done by an agent.

Everything he would build is already written down in `tableau/workbook.yml`, field by field, and checked against the glossary and the sketches. All 17 formulas agree with the reference SQL, which was written independently.

What we found on 4 December:
- Tableau publishes official XML schemas for the workbook format (github.com/tableau/tableau-document-schemas, February 2026).
- The REST API publishes workbook and data source files, and creates extracts.
- Several community projects generate Tableau workbooks from a spec and publish them to Tableau Cloud.
- Tableau's own MCP server reads and queries; it doesn't author.

## Options

1. **Hand build, as planned.** Certain to be possible in the browser, apart from the gaps the guide flags. It costs Itay about five hours, on the busiest day.
2. **A generator in the repo.** A script writes the data source and workbook files from `workbook.yml` plus a layout file, validates them against Tableau's schema, and publishes them through the REST API. It's agent time, not Itay's, and the spec stays the single source. The risk: the file format is large, and a detail the schema accepts can still render wrongly, so every layer of checking below has to pass.
3. **Tableau's Document API.** Official, but it only edits connections in existing files; it doesn't author worksheets or dashboards.
4. **A third-party MCP server or package.** It would be faster to start, but it's unvetted code running against Itay's Tableau site and the Snowflake connection.
5. **Browser automation of the editor.** Slow and brittle with drag and drop.

## Decision

Option 2, with a hand fallback:

- **What the generator is.** `scripts/tab/build.py` writes the data source (`.tds`) and the workbook (`.twb`) from `tableau/workbook.yml` and `tableau/layout.yml`. It validates the workbook against Tableau's official XSD for 2026.3, the site's release, and both generated files declare format version 18.1, as every real Tableau file does (Tableau Cloud 2026.3.4 refuses a file that declares 26.3; see the Result). The lead vendored the XSD under `tableau/xsd/2026_3/`, with its licence, and validation never fetches anything over the network. It publishes both into the project "Parcelo HR" through the REST API with Itay's token, creates the extract, and renders screenshots.
- **Look first, then build.** A layout agent (tableau-guide, Sonnet) turns the G4 wireframes into `tableau/layout.yml`, every zone's position and size, and renders a preview of each dashboard. Itay approves the preview before the build agent (tableau-guide, Opus) writes the generator.
- **What scripts may change in Tableau:**
  - create or overwrite exactly two items: the data source "Parcelo HR marts" and the workbook "Parcelo HR dashboards" (their names read from `workbook.yml`);
  - create the project "Parcelo HR" if it is missing;
  - create or refresh that data source's extract;
  - call the REST API's validate-only Validate Workbook on the generated file, if the site offers it. This changes nothing on the site, and it is never "Validate Workbook and Upload", which publishes.

  Nothing else: no deleting, no users, groups, permissions, sharing, site settings, or other projects' content. Reading stays as before. `build.py` enforces this in code: its only calls that change the site go through one guard, which allows exactly these operations on exactly these names. Its unit tests check that against a fake server.
- **Credentials.** The published data source carries no password from a script; no agent enters a credential anywhere. The generator takes only the Snowflake server, warehouse, role and user from the named connection, never its token. Itay embeds his Snowflake token himself (**Data Sources → Parcelo HR marts → Connections → Edit Connection**, about two minutes), as he did at G0. Then the script creates the extract. The Tableau token is read from `.env` in code and never printed, as before. Republishing the data source replaces the embedded credential and the extract, so it needs Itay's two-minute step again. The generator therefore settles the data source's model and fields offline (the 14 checks on the generated files) before its first publish, and republishes it only when a check requires it.
- **The hand fallback.** If a part can't be generated so that it renders right in reasonable time, Itay adds just that part in the browser, following steps the lead writes from the guide. The parts most at risk are the dashboard layout and the click actions. `workbook.yml` stays the spec either way, and the checks don't change. Fallback parts come last: a later `--publish-workbook` would overwrite them, so after a hand part the workbook is not republished, or that part is redone.
- **The guide stays.** It documents the build and is the fallback's source.

## How the result is validated

Each layer must pass before the next:

1. **Offline** (`tests/tableau/test_p4_build.py`, written first; T3's own `tests/test_tab_build.py`):
   - the layout places every worksheet and control once, inside the dashboard, without overlap;
   - the workbook validates against the XSD, checked in the test itself and not only by the generator's `validate`;
   - the generated files, read by the same parser that reads the published files, pass all 14 checks against `workbook.yml`;
   - no credential is in any file, and no Tableau host, site, Snowflake server or user is printed;
   - the output is the same every run, in separate processes;
   - only the allowed operations reach the site (a fake server).
2. **Tableau accepts it:** the publish succeeds and every view renders through the REST API.
3. **Structure:** `make tableau-check`, 14 checks on the published workbook. Tableau returns a published workbook nearly as it was uploaded, so this re-reads the generator's own file with the layer 1 parser. Its new evidence is the REST facts: the project, the extract, the refresh, the views. The independent evidence is in layers 2, 4, 5 and 7.
4. **Numbers:** `make tableau-parity`, every number in 17 views against Snowflake, in three states (51 views), 100%.
5. **Look:** screenshots compared with the approved preview, by the lead, then by Itay as part of G8 hand check 1.
6. **Independent eyes:** the reviewer on the build PR; the phase-auditor's exit audit at G8.
7. **Itay's G8 hand checks:** the dashboard checklist, the click actions, the story state, a second account.

## Why

- **Itay's time,** on the busiest day, for work whose every field is already specified.
- **The spec becomes the build, not a description of it.** That is the same idea as the semantic layer, and it makes a good interview story.
- **The safety net was already built for the hand route** (the 14 checks and the 51-view parity), and it applies unchanged.

## At scale

Workbooks generated from a governed spec in CI, published to a staging project, promoted after the same checks.

## With more time

Generate the data source's calculations into the published data source, and keep a library of tested worksheet templates.

## Result

**Everything was generated; nothing was finished by hand.** `scripts/tab/build.py` generated the data source "Parcelo HR marts" and the workbook "Parcelo HR dashboards" from `tableau/workbook.yml` and `tableau/layout.yml`, and published them into "Parcelo HR". Itay embedded his Snowflake token himself (N9); no script or agent entered a credential.

- **Evidence.**
  - Offline: the 5 acceptance tests and the build's own unit tests, including the guard and never-shown.
  - Live: `make tableau-check` gives 14 of 14, and `make tableau-parity` gives 51 of 51, on the published workbook.
  - Screenshots compared with the approved previews.
- **Format version.** Tableau Cloud 2026.3.4 refuses a file that declares version 26.3 ("Version mismatch"). Both files declare format version 18.1, like every real Tableau file on the site, and the workbook is validated against the official 2026.3 XSD.
  - Tableau's validate-only Validate Workbook is information only: for 26.3 its schema doesn't compile, and for 18.1 it uses an older schema.
- **Data-source causes.** Three causes cost four rounds of Itay's credential step, because every republish of the data source wipes the embedded credential. Each is fixed and now has a test:
  1. the TIME columns were declared as measures, so Tableau couldn't load the data source;
  2. the metadata ordinals repeated across tables;
  3. the connection listed its tables in the spec's order, not in the order Tableau walks the relationship tree (depth first from the root, children alphabetically). The extract then put three tables' columns under the wrong logical tables. Tableau's own sample data sources list them in that walk order.
- **Safety stop.** `--publish-source` now refuses to replace a data source that already exists, with or without an extract, unless `--replace-source` is given, and says the credential would be wiped. (The first version stopped only when an extract existed, which left the window between Itay's credential step and the extract open; the review closed it.)
- **The look,** with the workbook republished only:
  - site legends with every site, from a wider legend zone in `layout.yml` (lead-approved);
  - staggered event-marker labels, keeping the full titles;
  - plain axis titles, with no raw field labels.

  Tableau ignored a custom date format on the axes, so the axis ticks keep Tableau's default ("Nov 1, 22"). That is a known, cosmetic limit.
- **Fine-tuning after the owner's first look at the live site,** again with the workbook republished only:
  - **Canvas.** 1400 × 820 with real margins. Tableau had stretched the outer zone over the layout's margins, so everything came out about 4% wider than `layout.yml` said and touched the right edge. The root zone now carries the margins as its padding.
  - **Controls.** Each control's title sits above its value, and the months read "Jan 2023".
  - **Charts.**
    - Weekly absence is a full chart beside the weekly overtime chart (chosen over removing it: the in-tile sparkline was too small to read), so all five tiles are plain numbers. Its data, worksheet and parity check are unchanged; the sketch records the change.
    - The risk matrix's rates are centred in their cells.
    - **Titles name the metric:** each chart title is the glossary metric's name, plus "by <dimension>" when the chart splits by it, so it holds under any filter ("Weekly overtime, North vs South" became "Average weekly overtime per hourly worker, by site"). Tile labels use the same names (the overtime tile drops "Average" to fit), axis ticks drop pointless decimals, and single-series marks are a neutral grey rather than a site's colour.
    - Axis and legend titles are plain and short.
    - The department heatmap has month headers.
    - A line under the risk matrix and the managers chart says what their rows and columns are.
  - **Event markers.** Short labels ("North planner"), with each event's full title in its tooltip. Tableau ignored horizontal alignment on reference-line labels.
  - **Where the settings live.** A `look:` section in `layout.yml`, since T2's test fixes `workbook.yml`'s keys.
  - **Left as they are:**
    - The managers chart scrolls: over the whole history it lists 80 managers, all of them, as the sketch says. The story's click narrows it to a few.
    - Departments keep their ids (`north_picking`), the names the agent uses.
    - Continuous date axes keep "Jan 1, 23".
