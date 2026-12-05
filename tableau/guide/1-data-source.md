# Part 1: the data source "Parcelo HR marts"

You build one published data source, stored as an extract: five marts from `TEST_SANDBOX.ASSIGNMENT_ITAY`, related in a tree, with every field renamed to its mart column name and every unused field hidden. This is ADR-014 and the `data_source` block of `tableau/workbook.yml`.

Help pages this part follows (help.tableau.com):
- "Creators: Connect to Data on the Web" and "Snowflake" (the connection);
- "Relate Your Data" (the relationships);
- "Edit a Published Data Source" (a new published data source in the browser, its Scratchpad, renaming fields, Publish);
- "Web Authoring and Tableau Desktop Feature Comparison" (hide, rename, convert to dimension on the web);
- "Create Extracts on the Web" (Live to Extract; hidden fields stay out of the extract);
- "Publish a Data Source on the Web" (only for the fallback route in step 1.3).

## 1.1 Create the project

1. Sign in to Tableau Cloud.
2. In the left menu, click **Explore**.
3. Click **New**, then **Project**.
4. **Name:** `Parcelo HR`. Leave **Description** empty. Click **Create**.
5. Click the new project **Parcelo HR** to open it. Everything from now on is saved inside it.

## 1.2 Start a new published data source and connect to Snowflake

1. Inside the project **Parcelo HR**, click **New**, then **Published Data Source**. The **Connect to Data** dialog opens.
2. Click the **Connectors** tab, then **Snowflake**.
3. Fill in the **General** tab with the same values you used for the Snowflake connection at P0 (G0 hand check 1, ADR-005). If Tableau offers your saved Snowflake credential, pick it; otherwise type them:
   - **Server:** your Snowflake server address.
   - **Role** and **Warehouse:** your assignment role and warehouse.
   - **Authentication:** `Username and Password`.
   - **Username:** your Snowflake user.
   - **Password:** your Snowflake programmatic access token. The "Snowflake" help page says: choose Username and Password and put the token in the Password field.
4. Click **Sign In**. The **Data Source** page opens.

Type these values only into Tableau's dialog, never into a file or a chat.

## 1.3 If **New** has no **Published Data Source**

Use this route only if step 1.2.1 shows no **Published Data Source**:

1. Click **New**, then **Workbook**. This workbook is temporary: it only carries the data source until it is published.
2. Do steps 1.2.2 to 1.2.4, then parts 1.4 to 1.7 inside it. Where part 1.5 says **Scratchpad**, use the worksheet tab **Sheet 1** of the temporary workbook.
3. Do the checkpoint in part 1.8, exactly as written.
4. From part 1.9, do steps 1 to 3 (the extract). Then, instead of steps 4 to 7: click the tab **Sheet 1**. In the **Data** pane, open the drop-down of the data source and click **Save as Published Data Source** ("Publish a Data Source on the Web"). Name it `Parcelo HR marts`, in the project `Parcelo HR`. If Tableau asks how to authenticate to Snowflake, embed the credentials (step 6 of part 1.9). That help page says the data model can't be edited after this.
5. Close the temporary workbook **without saving it**. Never save it in `Parcelo HR`: the project must hold exactly one workbook, `Parcelo HR dashboards`, which part 2 creates.
6. Go on with part 1.10.

## 1.4 Add the five tables and their four relationships

The order matters: it decides which field keeps the bare name. Follow "Relate Your Data".

1. In the left pane, set **Warehouse** to your warehouse, **Database** to `TEST_SANDBOX` and **Schema** to `ASSIGNMENT_ITAY`. The tables of the schema are listed below.
2. Drag `MART_DIM_DEPARTMENT` onto the canvas. It is the root (the base table).
3. Drag `MART_FCT_EMPLOYEE_MONTH` onto the canvas and drop it when the line ("noodle") from `MART_DIM_DEPARTMENT` appears. The relationship settings open below the canvas. Set the field pair to `DEPARTMENT_ID` (left, `MART_DIM_DEPARTMENT`) `=` `DEPARTMENT_ID` (right, `MART_FCT_EMPLOYEE_MONTH`). To change a field, click the pair and pick from the list below it. Close the settings. Leave **Performance Options** as they are.
4. Drag `MART_FCT_EMPLOYEE_DAY` and drop it on the line from `MART_DIM_DEPARTMENT`. Pair: `DEPARTMENT_ID` `=` `DEPARTMENT_ID`.
5. Drag `MART_FCT_DEPARTMENT_MONTH` and drop it on the line from `MART_DIM_DEPARTMENT`. Pair: `DEPARTMENT_ID` `=` `DEPARTMENT_ID`.
6. Drag `MART_DIM_DATE` and drop it on the line from **`MART_FCT_EMPLOYEE_DAY`** (not from the root). Pair: `WORK_DATE` (`MART_FCT_EMPLOYEE_DAY`) `=` `CALENDAR_DATE` (`MART_DIM_DATE`).
7. Check the canvas: `MART_DIM_DEPARTMENT` on the left with three lines to the three facts, and `MART_DIM_DATE` hanging off `MART_FCT_EMPLOYEE_DAY`. Nothing else. Click each line once to confirm its field pair.

Don't add `MART_DIM_SITE` or any other table, and don't add a data source filter.

## 1.5 Open the Scratchpad

1. At the bottom of the page, click the **Scratchpad** sheet tab. The **Data** pane on the left lists the fields, grouped under each table's name.
2. In the steps below, "the drop-down of a field" is the arrow on the right of the field when you hover over it (or right-click the field). Its menu has **Rename**, **Hide** and **Convert to Dimension** ("Web Authoring and Tableau Desktop Feature Comparison": duplicate, hide, or rename fields; convert measures to dimensions).

Tableau may show a column in upper case (`DEPARTMENT_ID`) or prettified (`Department Id`), and a repeated name with its table in brackets after it (`Department Id (Mart Fct Employee Month)`). Find it under its table's name in the **Data** pane.

## 1.6 Rename the 32 fields you keep

For each row: open the drop-down of the field under that table, click **Rename**, type the new name exactly (lower case, brackets and spaces as shown), and press Enter.

**Under `MART_DIM_DEPARTMENT`**

| Column | New name |
| --- | --- |
| `DEPARTMENT_ID` | `department_id` |
| `SITE_ID` | `site_id` |

**Under `MART_FCT_EMPLOYEE_MONTH`**

| Column | New name |
| --- | --- |
| `MONTH_START_DATE` | `month_start_date` |
| `SITE_ID` | `site_id (mart_fct_employee_month)` |
| `DEPARTMENT_ID` | `department_id (mart_fct_employee_month)` |
| `MANAGER_EMPLOYEE_ID` | `manager_employee_id` |
| `PAY_BASIS` | `pay_basis` |
| `EMPLOYED_DAYS` | `employed_days` |
| `IS_ACTIVE_AT_MONTH_START` | `is_active_at_month_start` |
| `IS_ACTIVE_AT_MONTH_END` | `is_active_at_month_end` |
| `IS_HIRED_THIS_MONTH` | `is_hired_this_month` |
| `IS_EXITED_THIS_MONTH` | `is_exited_this_month` |
| `IS_VOLUNTARY_EXIT` | `is_voluntary_exit` |
| `MONTHS_SINCE_LAST_PROMOTION` | `months_since_last_promotion` |
| `CURRENT_OVERTIME_STREAK_WEEKS` | `current_overtime_streak_weeks` |
| `OVERTIME_HOURS` | `overtime_hours` |

**Under `MART_FCT_EMPLOYEE_DAY`**

| Column | New name |
| --- | --- |
| `EMPLOYEE_ID` | `employee_id (mart_fct_employee_day)` |
| `WORK_DATE` | `work_date` |
| `SITE_ID` | `site_id (mart_fct_employee_day)` |
| `DEPARTMENT_ID` | `department_id (mart_fct_employee_day)` |
| `IS_SCHEDULED` | `is_scheduled` |
| `PUNCH_COUNT` | `punch_count` |
| `IS_LATE_ARRIVAL` | `is_late_arrival` |
| `IS_MISSING_CLOCK_OUT` | `is_missing_clock_out` |
| `IS_ON_LEAVE` | `is_on_leave` |
| `LEAVE_TYPE_ID` | `leave_type_id` |

**Under `MART_FCT_DEPARTMENT_MONTH`**

| Column | New name |
| --- | --- |
| `DEPARTMENT_ID` | `department_id (mart_fct_department_month)` |
| `MONTH_START_DATE` | `month_start_date (mart_fct_department_month)` |
| `BUDGET_USD` | `budget_usd` |
| `PAY_COST_USD` | `pay_cost_usd (mart_fct_department_month)` |

**Under `MART_DIM_DATE`**

| Column | New name |
| --- | --- |
| `CALENDAR_DATE` | `calendar_date` |
| `WEEK_START_DATE` | `week_start_date` |

Then make the two id fields dimensions. A field's icon colour tells you: blue is a dimension, green is a measure.
- If `manager_employee_id` is green, open its drop-down and click **Convert to Dimension**. If its drop-down offers **Convert to Discrete**, click that too.
- Do the same for `employee_id (mart_fct_employee_day)`.

## 1.7 Hide every other field

Hidden fields stay out of the extract ("Create Extracts on the Web": any fields you hide first are excluded). For each field below, open its drop-down and click **Hide**. Hide these and only these; the 32 renamed fields above stay visible.

| Table | Hide |
| --- | --- |
| `MART_DIM_DEPARTMENT` | `DEPARTMENT_NAME`, `PARENT_DEPARTMENT_ID`, `PARENT_DEPARTMENT_NAME` |
| `MART_FCT_EMPLOYEE_MONTH` | `EMPLOYEE_ID`, `JOB_ID`, `JOB_LEVEL`, `EXIT_REASON`, `IS_PROMOTED_THIS_MONTH`, `TENURE_MONTHS`, `LONGEST_OVERTIME_STREAK_WEEKS`, `SCHEDULED_SHIFT_DAYS`, `SCHEDULED_HOURS`, `WORKED_HOURS`, `SICK_LEAVE_DAYS`, `VACATION_LEAVE_DAYS`, `UNPAID_LEAVE_DAYS`, `ANNUALIZED_PAY_USD`, `PAY_COST_USD` |
| `MART_FCT_EMPLOYEE_DAY` | `JOB_ID`, `MANAGER_EMPLOYEE_ID`, `PAY_BASIS`, `SHIFT_PLANNING_METHOD`, `SCHEDULED_START_TIME`, `SCHEDULED_END_TIME`, `SCHEDULED_HOURS`, `FIRST_CLOCK_IN_TIME`, `LAST_CLOCK_OUT_TIME`, `WORKED_HOURS`, `OVERTIME_HOURS`, `LATE_MINUTES`, `IS_DOUBLE_PUNCH` |
| `MART_FCT_DEPARTMENT_MONTH` | `SITE_ID`, `BUDGETED_HEADCOUNT`, `BUDGET_VARIANCE_USD`, `HEADCOUNT_AT_MONTH_START`, `HEADCOUNT_AT_MONTH_END`, `HIRE_COUNT`, `EXIT_COUNT`, `VOLUNTARY_EXIT_COUNT`, `OVERTIME_HOURS` |
| `MART_DIM_DATE` | `MONTH_START_DATE`, `CALENDAR_YEAR`, `DAY_OF_WEEK_NUMBER`, `DAY_NAME`, `IS_WEEKEND`, `IS_PUBLIC_HOLIDAY`, `HOLIDAY_NAME` |

Tableau also adds one count field per table (named like `MART_FCT_EMPLOYEE_DAY (Count)`) and **Measure Names** and **Measure Values**. They are not columns of the marts: leave them as they are.

Check: the **Data** pane now shows exactly 32 mart fields: 2, 14, 10, 4 and 2 under the five tables. `ANNUALIZED_PAY_USD` and `PAY_COST_USD` of the employee-month table are pay data: they must be hidden.

## 1.8 Stop: the lead checks part 1 before you publish

The guide embeds your Snowflake credentials when you publish (part 1.9), so the extract can be refreshed. "Edit a Published Data Source" says a published data source with an embedded password can't be edited in the browser. Whatever is wrong after publishing can't be fixed in place, so part 1 is checked here, before you publish.

1. Take these screenshots and send them to the lead:
   - the **Data Source** page: the canvas with the five tables and four relationships. Also click each of the four lines and take one screenshot of its field pair;
   - the **Data** pane of the Scratchpad (or **Sheet 1** on the fallback route), with each of the five tables open, showing the renamed fields. Scroll if a table doesn't fit.
2. Count the fields under each table and send the counts too. They must be:

| Table | Visible (renamed) | Hidden |
| --- | --- | --- |
| `MART_DIM_DEPARTMENT` | 2 | 3 |
| `MART_FCT_EMPLOYEE_MONTH` | 14 | 15 |
| `MART_FCT_EMPLOYEE_DAY` | 10 | 13 |
| `MART_FCT_DEPARTMENT_MONTH` | 4 | 9 |
| `MART_DIM_DATE` | 2 | 7 |
| All five | 32 | 47 |

   To count the hidden fields, open the drop-down at the top right of the **Data** pane and click **Show Hidden Fields**: they appear greyed. Click it again to hide them before you go on.
3. Wait for the lead's go. The lead checks the screenshots and counts against `tableau/workbook.yml` before you click **Publish**.

## 1.9 Make it an extract and publish it

1. Click the **Data Source** tab at the bottom left.
2. In the top-right corner, change the connection from **Live** to **Extract** ("Create Extracts on the Web").
3. If Tableau shows extract settings, keep the defaults: **Logical Tables**, no filters, no aggregation, **All rows**. If it shows a **Create Extract** button, click it, and choose **Notify Me When Complete** if the dialog offers it.
4. Click **Publish As** (top right; or **File**, then **Publish As**).
5. **Name:** `Parcelo HR marts`. **Location:** the project `Parcelo HR`.
6. If Tableau asks how to authenticate to Snowflake, embed the credentials (**Embedded password**), so the extract can be refreshed later.
7. Click **Publish**.

## 1.10 Confirm the extract finished

1. Click **Explore**, open **Parcelo HR**, then **Parcelo HR marts**.
2. The data source page shows it as an extract, with the Snowflake connection and a last-refresh time. If it says the extract is still being created, wait and reload the page.
3. If anything failed, take a screenshot of the message and send it to the lead.

## If a part 1 problem is found later

The published data source can't be edited in the browser, so don't try to patch it. Tell the lead first:
- If no workbook connects to it yet (before part 2), the fix is to delete `Parcelo HR marts` (on its page, the **Actions** menu (**...**), then **Delete**) and redo part 1 from 1.2.
- If `Parcelo HR dashboards` already connects to it, the lead decides the route before anything is deleted.

## Tell the lead

"Part 1 done: Parcelo HR marts published as an extract in Parcelo HR, extract finished at (time)." The lead then runs `make tableau-check` and reads only `extract`, `refreshed`, `hidden-fields` and `model`. The others can't pass yet: no workbook exists, so `project` and the workbook checks fail until later parts.
