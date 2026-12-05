# Dashboard sketches

Two dashboards, one question each. Format: `spec/README.md`. Checked by `tests/spec/test_sketches.py`.

| File | What it is |
|---|---|
| `attendance_anomalies.yml` / `.svg` | Where and when do hours, overtime and clock-in behaviour look abnormal? A timeline, a heatmap and a compact clock-out chart. |
| `retention_risk.yml` / `.svg` | Who is leaving, from where, and what predicts it? A trend, a risk matrix and the top managers. |
| `palette.yml` | One colour per site, used on every chart in both dashboards |

- Every tile and chart uses a metric id from `spec/glossary.yml`. Nothing else.
- The G4 wireframes (`tableau/sketches/*.svg`) show the design as approved at G4; the current look is `tableau/layout/*.svg`, drawn from `tableau/layout.yml`.
- The wireframes show layout only; the YAML carries the metrics, dimensions, filters and click actions. Numbered badges on a wireframe mark the click actions, in the order the YAML lists them.
- The lines, bars and shades are made up to show where the story should appear.
- Headcount is a tile on the retention dashboard; department budget used is a tile on the attendance dashboard.

## Notes for the P4 build

- The attendance dashboard draws on three facts (day, month, department-month) under one set of filters, so the extract needs shared dimensions or per-sheet filter mapping.
- Weekly measures grouped by month use the month of the week's Monday (`mart_dim_date.week_start_date`).
- The weekly absence chart (worksheet `absence_sparkline`, a full chart beside the main chart since 5 December; it was an in-tile sparkline) is by week; the tile counts each week in the period that contains its Monday.
- Bands (overtime streak 0 / 1-5 / 6+ weeks, promotion gap 0-11 / 12-23 / 24+ months) are calculated fields on the mart columns named in the YAML. The matrix covers hourly workers only.
- `min_team_size` is measured on the whole team, before any band filter.
- Head office and support turnover is noisy month to month.
