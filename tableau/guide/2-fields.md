# Part 2: the workbook, its parameters and its calculated fields

You start the workbook "Parcelo HR dashboards" on the published data source, add the two date parameters, and create the 17 calculated fields. They live in the workbook, not in the data source (ADR-014, accepted at the go).

Help pages this part follows (help.tableau.com): "Connect to Published Data Sources in Web Authoring", "Create Parameters", "Get Started with Calculations in Tableau".

## 2.1 Start the workbook on the published data source

1. Click **Explore** and open the project **Parcelo HR**.
2. Click **New**, then **Workbook**. The **Connect to Data** dialog opens.
3. Click the **On this site** tab, click **Parcelo HR marts**, then **Connect**.
4. A worksheet **Sheet 1** opens, with **Parcelo HR marts** at the top of the **Data** pane and its 32 fields grouped under the five tables.
5. Save now, so nothing is lost: **File**, then **Save As**. **Name:** `Parcelo HR dashboards`. **Location:** the project `Parcelo HR`. Click **Save**. From now on, save with **File**, then **Save**, after every few steps.

## 2.2 The two parameters

Follow "Create Parameters". Do this twice, once per row of the table.

1. In the **Data** pane, click the drop-down arrow at the top right of the pane, then **Create Parameter**.
2. Fill in the dialog:

| Box | `date_from` | `date_to` |
| --- | --- | --- |
| **Name** | `date_from` | `date_to` |
| **Data type** | `Date` | `Date` |
| **Current value** | `1/1/2023` | `11/1/2026` |
| **Value when workbook opens** | **Current value** | **Current value** |
| **Allowable values** | **Range** | **Range** |
| **Minimum** | `1/1/2023` | `1/1/2023` |
| **Maximum** | `11/1/2026` | `11/1/2026` |
| **Step size** | `1` `Months` | `1` `Months` |

3. Click **OK**. The parameter appears under **Parameters** at the bottom of the **Data** pane.

The dates mean 1 January 2023 and 1 November 2026, the first and last months of data. The table writes them month/day/year, but Tableau reads typed dates in your browser's locale, which may read `11/1/2026` as 11 January. So pick each date from the calendar if the box offers one. If you type it, check the date the box shows afterwards: it must be 1 January 2023 or 1 November 2026. The same applies to every date you enter in this guide.

The "Create Parameters" page says the parameter's display format can be set only in Tableau Desktop. The generated workbook sets it to `mmm yyyy`, so its controls read "Jan 2023"; built by hand in the browser, the controls show full dates such as 1/1/2023 instead, and that is expected. The titles "From month" and "To month" are set on the dashboards (part 4).

## 2.3 The calculated fields

For each field below:

1. In the **Data** pane, click the drop-down arrow at the top right of the pane, then **Create Calculated Field**.
2. In the name box at the top of the editor, type the caption exactly as given (capitals, spaces and brackets included).
3. Click in the formula box, delete anything in it, and paste the formula from the code block exactly, line for line. The first line is a comment that says what the field is; keep it.
4. Check that the editor says the calculation is valid, then click **OK** (or **Apply**, then **OK**).

Create them in this order: some helpers are needed in part 3, and nothing refers to a field created after it. The format named in brackets after each caption is applied on each worksheet in part 3, because the browser sets number formats in the view.

### The nine glossary metrics

Each is one metric of `spec/glossary.yml`, captioned with its glossary name. They read only mart columns.

**Headcount** (format: whole number). The range's last month is taken across all sites and departments, because `date range (month)` is a context filter on `headcount_tile` (decision 7).

```
// glossary: headcount
SUM(IF [month_start_date] = {FIXED : MAX([month_start_date])} AND [is_active_at_month_end] THEN 1 ELSE 0 END)
```

**Hires** (format: whole number)

```
// glossary: hires
SUM(IF [is_hired_this_month] THEN 1 ELSE 0 END)
```

**Leavers** (format: whole number)

```
// glossary: exits
SUM(IF [is_exited_this_month] THEN 1 ELSE 0 END)
```

**Voluntary turnover rate (monthly)** (format: percentage, 2 decimals). One ratio over the whole period: resignations over the sum of the months' average headcount.

```
// glossary: voluntary_turnover_rate
SUM(IF [is_voluntary_exit] THEN 1 ELSE 0 END)
/ ((SUM(IF [is_active_at_month_start] THEN 1 ELSE 0 END) + SUM(IF [is_active_at_month_end] THEN 1 ELSE 0 END)) / 2)
```

**Average weekly overtime per hourly worker** (format: number, 2 decimals). Hourly workers only, always.

```
// glossary: avg_weekly_overtime_hours
SUM(IF [pay_basis] = "hourly" THEN [overtime_hours] END)
/ (SUM(IF [pay_basis] = "hourly" THEN [employed_days] END) / 7)
```

**Late-arrival rate** (format: percentage, 2 decimals)

```
// glossary: late_arrival_rate
SUM(IF [is_late_arrival] THEN 1 ELSE 0 END)
/ SUM(IF [is_scheduled] AND [punch_count] > 0 THEN 1 ELSE 0 END)
```

**Missing clock-out rate** (format: percentage, 2 decimals)

```
// glossary: missing_clock_out_rate
SUM(IF [is_missing_clock_out] THEN 1 ELSE 0 END)
/ SUM(IF [punch_count] > 0 THEN 1 ELSE 0 END)
```

**Budget used** (format: percentage, 2 decimals). Only department-months that have a budget.

```
// glossary: budget_used_rate
SUM(IF NOT ISNULL([budget_usd]) THEN [pay_cost_usd (mart_fct_department_month)] END)
/ SUM([budget_usd])
```

**Absence rate (weekly)** (format: percentage, 2 decimals). Two steps: each person-week is 1 if it has any sick or unpaid day and 0 if not, counting only rostered sites (not head office) and only rows where the person was scheduled or on leave; then the average over the person-weeks. Weeks are `week_start_date`, the Monday.

```
// glossary: absence_rate_weekly
AVG({INCLUDE [employee_id (mart_fct_employee_day)], [week_start_date] :
MAX(IF ([is_scheduled] OR [is_on_leave]) AND [site_id (mart_fct_employee_day)] <> "head_office"
THEN (IF [leave_type_id] = "sick" OR [leave_type_id] = "unpaid" THEN 1 ELSE 0 END)
END)})
```

### The two bands of the risk matrix

**overtime streak band** (no number format)

```
// band: current_overtime_streak_weeks
IF [current_overtime_streak_weeks] = 0 THEN "0"
ELSEIF [current_overtime_streak_weeks] <= 5 THEN "1-5"
ELSE "6+"
END
```

**promotion gap band** (no number format)

```
// band: months_since_last_promotion
IF [months_since_last_promotion] <= 11 THEN "0-11"
ELSEIF [months_since_last_promotion] <= 23 THEN "12-23"
ELSE "24+"
END
```

### The date-range helpers

Each keeps the rows of one fact that fall in the range `date_from` to `date_to`, by the glossary's rule for its grain (decision 5). Every worksheet except `data_as_of` uses exactly one of them as a filter, set to True.

**date range (month)**: months whose start lies from `date_from` to `date_to`. For the employee-month fact.

```
// helper: date range
[month_start_date] >= [date_from] AND [month_start_date] <= [date_to]
```

**date range (day)**: days from `date_from` to the last day of `date_to`'s month. For the employee-day fact.

```
// helper: date range
[work_date] >= [date_from] AND [work_date] < DATE(DATEADD('month', 1, [date_to]))
```

**date range (week)**: weeks whose Monday lies from `date_from` to the last day of `date_to`'s month. For the weekly absence rate.

```
// helper: date range
[week_start_date] >= [date_from] AND [week_start_date] < DATE(DATEADD('month', 1, [date_to]))
```

**date range (department month)**: months whose start lies from `date_from` to `date_to`. For the department-month fact.

```
// helper: date range
[month_start_date (mart_fct_department_month)] >= [date_from] AND [month_start_date (mart_fct_department_month)] <= [date_to]
```

### The other two helpers

**min_team_size**: True for a manager whose whole team (direct reports at month end, at every site and in every department) averages at least 10 over the months on screen (decision 6). Used only on `turnover_by_manager`.

```
// helper: min_team_size
AVG({INCLUDE [month_start_date] : MAX({FIXED [manager_employee_id], [month_start_date] : SUM(IF [is_active_at_month_end] THEN 1 ELSE 0 END)})}) >= 10
```

**data as of**: the last day of data, 30 November 2026, whatever the filters (decision 8).

```
// helper: data as of
{FIXED : MAX([work_date])}
```

## 2.4 Check

The **Data** pane now shows the two parameters and these 17 calculated fields, each under the table it reads or in its own group: `Headcount`, `Hires`, `Leavers`, `Voluntary turnover rate (monthly)`, `Average weekly overtime per hourly worker`, `Late-arrival rate`, `Missing clock-out rate`, `Budget used`, `Absence rate (weekly)`, `overtime streak band`, `promotion gap band`, `date range (month)`, `date range (day)`, `date range (week)`, `date range (department month)`, `min_team_size`, `data as of`. None shows a red error mark. Save.

## Tell the lead

"Part 2 done: Parcelo HR dashboards saved in Parcelo HR with both parameters and 17 calculated fields." The lead's `make tableau-check` should now also pass `project` (one workbook and one data source), `data-source`, `parameters` and `calculated-fields`. The worksheet and dashboard checks can't pass yet.
