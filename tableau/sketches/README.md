# Dashboard sketches

Two dashboards, one question each. Format: `spec/README.md`. Checked by `tests/spec/test_sketches.py`.

| File | What it is |
|---|---|
| `attendance_anomalies.yml` / `.svg` | Where and when do hours, overtime and clock-in behaviour look abnormal? |
| `retention_risk.yml` / `.svg` | Who is leaving, from where, and what predicts it? |
| `palette.yml` | One colour per site, used on every chart in both dashboards |

- Every tile and chart uses a metric id from `spec/glossary.yml`. Nothing else.
- Headcount is a tile on the retention dashboard; department budget used is a tile on the attendance dashboard.
- Bands (overtime streak, time since promotion) are dimensions Tableau computes from the mart column named in the sketch.
- The wireframes show layout only. The lines and bars are made up to show where the story should appear.
- `event_ids` on a chart list the company events (`spec/scenario.yml`) it marks.
- The overtime-streak bands are 0 / 1-5 / 6+ weeks, matching the planted fact. Both band charts cover hourly workers only (`chart_filters`), because salaried staff log no overtime. The manager chart needs a team of at least 10 (`min_team_size`).
- The attendance dashboard's absence chart replaces "late arrivals by department" because absence shows the planted winter-sickness beat. Late arrivals stay as a tile. Itay can flip this at G4.

## Notes for the P4 build

- The attendance dashboard draws on three facts (day, month, department-month) under one set of filters, so the extract needs shared dimensions or per-sheet filter mapping.
- The promotion-rate tile is for the selected period.
- Head office and support turnover is noisy month to month.
- `min_team_size` is measured on the whole team, before any band filter.
- The absence tile and chart count each week in the period that contains its Monday.
