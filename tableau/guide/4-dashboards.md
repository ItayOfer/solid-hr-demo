# Part 4: the two dashboards

You put the worksheets on two dashboards laid out as the previews in `tableau/layout/` (`attendance_anomalies.svg`, `retention_risk.svg`, drawn from `tableau/layout.yml`, the current look; the G4 wireframes in `tableau/sketches/` show the design as approved at G4), add the four controls, and create the three click actions on each.

Help pages this part follows (help.tableau.com): "Create a Dashboard", "Size and Lay Out Your Dashboard", "Create Parameters" (showing a parameter control), "Apply Filters to Multiple Worksheets", "Filter Actions", "Create Advanced Highlight Actions", "Actions and Dashboards".

## 4.1 Moves you will repeat

**A. Show a control.** Click a worksheet on the dashboard to select it. Open its **More Options** drop-down (the small arrow on the right of the frame around it). Point to **Parameters** and click the parameter, or point to **Filters** and click the field. Tableau adds the card, usually on the right side; drag it by its top edge into the controls row.

**B. A card's title.** Open the card's drop-down (top right of the card) and click **Edit Title**. Replace the text and click **OK**. Set the title's size to **9**. Each control card is about 52 pixels high, with its title above the box and the box wide enough for the full value.

**E. Fit and frame.** For each worksheet on the dashboard, open its drop-down, **Fit**, **Entire View** (`turnover_by_manager`: **Fit Width**, so its bars scroll). Give every item no border and an inner margin of 4 pixels (**Layout** tab).

Before the first action: if the **Dashboard** menu has no **Actions** in the browser, or **Add Action** offers no **Filter** or **Highlight**, stop and tell the lead, with a screenshot. Tableau's help disagrees here. "Web Authoring and Tableau Desktop Feature Comparison" says actions "must be configured in Tableau Desktop", while "Filter Actions" and "Create Advanced Highlight Actions" say they apply to Tableau Cloud.

**C. A filter action** ("Filter Actions"):
1. Open the **Dashboard** menu and click **Actions**. Click **Add Action**, then **Filter**.
2. **Name:** as given.
3. **Source Sheets:** the dashboard; tick only the source worksheet.
4. **Run action on:** **Select**.
5. **Target Sheets:** the dashboard; tick only the target worksheets.
6. **Clearing the selection will:** **Show all values**.
7. **Filter:** **Selected Fields**. For each field given, add a row with that field as **Source Field** and the same field as **Target Field** (data source `Parcelo HR marts`).
8. Click **OK**, then **OK** in the **Actions** dialog.

**D. A highlight action** ("Create Advanced Highlight Actions"):
1. **Dashboard** menu, **Actions**, **Add Action**, then **Highlight**.
2. **Name**, **Source Sheets**, **Run action on:** **Select**, and **Target Sheets** as in move C.
3. **Targeted Highlighting:** **Selected Fields**, and tick the field given.
4. Click **OK**, then **OK**.

## 4.2 "Attendance and overtime anomalies"

### Size, title and headline

1. Click the **New Dashboard** icon in the tab bar at the bottom. Rename its tab (double-click it) to `Attendance and overtime anomalies`.
2. In the **Dashboard** pane on the left, under **Size**, choose **Fixed size**, then **Custom**: **Width** `1400`, **Height** `820` (a 13-inch laptop shows it without scrolling). Leave an outer margin (the dashboard's padding, **Layout** tab) of 16 pixels at the top and 28 on the left, right and bottom.
3. Tick **Show dashboard title** at the bottom of the left pane (or use the **Dashboard** menu, then **Show Title**). Double-click the title and replace `<Sheet Name>` with the text below, in **Bold**, size **16**:
   `Attendance and overtime anomalies`

### Layout, top to bottom (as in `tableau/layout/attendance_anomalies.svg`; exact pixels in `tableau/layout.yml`)

Keep **Tiled** layout. From **Objects** in the left pane, and **Sheets** above it:

1. **Header row.** Drag a **Horizontal** object under the title. Into it, drag a **Text** object and type the headline, in grey `#555555`, size **12**:
   `Overtime split after North's AI planner; South's fell after its own`
   Then drag the sheet `data_as_of` into the same row, on the right, without its title (about 200 pixels).
2. **Controls row** (about 52 pixels high). Drag a **Horizontal** object under the header row. It holds the four controls (4.2, "Controls").
3. **Tiles row** (about 84 pixels high). Drag a **Horizontal** object under the controls row. Into it, from left to right, drag `overtime_tile`, `late_tile`, `missing_tile`, `budget_tile` and `absence_tile`, evenly (about 256 pixels each).
4. **Main chart row** (about 250 pixels high). Drag a **Horizontal** object under the tiles row. Into it drag `overtime_by_month_site` (left, about 800 pixels, 60% of the width) and `absence_sparkline`, the weekly absence chart (right, about 530 pixels, 40%).
5. **Bottom row** (about 270 pixels high). Drag a **Horizontal** object under the main chart. Into it drag `overtime_heatmap` (left, about 860 pixels wide) and `missing_clock_outs_by_week_site` (right).
6. Legends: keep the `site_id` colour legend of `missing_clock_outs_by_week_site` (its three sites) and move it into the controls row, on the right, without a title, in two rows if it needs them. Put the heatmap's colour legend under the heatmap, titled `Hours`.
7. Move E on every worksheet on the dashboard.

Drag the edges between items to resize them. To set an exact size, select the item and use the **Layout** tab of the left pane.

### Controls

1. Move A on `overtime_tile`: **Parameters**, `date_from`. Then **Parameters**, `date_to`.
2. Move A on `missing_clock_outs_by_week_site`: **Filters**, `site_id`. Then **Filters**, `department_id`. On each card's drop-down, tick **Only Relevant Values**, so head office, which doesn't clock in, isn't offered.
3. Drag the four cards into the controls row, in this order: `date_from`, `date_to`, `site_id`, `department_id`.
4. Move B on each card:

| Card | Title |
| --- | --- |
| `date_from` | `From month` |
| `date_to` | `To month` |
| `site_id` | `Site` |
| `department_id` | `Department` |

5. On the `site_id` card, open its drop-down and point to **Apply to Worksheets**: **All Using This Data Source** must be the one selected (set in part 3). Check the same on the `department_id` card.

The parameters belong to the whole workbook, so the date controls change every worksheet that has a date-range helper.

### The three actions

| # | Move | **Name** | Source | Targets | Fields |
| --- | --- | --- | --- | --- | --- |
| 1 | C, filter | `Site filters the dashboard` | `overtime_by_month_site` | `overtime_tile`, `late_tile`, `missing_tile`, `budget_tile`, `absence_tile`, `absence_sparkline`, `overtime_heatmap`, `missing_clock_outs_by_week_site` | `site_id` |
| 2 | C, filter | `Department filters the dashboard` | `overtime_heatmap` | `overtime_tile`, `late_tile`, `missing_tile`, `budget_tile`, `absence_tile`, `absence_sparkline`, `overtime_by_month_site`, `missing_clock_outs_by_week_site` | `department_id` |
| 3 | D, highlight | `Highlight site` | `missing_clock_outs_by_week_site` | `overtime_by_month_site`, `overtime_heatmap`, `missing_clock_outs_by_week_site` | `site_id` |

`site_id` and `department_id` here are the root's (under `MART_DIM_DEPARTMENT`), never a fact's bracketed field.

What each should do, from the sketch:
1. Click a site's line on the main chart: every other tile and chart shows only that site.
2. Click a heatmap cell: every other tile and chart shows only that department.
3. Click a point in the clock-out chart, or a site in the colour key: that site is highlighted in the three site charts.

Save.

## 4.3 "Retention and turnover risk"

### Size, title and headline

1. **New Dashboard**; rename its tab to `Retention and turnover risk`.
2. **Size:** **Fixed size**, **Custom**, **Width** `1400`, **Height** `820`, with the same margin (16 pixels at the top, 28 elsewhere).
3. **Show dashboard title**, and set it to the text below, in **Bold**, size **16**:
   `Retention and turnover risk`

### Layout, top to bottom (as in `tableau/layout/retention_risk.svg`; exact pixels in `tableau/layout.yml`)

1. **Header row.** A **Horizontal** object with a **Text** object holding the headline, in grey `#555555`, size **12**:
   `South's early-2025 wave: one team, long overtime, no promotion`
   and the sheet `data_as_of` on the right, narrow, without its title.
2. **Controls row** (about 52 pixels high). A **Horizontal** object for the four controls.
3. **Tiles row** (about 84 pixels high). A **Horizontal** object with `headcount_tile`, `turnover_tile`, `exits_tile`, `hires_tile`, left to right, evenly (about 324 pixels each).
4. **Charts.** A **Horizontal** object under the tiles. Into it:
   - on the left (about 880 pixels wide), a **Vertical** object with `turnover_by_month_site` on top (about 300 pixels high) and `turnover_by_manager` below it;
   - on the right, `risk_matrix`, the full height of the row.
5. Legends: keep the `site_id` colour legend in the controls row, on the right, without a title, in two rows (all four sites show). Put the risk matrix's colour legend under the matrix, titled `Turnover`.
6. Move E on every worksheet on the dashboard.

### Controls

Exactly as for the first dashboard (4.2, "Controls"), using move A on `headcount_tile`: `date_from`, `date_to`, `site_id`, `department_id`, titled `From month`, `To month`, `Site`, `Department`. Here only the department card is set to **Only Relevant Values**.

### The four actions

| # | Move | **Name** | Source | Targets | Fields |
| --- | --- | --- | --- | --- | --- |
| 1 | C, filter | `Site and month filter the dashboard` | `turnover_by_month_site` | `turnover_tile`, `exits_tile`, `hires_tile`, `risk_matrix`, `turnover_by_manager` | `site_id`, `month_start_date` |
| 2 | C, filter | `Manager filters the dashboard` | `turnover_by_manager` | `headcount_tile`, `turnover_tile`, `exits_tile`, `hires_tile`, `turnover_by_month_site`, `risk_matrix` | `manager_employee_id` |
| 3 | C, filter | `Matrix cell filters the dashboard` | `risk_matrix` | `headcount_tile`, `turnover_tile`, `exits_tile`, `hires_tile`, `turnover_by_month_site`, `turnover_by_manager` | `overtime streak band`, `promotion gap band`, `pay_basis` |
| 4 | C, filter | `Site filters headcount` | `turnover_by_month_site` | `headcount_tile` | `site_id` |

`site_id` is the root's; `month_start_date`, `manager_employee_id` and `pay_basis` are the employee-month fact's (bare names, no brackets).

What each should do, from the sketch:
1. Click a site's point in a month on the trend: the other tiles, the matrix and the managers show that site and month (South in February 2025 shows that month's managers and bands). `Headcount`, counted at the end of the date range, shows the site only.
2. Click a manager's bar: the tiles, the trend and the matrix show that manager's team.
3. Click a matrix cell: the tiles, the trend and the managers show only hourly people in that cell (`pay_basis` goes along, so the "0 weeks" row does not bring in salaried people).

Save.

## 4.4 Check

- Exactly two dashboards, named `Attendance and overtime anomalies` and `Retention and turnover risk`.
- The first holds `overtime_tile`, `late_tile`, `missing_tile`, `budget_tile`, `absence_tile`, `absence_sparkline`, `overtime_by_month_site`, `overtime_heatmap`, `missing_clock_outs_by_week_site` and `data_as_of`.
- The second holds `headcount_tile`, `turnover_tile`, `exits_tile`, `hires_tile`, `turnover_by_month_site`, `risk_matrix`, `turnover_by_manager` and `data_as_of`.
- Each shows the four controls and has the three actions above, and no others. Delete any action Tableau generated itself (named with "generated") in the **Actions** dialog.

## Tell the lead

"Part 4 done: both dashboards saved, three actions each." From now on, the lead's `make tableau-check` should pass all 14 checks.
