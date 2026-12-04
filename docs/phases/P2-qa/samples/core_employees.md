# core_employees

One profile per employee: personal and contact details, hire date and, for leavers, exit date, type and reason. The only table with contact details; they never reach a mart.

Shown: 20 of 2,519 rows, picked by a seeded hash of the primary key (employee_id). Columns in spec order. Contact details are the generator's fictional ones.

| employee_id | first_name | last_name | birth_date | gender | email | phone_number | home_address | hire_date | exit_date | exit_type | exit_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1188 | Chen | Coleman | 1976-11-06 | male | chen.coleman@parcelo.example | +1-274-555-0143 | 553 Stillwater Lane, Corvella | 2010-10-13 | NULL | NULL | NULL |
| 4256 | Emeka | Thomas | 1993-12-11 | male | emeka.thomas@parcelo.example | +1-274-555-0113 | 8958 Stillwater Road, Corvella | 2020-05-08 | 2025-03-13 | involuntary | performance |
| 4848 | Juan | Gray | 1994-04-11 | undisclosed | juan.gray@parcelo.example | +1-529-555-0129 | 1918 Moss Hollow Lane, Brenhollow | 2021-11-13 | 2024-03-07 | involuntary | performance |
| 4933 | Arjun | Collins | 1996-11-07 | male | arjun.collins@parcelo.example | +1-637-555-0142 | 9457 Foxmere Street, Sallowmere | 2022-01-28 | 2023-11-15 | involuntary | end_of_contract |
| 5516 | Chris | Ramos | 1989-11-07 | male | chris.ramos@parcelo.example | +1-461-555-0135 | 217 Wrenfield Street, Brenhollow | 2023-06-20 | 2023-10-25 | involuntary | performance |
| 5581 | Samuel | Patel | 1994-07-07 | male | samuel.patel@parcelo.example | NULL | 602 Quillon Place, Brenhollow | 2023-08-14 | NULL | NULL | NULL |
| 5688 | Bianca | Novak | 1982-01-11 | female | bianca.novak@parcelo.example | +1-748-555-0196 | 4351 Ivywell Drive, Sallowmere | 2023-10-26 | 2024-01-05 | involuntary | end_of_contract |
| 5797 | Valeria | Miller | 1962-08-25 | female | valeria.miller@parcelo.example | +1-748-555-0167 | 4430 Foxmere Place Apt 26, Sallowmere | 2024-01-17 | 2024-03-28 | voluntary | relocation |
| 5855 | Olivia | Price | 1999-03-12 | undisclosed | olivia.price@parcelo.example | +1-461-555-0128 | 3967 Wrenfield Avenue Apt 31, Brenhollow | 2024-03-04 | NULL | NULL | NULL |
| 5970 | Xavier | Bui | 1983-12-18 | male | xavier.bui@parcelo.example | +1-461-555-0199 | 1309 Marrowby Drive, Brenhollow | 2024-06-13 | 2025-01-28 | voluntary | better_pay |
| 6102 | Chloe | Thomas | 1993-08-08 | female | chloe.thomas@parcelo.example | +1-461-555-0182 | 3555 Kestrelby Place, Brenhollow | 2024-09-26 | NULL | NULL | NULL |
| 6280 | Camila | Russell | 1992-07-16 | female | camila.russell2@parcelo.example | +1-748-555-0187 | 7084 Marrowby Place, Sallowmere | 2025-02-13 | NULL | NULL | NULL |
| 6358 | Kenji | Scott | 1991-05-16 | male | kenji.scott@parcelo.example | +1-529-555-0175 | 8534 Kestrelby Place, Brenhollow | 2025-04-11 | 2025-09-09 | involuntary | performance |
| 6396 | Yusuf | Ibrahim | 2000-09-05 | male | yusuf.ibrahim@parcelo.example | +1-529-555-0100 | 370 Larchmere Road, Brenhollow | 2025-05-16 | NULL | NULL | NULL |
| 6492 | Marco | Baker | 1998-02-14 | male | marco.baker@parcelo.example | +1-637-555-0150 | 3303 Copperfen Avenue, Sallowmere | 2025-08-18 | 2026-02-23 | involuntary | performance |
| 6523 | Hana | Kaur | 1996-01-19 | female | hana.kaur@parcelo.example | +1-274-555-0135 | 7905 Ashcombe Avenue, Corvella | 2025-09-17 | NULL | NULL | NULL |
| 6721 | Rosa | Mitchell | 2001-04-06 | female | rosa.mitchell@parcelo.example | +1-637-555-0108 | 1846 Sparrowgate Drive, Sallowmere | 2026-03-18 | 2026-09-30 | involuntary | performance |
| 6754 | Hiro | James | 2005-03-04 | male | hiro.james@parcelo.example | +1-529-555-0188 | 2272 Brindle Way Apt 26, Brenhollow | 2026-04-20 | 2026-07-20 | voluntary | career_growth |
| 6779 | Jamal | Gupta | 1999-12-01 | male | jamal.gupta@parcelo.example | +1-461-555-0140 | 36 Driftwood Court, Brenhollow | 2026-05-08 | NULL | NULL | NULL |
| 6786 | Anita | Phillips | 1990-08-15 | female | anita.phillips@parcelo.example | +1-963-555-0108 | 7309 Quillon Street, Quintford | 2026-05-13 | NULL | NULL | NULL |

```sql
select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from (select employee_id, first_name, last_name, birth_date, gender, email, phone_number, home_address, hire_date, exit_date, exit_type, exit_reason from core_employees order by md5(concat('p2-qa-sample:core_employees:', concat_ws('|', cast(employee_id as varchar)))), employee_id limit 20) as picked order by employee_id
```
