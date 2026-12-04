"""P2-T6: the evidence for the G5 hand checks (docs/phases/P2.md, "P2-T6 G5 evidence").

Usage: make qa-p2

Reads the core and mart tables in TEST_SANDBOX.ASSIGNMENT_ITAY (SELECT only, through the named
connection) and rewrites docs/phases/P2-qa/: charts, 20-row samples of every core table, three
employee histories, and a README that says what to look at. Every query is ordered, so a rerun on
the same data writes the same Markdown. Nothing here names the account, user, role or warehouse.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hr_datagen.spec import layer, load  # noqa: E402
from p2_charts import draw_all  # noqa: E402
from p2_facts import readme_facts  # noqa: E402
from p2_lib import OUT, histories, sample_page, write  # noqa: E402
from p2_readme import readme  # noqa: E402
from sfconn import ROOT, connect  # noqa: E402

SETUP = ("alter session set WEEK_START = 1", "use schema TEST_SANDBOX.ASSIGNMENT_ITAY")


def main() -> int:
    conn = connect()  # first: a failed sign-in must not empty the evidence folders
    try:
        cur = conn.cursor()
        for statement in SETUP:
            cur.execute(statement)
        for folder in ("charts", "samples", "histories"):
            shutil.rmtree(OUT / folder, ignore_errors=True)
        core = layer(load(ROOT / "spec" / "schema.yml"), "core")
        for name, table in core.items():
            write(OUT / "samples" / f"{name}.md", sample_page(cur, name, table))
            print(f"samples/{name}.md")
        for filename, text in histories(cur).items():
            write(OUT / "histories" / filename, text)
            print(f"histories/{filename}")
        draw_all(cur, conn)
        print("charts/*.png")
        write(OUT / "README.md", readme(sorted(core), readme_facts(cur)))
        print("README.md")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
