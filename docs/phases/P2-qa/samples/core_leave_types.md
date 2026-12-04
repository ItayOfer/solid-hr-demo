# core_leave_types

The three kinds of leave: vacation, sick leave and unpaid leave.

Shown: every row (3). Columns in spec order. Contact details are the generator's fictional ones.

| leave_type_id | leave_type_name | is_paid |
| --- | --- | --- |
| sick | Sick leave | true |
| unpaid | Unpaid leave | false |
| vacation | Vacation | true |

```sql
select leave_type_id, leave_type_name, is_paid from (select leave_type_id, leave_type_name, is_paid from core_leave_types order by md5(concat('p2-qa-sample:core_leave_types:', concat_ws('|', cast(leave_type_id as varchar)))), leave_type_id limit 3) as picked order by leave_type_id
```
