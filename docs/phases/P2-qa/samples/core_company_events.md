# core_company_events

Dated company changes that explain movements in the data: the AI shift planner and support copilot rollouts, the new AI and Automation team, South's time-clock replacement.

Shown: every row (7). Columns in spec order. Contact details are the generator's fictional ones.

| company_event_id | event_date | site_id | event_kind | event_title | event_description |
| --- | --- | --- | --- | --- | --- |
| ai_team_formed | 2024-05-06 | head_office | team_formed | AI and Automation team formed | A new team at head office, staffed partly by transfers from support and operations. |
| north_planner_live | 2024-07-01 | north | ai_shift_planner | AI shift planner at North | North plans shifts with an AI planner instead of by hand. |
| south_clocks_replaced | 2025-03-10 | south | time_clock_replacement | South time clocks replaced | New time clocks at South drop some clock-outs for about six weeks. |
| south_planner_live | 2025-06-02 | south | ai_shift_planner | AI shift planner at South | South moves to the AI shift planner. |
| support_copilot_live | 2024-06-03 | support | support_copilot | Support copilot goes live | An AI assistant drafts replies for customer support agents. |
| support_hiring_freeze | 2025-01-06 | support | hiring_freeze | Support hiring freeze | Customer support stops hiring for 2025; the copilot absorbs growth in contacts. |
| support_hiring_resumed | 2026-01-05 | support | hiring_resumed | Support hiring resumes | Customer support hires again, only to replace leavers. |

```sql
select company_event_id, event_date, site_id, event_kind, event_title, event_description from (select company_event_id, event_date, site_id, event_kind, event_title, event_description from core_company_events order by md5(concat('p2-qa-sample:core_company_events:', concat_ws('|', cast(company_event_id as varchar)))), company_event_id limit 7) as picked order by company_event_id
```
