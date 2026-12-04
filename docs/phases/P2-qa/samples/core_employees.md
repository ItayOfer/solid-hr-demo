# core_employees

One profile per employee: personal and contact details, hire date and, for leavers, exit date, type and reason. The only table with contact details; they never reach a mart.

Shown: 20 of 2,514 rows, picked by a seeded hash of the primary key (employee_id). Columns in spec order. Contact details are the generator's fictional ones.

| employee_id | first_name | last_name | birth_date | gender | email | phone_number | home_address | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1188 | Chen | Coleman | 1976-11-06 | male | chen.coleman@parcelo.example | +1-274-555-0143 | 553 Stillwater Lane, Corvella | 2010-10-13 | NULL | NULL | NULL |
| 4256 | Emeka | Thomas | 1993-12-11 | male | emeka.thomas@parcelo.example | +1-274-555-0113 | 8958 Stillwater Road, Corvella | 2020-05-08 | NULL | NULL | NULL |
| 4848 | Juan | Gray | 1994-04-11 | undisclosed | juan.gray@parcelo.example | +1-529-555-0129 | 1918 Moss Hollow Lane, Brenhollow | 2021-11-13 | 2025-02-03 | voluntary | better_pay |
| 4933 | Arjun | Collins | 1996-11-07 | male | arjun.collins@parcelo.example | +1-637-555-0142 | 9457 Foxmere Street, Sallowmere | 2022-01-28 | NULL | NULL | NULL |
| 5516 | Chris | Ramos | 1989-11-03 | male | chris.ramos@parcelo.example | +1-461-555-0135 | 217 Wrenfield Street, Brenhollow | 2023-06-16 | 2024-01-04 | voluntary | better_pay |
| 5581 | Samuel | Patel | 1992-08-25 | male | samuel.patel@parcelo.example | NULL | 602 Quillon Place, Quintford | 2023-08-14 | 2025-11-28 | involuntary | redundancy |
| 5688 | Bianca | Novak | 1981-08-25 | female | bianca.novak@parcelo.example | +1-963-555-0196 | 4351 Ivywell Drive, Quintford | 2023-11-07 | 2024-06-24 | voluntary | career_growth |
| 5797 | Valeria | Miller | 1962-09-03 | female | valeria.miller@parcelo.example | +1-748-555-0167 | 4430 Foxmere Place Apt 26, Sallowmere | 2024-01-26 | 2024-12-13 | involuntary | performance |
| 5855 | Olivia | Price | 1999-03-20 | undisclosed | olivia.price@parcelo.example | +1-637-555-0128 | 3967 Wrenfield Avenue Apt 31, Sallowmere | 2024-03-12 | NULL | NULL | NULL |
| 5970 | Xavier | Bui | 1995-11-24 | male | xavier.bui@parcelo.example | +1-274-555-0199 | 1309 Marrowby Drive, Corvella | 2024-06-17 | 2024-11-25 | involuntary | performance |
| 6102 | Chloe | Thomas | 1993-08-08 | female | chloe.thomas@parcelo.example | +1-637-555-0182 | 3555 Kestrelby Place, Sallowmere | 2024-09-26 | 2024-10-31 | voluntary | personal_reasons |
| 6280 | Camila | Russell | 1992-07-23 | female | camila.russell2@parcelo.example | +1-529-555-0187 | 7084 Marrowby Place, Brenhollow | 2025-02-20 | 2025-08-08 | voluntary | career_growth |
| 6358 | Kenji | Scott | 1991-05-23 | male | kenji.scott@parcelo.example | +1-529-555-0175 | 8534 Kestrelby Place, Brenhollow | 2025-04-18 | NULL | NULL | NULL |
| 6396 | Yusuf | Ibrahim | 2000-09-08 | male | yusuf.ibrahim@parcelo.example | +1-529-555-0100 | 370 Larchmere Road, Brenhollow | 2025-05-19 | NULL | NULL | NULL |
| 6492 | Marco | Baker | 1998-02-16 | male | marco.baker@parcelo.example | +1-461-555-0150 | 3303 Copperfen Avenue, Brenhollow | 2025-08-20 | NULL | NULL | NULL |
| 6523 | Hana | Kaur | 1998-01-26 | female | hana.kaur@parcelo.example | +1-461-555-0135 | 7905 Ashcombe Avenue, Brenhollow | 2025-09-16 | 2026-04-03 | voluntary | better_pay |
| 6721 | Rosa | Mitchell | 1998-12-03 | female | rosa.mitchell@parcelo.example | +1-274-555-0108 | 1846 Sparrowgate Drive, Corvella | 2026-03-18 | 2026-06-26 | involuntary | redundancy |
| 6754 | Hiro | James | 2005-02-28 | male | hiro.james@parcelo.example | +1-748-555-0188 | 2272 Brindle Way Apt 26, Sallowmere | 2026-04-16 | NULL | NULL | NULL |
| 6779 | Jamal | Gupta | 1997-10-11 | male | jamal.gupta@parcelo.example | +1-852-555-0140 | 36 Driftwood Court, Quintford | 2026-05-04 | 2026-10-13 | voluntary | personal_reasons |
| 6786 | Anita | Phillips | 1990-08-14 | female | anita.phillips@parcelo.example | +1-358-555-0108 | 7309 Quillon Street, Corvella | 2026-05-12 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from (select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from core_employees order by md5(concat('p2-qa-sample:core_employees:', concat_ws('|', cast(employee_id as varchar)))), employee_id limit 20) as picked order by employee_id
```
