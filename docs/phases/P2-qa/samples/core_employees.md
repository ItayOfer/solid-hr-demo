# core_employees

One profile per employee: personal and contact details, hire date and, for leavers, exit date, type and reason. The only table with contact details; they never reach a mart.

Shown: 20 of 2,517 rows, picked by a seeded hash of the primary key (employee_id). Columns in spec order. Contact details are the generator's fictional ones.

| employee_id | first_name | last_name | birth_date | gender | email | phone_number | home_address | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3054 | Isaac | Foster | 1990-03-04 | male | isaac.foster@parcelo.example | +1-461-555-0184 | 6220 Cinderleaf Avenue, Brenhollow | 2016-12-02 | NULL | NULL | NULL |
| 3862 | Kwame | Stewart | 1979-05-24 | male | kwame.stewart@parcelo.example | +1-748-555-0137 | 8773 Ashcombe Place, Sallowmere | 2019-04-03 | NULL | NULL | NULL |
| 3870 | Aaron | Diaz | 1997-01-27 | male | aaron.diaz@parcelo.example | NULL | 7644 Saltbrook Way, Sallowmere | 2019-04-11 | 2024-01-26 | voluntary | better_pay |
| 3988 | Adrian | Morales | 1994-02-06 | male | adrian.morales@parcelo.example | +1-637-555-0136 | 3166 Brindle Drive Apt 6, Sallowmere | 2019-07-28 | NULL | NULL | NULL |
| 4370 | Andre | Taylor | 1998-09-26 | male | andre.taylor@parcelo.example | +1-358-555-0190 | 7640 Mistlebrook Avenue, Corvella | 2020-08-25 | NULL | NULL | NULL |
| 4669 | Thomas | Phillips | 1998-04-16 | male | thomas.phillips@parcelo.example | +1-274-555-0175 | 362 Bramblegate Avenue, Corvella | 2021-06-18 | 2023-11-07 | involuntary | performance |
| 5062 | Jin | Castillo | 1993-01-12 | male | jin.castillo@parcelo.example | +1-748-555-0127 | 7965 Larchmere Way Apt 33, Sallowmere | 2022-05-21 | 2023-01-31 | voluntary | relocation |
| 5357 | Jasmine | Williams | 1993-04-10 | female | jasmine.williams@parcelo.example | +1-852-555-0117 | 5579 Oakhallow Lane, Quintford | 2023-01-26 | NULL | NULL | NULL |
| 5774 | Mei | Parker | 2000-02-07 | female | mei.parker@parcelo.example | +1-461-555-0199 | 1853 Foxmere Lane, Brenhollow | 2024-01-19 | 2026-02-13 | voluntary | relocation |
| 5947 | Ibrahim | Okoye | 1995-05-17 | male | ibrahim.okoye@parcelo.example | +1-529-555-0146 | 416 Hazelrig Court Apt 1, Brenhollow | 2024-06-13 | NULL | NULL | NULL |
| 5948 | Dmitri | Garcia | 2003-03-19 | male | dmitri.garcia@parcelo.example | +1-461-555-0134 | 6513 Lanternfield Place, Brenhollow | 2024-06-13 | 2026-02-25 | involuntary | performance |
| 5970 | Olivia | Kowalski | 1997-01-31 | female | olivia.kowalski@parcelo.example | +1-529-555-0199 | 828 Driftwood Street, Brenhollow | 2024-07-01 | 2025-03-20 | voluntary | personal_reasons |
| 6000 | Tamika | Ahmed | 2001-03-08 | female | tamika.ahmed@parcelo.example | +1-748-555-0172 | 4675 Moss Hollow Lane Apt 20, Sallowmere | 2024-07-23 | 2024-11-01 | involuntary | performance |
| 6101 | Yasmin | Thomas | 2002-03-01 | female | yasmin.thomas@parcelo.example | +1-529-555-0176 | 7238 Hazelrig Place, Brenhollow | 2024-10-09 | NULL | NULL | NULL |
| 6108 | Beatriz | Okafor | 1993-09-15 | female | beatriz.okafor@parcelo.example | +1-529-555-0148 | 6786 Lanternfield Street Apt 1, Brenhollow | 2024-10-21 | 2024-12-23 | involuntary | attendance |
| 6271 | Beatriz | Hill | 2001-12-08 | female | beatriz.hill@parcelo.example | +1-748-555-0173 | 3795 Gorsebank Lane, Sallowmere | 2025-02-24 | 2026-04-22 | involuntary | attendance |
| 6796 | Claire | Kowalski | 1993-07-11 | female | claire.kowalski@parcelo.example | +1-637-555-0184 | 2479 Ivywell Court, Sallowmere | 2026-06-04 | 2026-08-07 | voluntary | career_growth |
| 6843 | Ben | Ross | 2005-09-02 | male | ben.ross@parcelo.example | +1-637-555-0171 | 9095 Mistlebrook Court, Sallowmere | 2026-07-14 | NULL | NULL | NULL |
| 6864 | William | Singh | 2007-04-23 | male | william.singh@parcelo.example | +1-461-555-0149 | 590 Sparrowgate Road Apt 37, Brenhollow | 2026-07-23 | NULL | NULL | NULL |
| 6886 | Ahmed | Campbell | 2002-12-30 | male | ahmed.campbell@parcelo.example | +1-637-555-0149 | 9075 Harrowdene Court, Sallowmere | 2026-08-17 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from (select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from core_employees order by md5(concat('p2-qa-sample:', concat_ws('|', cast(employee_id as varchar)))), employee_id limit 20) as picked order by employee_id
```
