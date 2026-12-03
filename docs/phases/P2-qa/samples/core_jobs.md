# core_jobs

The job catalogue: title, family, level and pay basis of every job. A promotion is a move to a job with a higher level in the same family and department.

Shown: 20 of 43 rows, picked by a seeded hash of the primary key (job_id). Columns in spec order. Contact details are the generator's fictional ones.

| job_id | job_title | job_family | job_level | pay_basis |
| --- | --- | --- | --- | --- |
| account_executive_1 | Account executive | sales | 1 | salaried |
| account_executive_2 | Senior account executive | sales | 2 | salaried |
| ai_automation_engineer_2 | AI automation engineer | ai_automation | 2 | salaried |
| ai_operations_specialist_1 | AI operations specialist | ai_automation | 1 | salaried |
| chief_operating_officer | Chief operating officer | executive | 5 | salaried |
| finance_lead_3 | Finance lead | finance | 3 | salaried |
| head_of_finance_5 | Head of finance | finance | 5 | salaried |
| head_of_people_5 | Head of people | people | 5 | salaried |
| head_of_sales_5 | Head of sales and partnerships | sales | 5 | salaried |
| key_account_manager_3 | Key account manager | sales | 3 | salaried |
| operations_analyst_2 | Senior operations analyst | operations | 2 | salaried |
| operations_planning_lead_3 | Operations planning lead | operations | 3 | salaried |
| people_partner_2 | People partner | people | 2 | salaried |
| sales_manager_4 | Sales manager | sales | 4 | salaried |
| senior_ai_engineer_3 | Senior AI engineer | ai_automation | 3 | salaried |
| shift_manager_4 | Shift manager | fulfilment | 4 | salaried |
| software_engineer_3 | Senior software engineer | technology | 3 | salaried |
| support_agent_1 | Customer support agent | support | 1 | salaried |
| support_agent_2 | Senior customer support agent | support | 2 | salaried |
| support_agent_3 | Customer support specialist | support | 3 | salaried |

```sql
select job_id, job_title, job_family, job_level, pay_basis from (select job_id, job_title, job_family, job_level, pay_basis from core_jobs order by md5(concat('p2-qa-sample:', concat_ws('|', cast(job_id as varchar)))), job_id limit 20) as picked order by job_id
```
