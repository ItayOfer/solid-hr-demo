# Part 3: the 17 worksheets

You build each worksheet of `tableau/workbook.yml`, one by one: 9 KPI tiles, 6 charts, the weekly absence chart and `data_as_of`. First come the moves you will repeat (3.1), then the two dashboard filters (3.2), then each worksheet.

Help pages this part follows (help.tableau.com): "Use Context Filters", "Apply Filters to Multiple Worksheets", "Color Palettes and Effects" (custom colours on the web), "Reference Lines, Bands, Distributions, and Boxes" (event markers), "Custom Date Formats" (the section for Tableau Cloud and Tableau Server), "Format Numbers and Null Values" (the section "For Tableau Server or Tableau Cloud"), "Sort Data in a Visualization", "Shelves and Cards Reference", "Web Authoring and Tableau Desktop Feature Comparison".

## 3.1 Moves you will repeat

**A. New worksheet with a name.** Click the **New Worksheet** icon in the tab bar at the bottom. Double-click the new tab (or right-click it and choose **Rename**), type the worksheet name exactly, and press Enter.

**B. Mark type.** On the **Marks** card, open the drop-down that says **Automatic** and pick the type named (**Text**, **Line**, **Square** or **Bar**).

**C. A date-range filter.** Drag the helper named (for example `date range (month)`) from the **Data** pane onto the **Filters** shelf. In the dialog, tick **True** only, and click **OK**. These helpers are True or False for each row; only True keeps the row in range.

**D. A chart filter on a value list.** Drag the field named onto the **Filters** shelf. On the **General** tab, tick only the values named, and click **OK**.

**E. Context.** On the **Filters** shelf, open the drop-down of the filter and click **Add to Context**. The pill turns grey and moves to the top of the shelf ("Use Context Filters").

**F. Number format.** Open the drop-down of the measure's pill where it sits in the view (on **Text**, **Label**, **Color**, **Rows** or **Columns**) and click **Format Number** ("Format Numbers and Null Values", for Tableau Cloud). Then:
- `percent_2`: **Percentage**, **Decimal places** `2`;
- `number_2`: **Number (Custom)**, **Decimal places** `2`;
- `number_0`: **Number (Custom)**, **Decimal places** `0`, with thousands separators.

**G. Exact date on a continuous axis.** Drag the date field onto **Columns**. The pill reads `YEAR(...)`. Open its drop-down and click **Exact Date**. Open the drop-down again and click **Continuous**. The pill turns green and reads the field's name.

**H. Title.** A chart's title names its metric, and "by <dimension>" when the chart splits by it, so it stays true whatever the filters show. Double-click the worksheet's title above the view (if no title shows, use the **Worksheet** menu, then **Show Title**). In the editor, replace `<Sheet Name>` with the title given, exactly. One look for every title (`tableau/layout.yml`, `look:`):
- a chart's title: bold, size 11; if it doesn't fit on one line, let it wrap to a second line, never shorten it;
- a subtitle, where one is given: press Enter after the title and type it on a second line, regular, size 9, grey (`#555555`);
- a tile's title: regular, size 10, grey (`#555555`).

Click **OK**.

**I. Tooltip.** On the **Marks** card, click **Tooltip**. Keep the lines Tableau wrote. Click at the end of the last line, press Enter twice, and paste the tooltip text given for the worksheet's field (table in 3.3). Click **OK**. These worksheets add one more sentence, on whom they cover: `overtime_tile` and `risk_matrix` "Hourly staff only."; `overtime_by_month_site` and `overtime_heatmap` "Hourly staff at North and South."; `late_tile` and `missing_tile` "Head office does not clock in."; `absence_tile` and `absence_sparkline` "Head office is not counted."; `headcount_tile` "At the end of the date range."; `missing_clock_outs_by_week_site` "North, South and customer support clock in."

**J. An event marker.** Follow "Reference Lines, Bands, Distributions, and Boxes".
1. Click the **Analytics** tab at the top of the left pane.
2. Drag **Reference Line** into the view and drop it on **Table**.
3. In the dialog, keep **Line** selected. Under **Value**, pick the date field that is on **Columns** in the first list and **Constant** in the second, then set the date given. Pick it from the calendar if the box offers one. If you type it, check the date the box shows afterwards: your browser's locale may read `7/1/2024` as 7 January.
4. If the **Constant** box takes no date (it accepts only a number, or shows no date), stop here and tell the lead, with a screenshot of the dialog. Don't use a parameter or another field instead.
5. **Label:** **Custom**, and type the short label given. It is short so that close markers don't overlap each other or the lines. Then format the line (**Format** in its drop-down) and set the label's vertical position to the one given (top, middle or bottom), where no line runs.
6. **Tooltip:** **Custom**, and type the event's full title given (its title in `spec/scenario.yml`). Show the line only (no confidence interval). Click **OK**.
7. Click the **Data** tab to go back to the fields.

**M. Axis titles and ticks.** Double-click an axis to edit it.
- **Title:** set it to the axis title given (on the **Axis Titles** tab or in the title box). Never leave a raw field name such as `month_start_date`.
- **Tick marks** of a date axis: **Fixed**, starting at `1/1/2023`, every 6 months for a month chart and every 12 months for a week chart. Pick the date from the calendar.
- **Tick numbers** of the value axis drop the decimals: right-click the axis, **Format**, **Numbers**, and choose **Percentage** with **0** decimal places ("0%", "2%") for a rate, or **Number (Custom)** with **0** decimal places ("0", "5", "10") for hours. The pill's own format (move F) keeps 2 decimals for tooltips. If the browser offers no axis format, stop and tell the lead.

**N. The neutral colour.** A chart with one series (no site on **Color**) never borrows a site's colour. On the **Marks** card, click **Color**, then **More Colors**, and enter `#6B7280`.

**L. Date format.** Follow "Custom Date Formats", section "Format a date field in a view (Tableau Cloud and Tableau Server)". Right-click the date pill in the view (or open its drop-down) and click **Format Date**. Choose **Custom** and type the format given:
- `d MMMM yyyy` shows a day as `30 November 2026`;
- `MMMM yyyy` shows a month as `November 2026`;
- `MMM yyyy` shows a month as `Nov 2026` (the month field's display format on the dashboards, `look.month_format`).

The page lists the symbols: `d` is the day without a leading zero, `MMMM` the full month name, and `yyyy` the 4-digit year. If **Format Date** offers no **Custom** box, pick the listed format closest to the example and tell the lead which one you picked.

**K. Site colours.** The first time `site_id` lands on **Color**, set the palette's four colours once; every chart coloured by `site_id` then uses them. Follow "Color Palettes and Effects" and "Web Authoring and Tableau Desktop Feature Comparison" (custom colours by hex code on the web):
1. Click the drop-down at the top right of the colour legend. In the browser, the **Edit Colors** dialog opens.
2. Click a site under **Select Data Item**, then enter its hex code in the custom colour box:

| Site | Hex |
| --- | --- |
| `head_office` | `#0072B2` |
| `north` | `#009E73` |
| `south` | `#D55E00` |
| `support` | `#CC79A7` |

3. Close the dialog. If a site is not listed yet (a chart filter keeps it off the view), set it on `turnover_by_month_site`, where all four sites show.

## 3.2 The site and department filters, once for all worksheets

These become the dashboards' **Site** and **Department** controls (decision 5). Do this on the first worksheet, before anything else; Tableau then adds both filters to every worksheet you create afterwards ("Apply Filters to Multiple Worksheets").

1. Rename **Sheet 1** to `overtime_tile` (move A).
2. Under `MART_DIM_DEPARTMENT` in the **Data** pane, drag `site_id` onto the **Filters** shelf. In the dialog, keep every value ticked (**All**) and click **OK**.
3. Open the drop-down of the `site_id` filter, click **Apply to Worksheets**, then **All Using This Data Source**.
4. Do the same with `department_id` (also under `MART_DIM_DEPARTMENT`).

Use the root's `site_id` and `department_id` here, never `site_id (mart_fct_employee_month)` or the day fact's: those are only for the chart filters below.

## 3.3 Tooltip texts

Use move I with the text for the worksheet's field. Each holds the glossary name and the first sentence of its definition.

| Field shown | Tooltip text to paste |
| --- | --- |
| Average weekly overtime per hourly worker | `Average weekly overtime per hourly worker. The overtime hours an average hourly worker puts in each week they are employed.` |
| Late-arrival rate | `Late-arrival rate. The share of scheduled shifts where the person clocked in more than 5 minutes after the shift's start.` |
| Missing clock-out rate | `Missing clock-out rate. The share of clocked-in days where a clock-in has no matching clock-out, so the hours worked are unknown.` |
| Budget used | `Budget used. The share of the planned pay budget that departments actually spent on pay.` |
| Absence rate (weekly) | `Absence rate (weekly). The share of people on a roster who were absent from work for at least one day in a given week, for illness or other unplanned reasons.` |
| Headcount | `Headcount. The number of people employed on the last day of the month.` |
| Voluntary turnover rate (monthly) | `Voluntary turnover rate (monthly). Of the people we had in an average month, the share who resigned that month.` |
| Leavers | `Leavers. The number of people who left Parcelo in the period, whether they resigned or were let go.` |
| Hires | `Hires. The number of people who joined Parcelo in the period.` |
| data as of | `The last day of data in the marts, whatever the filters.` |

## 3.4 The nine KPI tiles

Every tile is built the same way:
1. Move A: a new worksheet with the tile's name (`overtime_tile` already exists from 3.2).
2. Move B: mark type **Text**.
3. Drag the field onto **Text** on the **Marks** card. The pill reads `AGG(<field>)`.
4. Move F: its format.
5. Move C: its date-range filter.
6. Move H: its title. Move I: its tooltip.
7. The number: click **Text** on the **Marks** card and set it to bold, size 20, aligned left. The title stays small and grey (move H).

| Worksheet | Field on **Text** | Format | Date-range filter | Title |
| --- | --- | --- | --- | --- |
| `overtime_tile` | Average weekly overtime per hourly worker | `number_2` | `date range (month)` | Weekly overtime per hourly worker |
| `late_tile` | Late-arrival rate | `percent_2` | `date range (day)` | Late-arrival rate |
| `missing_tile` | Missing clock-out rate | `percent_2` | `date range (day)` | Missing clock-out rate |
| `budget_tile` | Budget used | `percent_2` | `date range (department month)` | Budget used |
| `absence_tile` | Absence rate (weekly) | `percent_2` | `date range (week)` | Absence rate (weekly) |
| `headcount_tile` | Headcount | `number_0` | `date range (month)`, **then move E: Add to Context** | Headcount |
| `turnover_tile` | Voluntary turnover rate (monthly) | `percent_2` | `date range (month)` | Voluntary turnover rate (monthly) |
| `exits_tile` | Leavers | `number_0` | `date range (month)` | Leavers |
| `hires_tile` | Hires | `number_0` | `date range (month)` | Hires |

`headcount_tile` is the only worksheet with a context filter. Without it, the headcount would take the last month of all history, not of the chosen range (decision 7).

Each tile's **Filters** shelf ends up with exactly three filters: `site_id`, `department_id` and its date-range helper.

## 3.5 The charts of "Attendance and overtime anomalies"

### `absence_sparkline`

The weekly absence trend, a full chart beside the main chart (a full chart instead of the in-tile sparkline; the worksheet keeps its name).
1. Move A: `absence_sparkline`. Move B: **Line**.
2. Move G with `week_start_date` (under `MART_DIM_DATE`), then move L on that pill: `d MMMM yyyy`.
3. Drag `Absence rate (weekly)` onto **Rows**. Move F: `percent_2`.
4. Move N: the line in the neutral grey `#6B7280` (one line for everyone the filters select, so no site colour).
5. Move C: `date range (week)`.
6. Move M: axis titles `Week` (bottom) and `Absence rate` (left); a yearly date tick; percentages without decimals.
7. Move H: `Absence rate (weekly)`, with the subtitle `Everyone in the selected sites and departments.` Move I.

### `overtime_by_month_site` (the main chart)

1. Move A: `overtime_by_month_site`. Move B: **Line**.
2. Move G with `month_start_date` (under `MART_FCT_EMPLOYEE_MONTH`; the bare name, no brackets), then move L on that pill: `MMM yyyy`.
3. Drag `Average weekly overtime per hourly worker` onto **Rows**. Move F: `number_2`. Move M: axis titles `Month` and `Hours per hourly worker`; a date tick every 6 months; hours without decimals.
4. Drag `site_id` (under `MART_DIM_DEPARTMENT`) onto **Color**. Move K: the site colours.
5. Move C: `date range (month)`.
6. Move D: `site_id (mart_fct_employee_month)`, ticking `north` and `south` only.
7. Move J twice:

| Date | Label | Tooltip | Label position |
| --- | --- | --- | --- |
| `7/1/2024` (1 July 2024) | `North planner` | `AI shift planner at North` | bottom |
| `6/2/2025` (2 June 2025) | `South planner` | `AI shift planner at South` | bottom |

8. Move H: `Average weekly overtime per hourly worker, by site`. Move I.

### `overtime_heatmap`

1. Move A: `overtime_heatmap`. Move B: **Square**.
2. Drag `site_id` (under `MART_DIM_DEPARTMENT`) onto **Rows**, then `department_id` (under `MART_DIM_DEPARTMENT`) onto **Rows**, to its right.
3. Drag `month_start_date` (under `MART_FCT_EMPLOYEE_MONTH`) onto **Columns**. Open its drop-down and, in the lower group of date options, click **Month** (the one shown as "May 2015"). Open the drop-down again and click **Discrete**. The pill turns blue and reads `MONTH(month_start_date)`.
4. Drag `Average weekly overtime per hourly worker` onto **Color**. Move F on that pill: `number_2`. Keep Tableau's sequential colour ramp (darker is more overtime). On the dashboard, title its colour legend `Hours`.
5. Move C: `date range (month)`.
6. Move D: `site_id (mart_fct_employee_month)`, ticking `north` and `south` only.
7. Move H: `Average weekly overtime per hourly worker, by department and month`, with the subtitle `Hourly workers only, North and South.` Move I.
8. Headers: right-click the month headers, **Rotate Label**, and set their font to size 7, so each month keeps its column; widen the `department_id` header until the names show in full (about 150 pixels); in the **Analysis** menu, **Table Layout**, untick **Show Field Labels for Rows** and **for Columns**.

`site_id` stays on **Rows** so that click action 3 can highlight a site here.

### `missing_clock_outs_by_week_site`

1. Move A: `missing_clock_outs_by_week_site`. Move B: **Line**.
2. Move G with `week_start_date` (under `MART_DIM_DATE`). It must be the exact date of the Monday, never Tableau's **Week** date part (whose week may start on Sunday). Then move L on that pill: `d MMMM yyyy`.
3. Drag `Missing clock-out rate` onto **Rows**. Move F: `percent_2`. Move M: axis titles `Week` and `Missing clock-out rate`; a yearly date tick; percentages without decimals.
4. Drag `site_id` (under `MART_DIM_DEPARTMENT`) onto **Color**. The site colours from move K apply; set `support` now if it was missing.
5. Move C: `date range (day)`.
6. Move D: `site_id (mart_fct_employee_day)`, ticking `north`, `south` and `support` only.
7. Move J once:

| Date | Label | Tooltip | Label position |
| --- | --- | --- | --- |
| `3/10/2025` (10 March 2025) | `South clocks replaced` | `South time clocks replaced` | middle |

8. Move H: `Missing clock-out rate, by site`. Move I.

### `data_as_of`

1. Move A: `data_as_of`. Move B: **Text**.
2. Drag `data as of` onto **Text**. The pill reads `YEAR(data as of)`. Open its drop-down and click **Exact Date**.
3. Move L on that pill: `d MMMM yyyy`. The view shows `30 November 2026`.
4. No filter of its own: leave only the `site_id` and `department_id` filters from 3.2 on the shelf.
5. Move H: `Data as of`. Move I with its text from 3.3.
6. Click **Text** on the **Marks** card and type `Data as of ` before the date, so the label reads "Data as of 30 November 2026" (size 9, grey, aligned right). On the dashboards this sheet shows no title: its label says it all.

## 3.6 The charts of "Retention and turnover risk"

### `turnover_by_month_site` (the main chart)

1. Move A: `turnover_by_month_site`. Move B: **Line**.
2. Move G with `month_start_date` (under `MART_FCT_EMPLOYEE_MONTH`), then move L on that pill: `MMM yyyy`.
3. Drag `Voluntary turnover rate (monthly)` onto **Rows**. Move F: `percent_2`. Move M: axis titles `Month` and `Voluntary turnover rate`; a date tick every 6 months; percentages without decimals.
4. Drag `site_id` (under `MART_DIM_DEPARTMENT`) onto **Color**. All four sites show: check their colours against move K and set any missing one.
5. Move C: `date range (month)`.
6. Move J three times:

| Date | Label | Tooltip | Label position |
| --- | --- | --- | --- |
| `7/1/2024` (1 July 2024) | `North planner` | `AI shift planner at North` | top |
| `1/6/2025` (6 January 2025) | `Support freeze` | `Support hiring freeze` | top |
| `6/2/2025` (2 June 2025) | `South planner` | `AI shift planner at South` | bottom |

7. Move H: `Voluntary turnover rate (monthly), by site`, with the subtitle `Resignations ÷ average headcount, per month. Markers: company events.` Move I.

### `risk_matrix`

A highlight table of hourly workers: overtime streak against promotion gap.
1. Move A: `risk_matrix`. Move B: **Square**.
2. Drag `overtime streak band` onto **Rows** and `promotion gap band` onto **Columns**. Their values sort as `0`, `1-5`, `6+` and `0-11`, `12-23`, `24+`.
3. Drag `pay_basis` (under `MART_FCT_EMPLOYEE_MONTH`) onto **Detail** on the **Marks** card.
4. Drag `Voluntary turnover rate (monthly)` onto **Color**, and again onto **Label**. Move F on both pills: `percent_2`. Click **Label** on the **Marks** card and set the alignment to the centre, both horizontally and vertically, so each rate sits in the middle of its cell. On the dashboard, title its colour legend `Turnover`.
5. Move C: `date range (month)`.
6. Move D: `pay_basis`, ticking `hourly` only.
7. Move H: `Voluntary turnover rate (monthly), by overtime streak and promotion gap` (it wraps to two lines), with the subtitle `Hourly workers. Rows: weeks in a row with overtime. Columns: months since the last promotion (or hire). Each cell: monthly resignation rate.` Move I.
8. In the **Analysis** menu, **Table Layout**, untick **Show Field Labels for Rows** and **for Columns**: the subtitle says what the rows and columns are. Narrow the row header to about 60 pixels.

### `turnover_by_manager`

1. Move A: `turnover_by_manager`. Move B: **Bar**.
2. Drag `manager_employee_id` (under `MART_FCT_EMPLOYEE_MONTH`) onto **Rows**. It must be a blue (discrete dimension) pill; if it is green, open its drop-down and click **Dimension**, then **Discrete**.
3. Drag `Voluntary turnover rate (monthly)` onto **Columns**. Move F: `percent_2`. Move M: axis title `Voluntary turnover rate`; percentages without decimals.
4. Move N: the bars in the neutral grey `#6B7280` (one series, so no site colour).
5. Sort: open the drop-down of `manager_employee_id` on **Rows** and click **Sort**. **Sort By:** **Field**. **Sort Order:** **Descending**. **Field Name:** `Voluntary turnover rate (monthly)`. Close the dialog ("Sort Data in a Visualization"). No Top-N filter: every qualifying manager shows.
6. Move C: `date range (month)`.
7. Drag `min_team_size` onto the **Filters** shelf. In the dialog, tick **True** only and click **OK**. It is the only worksheet with this filter.
8. Move H: `Voluntary turnover rate (monthly), by manager`, with the subtitle `Monthly resignation rate per manager id. Teams averaging 10+ people.` Move I. Untick **Show Field Labels for Rows** (**Analysis**, **Table Layout**). All managers show, highest first: on the dashboard the bars fit the width and scroll down.

## 3.7 Check

- 17 worksheet tabs, named exactly: `overtime_tile`, `late_tile`, `missing_tile`, `budget_tile`, `absence_tile`, `absence_sparkline`, `overtime_by_month_site`, `overtime_heatmap`, `missing_clock_outs_by_week_site`, `data_as_of`, `headcount_tile`, `turnover_tile`, `exits_tile`, `hires_tile`, `turnover_by_month_site`, `risk_matrix`, `turnover_by_manager`.
- Every worksheet's **Filters** shelf holds `site_id`, `department_id`, and the filters this part named for it, nothing more.
- Save.

## Tell the lead

"Part 3 done: 17 worksheets saved." The lead's `make tableau-check` should now also pass `colours` and `tooltips`. The lead reads the worksheet half of `filters` and names anything that differs. `filters`, `dashboards`, `worksheets` and `actions` can pass only after part 4.
