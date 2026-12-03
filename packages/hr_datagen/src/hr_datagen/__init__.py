"""Simulates the demo company Parcelo and writes the files its source systems would export.

`python -m hr_datagen.generate` runs it (docs/phases/P2.md, P2-T2):

- people: careers month by month, with exits, promotions and transfers planted by quota;
- identity: employee numbers and work emails;
- daily: leave, rosters, clock punches and overtime from 1 January 2023;
- sources: the 14 source files, to the CSV contract;
- marts: the self-check, hr_datagen.truth's SQL on mart-shaped tables in DuckDB.
"""

__version__ = "0.1.0"
