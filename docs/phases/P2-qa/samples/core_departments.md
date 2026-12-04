# core_departments

Departments, each at one site, arranged as a tree through parent_department_id.

Shown: every row (14). Columns in spec order. Contact details are the generator's fictional ones.

| department_id | department_name | site_id | parent_department_id |
| --- | --- | --- | --- |
| ai_automation | AI and Automation | head_office | technology |
| customer_support | Customer support | support | executive |
| executive | Executive office | head_office | NULL |
| finance | Finance | head_office | executive |
| north_picking | North picking and packing | north | operations |
| north_receiving | North receiving | north | operations |
| north_shipping | North shipping | north | operations |
| operations | Operations management | head_office | executive |
| people | People (HR) | head_office | executive |
| sales | Sales and partnerships | head_office | executive |
| south_picking | South picking and packing | south | operations |
| south_receiving | South receiving | south | operations |
| south_shipping | South shipping | south | operations |
| technology | Technology | head_office | executive |

```sql
select department_id, department_name, site_id, parent_department_id from (select department_id, department_name, site_id, parent_department_id from core_departments order by md5(concat('p2-qa-sample:core_departments:', concat_ws('|', cast(department_id as varchar)))), department_id limit 14) as picked order by department_id
```
