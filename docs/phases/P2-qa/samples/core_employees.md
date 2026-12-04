# core_employees

One profile per employee: personal and contact details, hire date and, for leavers, exit date, type and reason. The only table with contact details; they never reach a mart.

Shown: 20 of 2,514 rows, picked by a seeded hash of the primary key (employee_id). Columns in spec order. Contact details are the generator's fictional ones.

| employee_id | first_name | last_name | birth_date | gender | email | phone_number | home_address | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3988 | Liam | Kowalski | 1997-03-22 | male | liam.kowalski@parcelo.example | +1-274-555-0120 | 5315 Marrowby Place Apt 31, Corvella | 2019-07-27 | NULL | NULL | NULL |
| 4112 | Daniela | Morgan | 1989-12-04 | female | daniela.morgan@parcelo.example | +1-529-555-0193 | 4457 Larchmere Lane Apt 29, Brenhollow | 2019-12-05 | 2025-08-28 | voluntary | workload |
| 4347 | Anthony | Price | 2000-01-08 | male | anthony.price@parcelo.example | +1-529-555-0158 | 4916 Harrowdene Drive, Brenhollow | 2020-08-06 | NULL | NULL | NULL |
| 4626 | Carlos | Parker | 1997-11-20 | undisclosed | carlos.parker@parcelo.example | +1-358-555-0108 | 7395 Harrowdene Place, Corvella | 2021-04-28 | 2023-09-13 | involuntary | performance |
| 4669 | Chen | Flores | 1992-07-11 | male | chen.flores@parcelo.example | +1-852-555-0125 | 1331 Lanternfield Street Apt 6, Quintford | 2021-06-08 | NULL | NULL | NULL |
| 5062 | Abdul | James | 1991-03-03 | male | abdul.james@parcelo.example | +1-963-555-0192 | 3777 Marrowby Court, Quintford | 2022-05-21 | 2024-01-05 | voluntary | personal_reasons |
| 5299 | Carmen | Yang | 1985-09-11 | female | carmen.yang@parcelo.example | +1-529-555-0139 | 781 Kestrelby Avenue Apt 38, Brenhollow | 2022-11-28 | 2024-02-12 | involuntary | performance |
| 5357 | Malik | Flores | 1978-01-09 | male | malik.flores@parcelo.example | +1-529-555-0160 | 6708 Hazelrig Street, Brenhollow | 2023-01-14 | 2023-07-25 | voluntary | better_pay |
| 5774 | Nia | Jones | 2000-04-27 | female | nia.jones@parcelo.example | +1-748-555-0119 | 335 Driftwood Court, Sallowmere | 2024-01-10 | 2024-03-08 | voluntary | workload |
| 5947 | Amelia | Washington | 1988-08-01 | female | amelia.washington@parcelo.example | +1-637-555-0190 | 8660 Hazelrig Lane, Sallowmere | 2024-06-03 | 2024-10-11 | involuntary | end_of_contract |
| 5948 | Riley | Gutierrez | 1979-11-12 | undisclosed | riley.gutierrez@parcelo.example | +1-852-555-0173 | 8536 Marrowby Avenue, Quintford | 2024-06-03 | 2026-02-04 | voluntary | relocation |
| 5970 | Xavier | Bui | 1995-11-24 | male | xavier.bui@parcelo.example | +1-274-555-0199 | 1309 Marrowby Drive, Corvella | 2024-06-17 | 2024-11-25 | involuntary | performance |
| 6000 | Jasmine | Kelly | 2003-09-22 | female | jasmine.kelly2@parcelo.example | +1-637-555-0145 | 1602 Bramblegate Drive Apt 21, Sallowmere | 2024-07-08 | NULL | NULL | NULL |
| 6101 | Naomi | Gutierrez | 2005-05-13 | female | naomi.gutierrez@parcelo.example | +1-637-555-0115 | 5377 Sparrowgate Way, Sallowmere | 2024-09-26 | NULL | NULL | NULL |
| 6108 | Mei | Foster | 2001-07-13 | female | mei.foster@parcelo.example | +1-852-555-0166 | 2784 Brindle Street Apt 3, Quintford | 2024-10-09 | 2024-12-05 | involuntary | redundancy |
| 6271 | Gabriel | Smith | 1988-07-14 | male | gabriel.smith@parcelo.example | +1-748-555-0187 | 7554 Foxmere Way, Sallowmere | 2025-02-13 | 2025-03-13 | voluntary | better_pay |
| 6796 | Mateo | Sanchez | 1987-06-02 | undisclosed | mateo.sanchez@parcelo.example | +1-274-555-0162 | 3614 Cinderleaf Court, Corvella | 2026-05-18 | 2026-11-23 | voluntary | career_growth |
| 6843 | Ethan | Hernandez | 2000-04-03 | male | ethan.hernandez2@parcelo.example | +1-461-555-0157 | 9289 Pebblecross Place, Brenhollow | 2026-07-06 | NULL | NULL | NULL |
| 6864 | Thomas | Wright | 1993-03-25 | male | thomas.wright@parcelo.example | +1-637-555-0191 | 7353 Moss Hollow Street Apt 32, Sallowmere | 2026-07-20 | NULL | NULL | NULL |
| 6886 | Julia | White | 2007-10-11 | female | julia.white@parcelo.example | +1-748-555-0177 | 3921 Hazelrig Drive, Sallowmere | 2026-08-07 | 2026-09-21 | voluntary | better_pay |

```sql
select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from (select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from core_employees order by md5(concat('p2-qa-sample:', concat_ws('|', cast(employee_id as varchar)))), employee_id limit 20) as picked order by employee_id
```
