# core_jobs

The job catalogue: title, family, level and pay basis of every job. A promotion is a move to a job with a higher level in the same family and department.

Shown: 20 of 43 rows, picked by a seeded hash of the primary key (job_id). Columns in spec order. Contact details are the generator's fictional ones.

| job_id | job_title | job_family | job_level | pay_basis |
| --- | --- | --- | --- | --- |
| ai_operations_specialist_1 | AI operations specialist | ai_automation | 1 | salaried |
| chief_commercial_officer | Chief commercial officer | executive | 5 | salaried |
| chief_operating_officer | Chief operating officer | executive | 5 | salaried |
| chief_technology_officer | Chief technology officer | executive | 5 | salaried |
| engineering_manager_4 | Engineering manager | technology | 4 | salaried |
| finance_analyst_2 | Senior finance analyst | finance | 2 | salaried |
| finance_manager_4 | Finance manager | finance | 4 | salaried |
| fulfilment_associate_3 | Lead fulfilment associate | fulfilment | 3 | hourly |
| head_of_ai_automation_5 | Head of AI and automation | ai_automation | 5 | salaried |
| head_of_finance_5 | Head of finance | finance | 5 | salaried |
| head_of_support_5 | Head of customer support | support | 5 | salaried |
| key_account_manager_3 | Key account manager | sales | 3 | salaried |
| operations_analyst_1 | Operations analyst | operations | 1 | salaried |
| sales_manager_4 | Sales manager | sales | 4 | salaried |
| senior_ai_engineer_3 | Senior AI engineer | ai_automation | 3 | salaried |
| software_engineer_1 | Software engineer | technology | 1 | salaried |
| software_engineer_2 | Software engineer II | technology | 2 | salaried |
| support_agent_1 | Customer support agent | support | 1 | salaried |
| support_agent_3 | Customer support specialist | support | 3 | salaried |
| support_team_lead_4 | Support team lead | support | 4 | salaried |

```sql
select job_id, job_title, job_family, job_level, pay_basis from (select job_id, job_title, job_family, job_level, pay_basis from core_jobs order by md5(concat('p2-qa-sample:core_jobs:', concat_ws('|', cast(job_id as varchar)))), job_id limit 20) as picked order by job_id
```
