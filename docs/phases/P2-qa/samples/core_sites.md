# core_sites

Parcelo's four work sites: head office, the North and South fulfilment centres, and the customer support centre.

Shown: every row (4). Columns in spec order. Contact details are the generator's fictional ones.

| site_id | site_name | site_kind | city |
| --- | --- | --- | --- |
| head_office | Head office | head_office | Corvella |
| north | North fulfilment centre | fulfilment_centre | Brenhollow |
| south | South fulfilment centre | fulfilment_centre | Sallowmere |
| support | Customer support centre | support_centre | Quintford |

```sql
select site_id, site_name, site_kind, city from (select site_id, site_name, site_kind, city from core_sites order by md5(concat('p2-qa-sample:core_sites:', concat_ws('|', cast(site_id as varchar)))), site_id limit 4) as picked order by site_id
```
