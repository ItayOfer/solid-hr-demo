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
