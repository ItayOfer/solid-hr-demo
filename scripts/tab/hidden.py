"""The first step of `make tableau-parity` and `make semantic-tableau` (P6-T4, #113).

Both read the 17 worksheet views through Tableau's REST API. Since P6-T4 the published workbook
lists only the two dashboards, so neither can run. This reads only `tableau/workbook.yml`: when
every worksheet has `published: false` it says so, with where the last results are, and returns 1,
which stops the make target. It never signs in to Tableau and imports nothing that could.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / "tableau" / "workbook.yml"

MESSAGE = (
    "the 17 worksheet views are hidden since P6-T4 (#113), so this check can't read them. "
    "Its last results: P4-gate T4.3 (docs/phases/P4-gate.md), P3-gate T9.2 "
    "(docs/phases/P3-gate.md) and the P6-T4 pull request."
)


def main() -> int:
    """1 with a line to say the views are hidden, 0 when any worksheet is still published."""
    sheets = yaml.safe_load(WORKBOOK.read_text())["workbook"]["worksheets"]
    if sheets and all(sheet.get("published", True) is False for sheet in sheets):
        print(MESSAGE)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
