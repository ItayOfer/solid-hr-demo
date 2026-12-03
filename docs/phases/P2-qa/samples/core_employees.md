# core_employees

One profile per employee: personal and contact details, hire date and, for leavers, exit date, type and reason. The only table with contact details; they never reach a mart.

Shown: 20 of 2,522 rows, picked by a seeded hash of the primary key (employee_id). Columns in spec order. Contact details are the generator's fictional ones.

| employee_id | first_name | last_name | birth_date | gender | email | phone_number | home_address | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3054 | Isaac | Foster | 1990-03-04 | male | isaac.foster@parcelo.example | +1-461-555-0184 | 6220 Cinderleaf Avenue, Brenhollow | 2016-12-02 | 2025-03-21 | voluntary | better_pay |
| 3862 | Kwame | Stewart | 1979-05-24 | male | kwame.stewart@parcelo.example | +1-748-555-0137 | 8773 Ashcombe Place, Sallowmere | 2019-04-03 | NULL | NULL | NULL |
| 3870 | Aaron | Diaz | 1997-01-27 | male | aaron.diaz@parcelo.example | NULL | 7644 Saltbrook Way, Sallowmere | 2019-04-11 | 2023-11-07 | voluntary | workload |
| 3988 | Adrian | Morales | 1994-02-06 | male | adrian.morales@parcelo.example | +1-637-555-0136 | 3166 Brindle Drive Apt 6, Sallowmere | 2019-07-28 | 2023-12-19 | voluntary | workload |
| 4370 | Andre | Taylor | 1998-09-26 | male | andre.taylor@parcelo.example | +1-358-555-0190 | 7640 Mistlebrook Avenue, Corvella | 2020-08-25 | NULL | NULL | NULL |
| 4669 | Thomas | Phillips | 1998-04-16 | male | thomas.phillips@parcelo.example | +1-274-555-0175 | 362 Bramblegate Avenue, Corvella | 2021-06-18 | 2025-07-01 | involuntary | performance |
| 5062 | Jin | Castillo | 1993-01-12 | male | jin.castillo@parcelo.example | +1-748-555-0127 | 7965 Larchmere Way Apt 33, Sallowmere | 2022-05-21 | 2024-03-12 | voluntary | personal_reasons |
| 5357 | Jasmine | Williams | 1995-04-23 | female | jasmine.williams@parcelo.example | +1-461-555-0117 | 5579 Oakhallow Lane, Brenhollow | 2023-02-01 | NULL | NULL | NULL |
| 5774 | Mei | Parker | 2000-02-07 | female | mei.parker@parcelo.example | +1-637-555-0199 | 1853 Foxmere Lane, Sallowmere | 2024-01-19 | 2026-02-03 | voluntary | better_pay |
| 5947 | Ibrahim | Okoye | 1995-05-15 | male | ibrahim.okoye@parcelo.example | +1-748-555-0146 | 416 Hazelrig Court Apt 1, Sallowmere | 2024-06-11 | NULL | NULL | NULL |
| 5948 | Dmitri | Garcia | 2000-06-27 | male | dmitri.garcia@parcelo.example | +1-852-555-0134 | 6513 Lanternfield Place, Quintford | 2024-06-11 | 2025-01-14 | voluntary | workload |
| 5970 | Olivia | Kowalski | 1997-01-28 | female | olivia.kowalski@parcelo.example | +1-529-555-0199 | 828 Driftwood Street, Brenhollow | 2024-06-28 | 2026-07-17 | voluntary | workload |
| 6000 | Tamika | Ahmed | 2001-03-03 | female | tamika.ahmed@parcelo.example | +1-748-555-0172 | 4675 Moss Hollow Lane Apt 20, Sallowmere | 2024-07-18 | 2024-12-17 | voluntary | better_pay |
| 6101 | Yasmin | Thomas | 2002-03-10 | female | yasmin.thomas@parcelo.example | +1-748-555-0176 | 7238 Hazelrig Place, Sallowmere | 2024-10-18 | 2025-04-21 | voluntary | workload |
| 6108 | Beatriz | Okafor | 1993-09-18 | female | beatriz.okafor@parcelo.example | +1-529-555-0148 | 6786 Lanternfield Street Apt 1, Brenhollow | 2024-10-24 | 2025-05-09 | voluntary | career_growth |
| 6271 | Beatriz | Hill | 2001-12-04 | female | beatriz.hill@parcelo.example | +1-748-555-0173 | 3795 Gorsebank Lane, Sallowmere | 2025-02-20 | NULL | NULL | NULL |
| 6796 | Claire | Kowalski | 1993-07-08 | female | claire.kowalski@parcelo.example | +1-637-555-0184 | 2479 Ivywell Court, Sallowmere | 2026-06-01 | NULL | NULL | NULL |
| 6843 | Ben | Ross | 1994-07-02 | male | ben.ross@parcelo.example | +1-637-555-0171 | 9095 Mistlebrook Court, Sallowmere | 2026-07-14 | NULL | NULL | NULL |
| 6864 | William | Singh | 2007-05-05 | male | william.singh@parcelo.example | +1-461-555-0149 | 590 Sparrowgate Road Apt 37, Brenhollow | 2026-08-04 | NULL | NULL | NULL |
| 6886 | Ahmed | Campbell | 2002-12-30 | male | ahmed.campbell@parcelo.example | +1-637-555-0149 | 9075 Harrowdene Court, Sallowmere | 2026-08-17 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from (select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from core_employees order by md5(concat('p2-qa-sample:', concat_ws('|', cast(employee_id as varchar)))), employee_id limit 20) as picked order by employee_id
```
