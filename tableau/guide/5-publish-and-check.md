# Part 5: publish and check

You save the finished workbook, hide its sheet tabs (but never a sheet), open each dashboard, and compare every tile with the reference values at the end of this page.

Help pages this part follows (help.tableau.com): "Permissions", section "Show or Hide Sheet Tabs" (Tabbed Views on Tableau Cloud), "Manage Sheets in Dashboards and Stories" (what hiding a sheet does, which we never do).

## 5.1 Save the workbook in the project

1. In the editor, use **File**, then **Save** (or click **Publish** at the top right). The workbook is `Parcelo HR dashboards`, in the project `Parcelo HR`, on the data source `Parcelo HR marts` only.
2. Leave the editor.
3. Since P6-T4 (#113), the 17 worksheets are hidden and only the two dashboards are views. The build by script marks each worksheet's window hidden (`published: false` in `tableau/workbook.yml`); in a hand build, hide each worksheet that sits on a dashboard.

## 5.2 Hide the sheet tabs

Reviewers open each dashboard by its own link, so the tabs along the top are hidden. This is a setting of the published workbook, not of a sheet ("Permissions", "Show or Hide Sheet Tabs").

1. Click **Explore**, open **Parcelo HR**.
2. On the workbook `Parcelo HR dashboards`, open the **Actions** menu (**...**), point to **Tabbed Views**, and click **Hide Tabs**.
3. Open the workbook. Its **Views** tab lists the 2 dashboards only.

## 5.3 Open each dashboard

1. On the workbook's **Views** tab, click `Attendance and overtime anomalies`. It should open in a few seconds, with no sheet tabs along the top.
2. Hover over each tile and chart: the tooltip shows the metric's name and its definition.
3. Do the same for `Retention and turnover risk`.

## 5.4 What to tell the lead after each part

`make tableau-check` reads what you saved, so tell the lead after each part and wait for the result before you go on:

| After | Send | The lead checks |
| --- | --- | --- |
| Part 1, before publishing (1.8) | The screenshots of the canvas, the four field pairs and the five tables' fields, and the counts of visible and hidden fields. | The model, names and counts against `workbook.yml`, by eye. You publish only after the lead's go. |
| Part 1 | "Part 1 done: Parcelo HR marts published as an extract, finished at (time)." | `extract`, `refreshed`, `hidden-fields`, `model` (no workbook exists yet, so `project` can't pass) |
| Part 2 | "Part 2 done: workbook saved with both parameters and 17 calculated fields." | also `project`, `data-source`, `parameters`, `calculated-fields` |
| Part 3 | "Part 3 done: 17 worksheets saved." | also `colours`, `tooltips`, and the worksheet half of `filters` |
| Part 4 | "Part 4 done: both dashboards saved, three actions each." | all 14 checks |
| Part 5 | "Part 5 done: tabs hidden; both dashboards open; check table below (all match / these differ)." | all 14 checks, then `make tableau-parity` |

If a check fails, the lead names exactly what differs. Fix that one thing, save, and tell the lead again.

The one exception is the published data source. It can't be edited in the browser once its credentials are embedded ("Edit a Published Data Source"), so a part 1 problem found after publishing is never patched. If no workbook uses `Parcelo HR marts` yet, delete it and redo part 1 (1-data-source.md, "If a part 1 problem is found later"). If `Parcelo HR dashboards` already connects to it, the lead decides the route first.

## 5.5 Check your work

Each tile must show these values. They come from the reference SQL in `tableau/parity/checks.yml`, run on Snowflake with `uv run python scripts/tab/reference.py --print <worksheet> --state <state>`, and are rounded as the tile formats them.

- **all**: the dashboards as they open: **From month** 1/1/2023, **To month** 11/1/2026, every site, every department.
- **south_q1_2025**: **From month** `1/1/2025`, **To month** `3/1/2025`, **Site** `south` only, every department. The months are January and March 2025: pick them in the control, and check the dates it shows, because your browser's locale may read typed dates day first.

| Worksheet | Tile | all | south_q1_2025 |
| --- | --- | --- | --- |
| `overtime_tile` | Weekly overtime per hourly worker | 4.05 | 4.00 |
| `late_tile` | Late-arrival rate | 2.31% | 1.72% |
| `missing_tile` | Missing clock-out rate | 0.89% | 2.53% |
| `budget_tile` | Budget used | 97.70% | 96.49% |
| `absence_tile` | Absence rate (weekly) | 3.10% | 3.92% |
| `headcount_tile` | Headcount | 899 | 314 |
| `turnover_tile` | Voluntary turnover rate (monthly) | 2.64% | 6.01% |
| `exits_tile` | Leavers | 1,624 | 73 |
| `hires_tile` | Hires | 1,691 | 69 |

Then reset the controls to the defaults (From month 1/1/2023, To month 11/1/2026, all sites) and check the story: on the retention trend, click South in February 2025. Manager 4012 tops the managers chart, and the 6+ weeks / 24+ months cell of the matrix is the darkest.

Any tile that differs: don't change a formula. Send the lead the worksheet, the state and both values.
