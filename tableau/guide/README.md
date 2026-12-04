# Build guide: Parcelo's two dashboards in Tableau Cloud

This guide takes you, click by click, from an empty Tableau Cloud site to the two dashboards in `tableau/sketches/`. You work only in the browser editor (no Tableau Desktop). Everything you build is written down in `tableau/workbook.yml`; this guide is the same content as steps.

## The order of work

Do the parts in order. Each part ends with "Tell the lead": send that message, so the lead can run `make tableau-check` on what you saved and tell you exactly what differs before you go on.

| Part | Link | What you build | About |
| --- | --- | --- | --- |
| 1 | [The data source](1-data-source.md) | The project, the Snowflake connection, five tables and four relationships, renamed and hidden fields, the extract, published as "Parcelo HR marts" | 45 min |
| 2 | [The fields](2-fields.md) | A new workbook on the published data source, the two parameters and the 17 calculated fields | 30 min |
| 3 | [The worksheets](3-worksheets.md) | The 17 worksheets, one by one: shelves, filters, colours, tooltips, titles, event markers | 90 min |
| 4 | [The dashboards](4-dashboards.md) | Both dashboards: size, layout, title, headline, controls, the three actions each | 60 min |
| 5 | [Publish and check](5-publish-and-check.md) | Save, hide the sheet tabs, open each dashboard, and compare every tile with the reference values | 20 min |

## The names you will use

| What | Name |
| --- | --- |
| Project | `Parcelo HR` |
| Published data source (extract) | `Parcelo HR marts` |
| Workbook | `Parcelo HR dashboards` |
| Dashboards | `Attendance and overtime anomalies`, `Retention and turnover risk` |
| Parameters | `date_from` (shown as "From month"), `date_to` (shown as "To month") |

## How to read the steps

- **Bold** words are what you see on screen: a menu, a button, a tab or a box. `Code` is what you type or pick, exactly.
- "The drop-down of a field" means the small arrow that appears on the right of the field when you hover over it in the **Data** pane or on a shelf. Right-clicking the field opens the same menu.
- Field names follow one rule (decision 2 of `docs/phases/P4.md`): every field you can see carries its mart column name in lower case. When the same column name is in more than one table, the first table in this order keeps the bare name and the later ones get the table in brackets, such as `site_id (mart_fct_employee_day)`: `mart_dim_department`, `mart_fct_employee_month`, `mart_fct_employee_day`, `mart_fct_department_month`, `mart_dim_date`.
- Paste formulas from `2-fields.md` exactly, line by line. `make tableau-check` compares them with `workbook.yml`.
- Where the browser editor works differently from Tableau Desktop, the step follows Tableau Cloud's own help page and names it. Help pages live at help.tableau.com; search for the page title.
- If a screen does not match a step, stop, take a screenshot, and send it to the lead. Don't work around it.

## Rules that keep the numbers exact

- **Never hide a worksheet** (no **Hide Sheet**). Every worksheet must stay a published view: the checks read their numbers through Tableau's REST API.
- **No other filters** than the ones a step names. Filters that click actions create don't count.
- **No aliases** on any field.
- **Don't type your Snowflake or Tableau sign-in details into any file or chat.** You type them only into Tableau's own dialogs.
