"""`make tableau-screenshots`: both dashboards as high-resolution PNG images.

Tableau renders each dashboard through its REST API (read-only) and the image is written to
`tableau/screenshots/<sketch>.png`. Nothing is printed but the file names.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

from tab import settings

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / "tableau" / "workbook.yml"
OUT = ROOT / "tableau" / "screenshots"
PNG = bytes.fromhex("89504e470d0a1a0a")


def render(server: Any, view: Any) -> bytes:
    """A view's image at the highest resolution, from the live data."""
    import tableauserverclient as tsc

    options = tsc.ImageRequestOptions(
        imageresolution=tsc.ImageRequestOptions.Resolution.High, maxage=1
    )
    server.views.populate_image(view, options)
    return bytes(view.image)


def main(argv: list[str] | None = None) -> int:
    import tableauserverclient as tsc

    spec = yaml.safe_load(WORKBOOK.read_text())
    book_name, project = spec["workbook"]["name"], spec["project"]
    try:
        with settings.connect() as server:
            book = next(
                (
                    b
                    for b in tsc.Pager(server.workbooks)
                    if b.name == book_name and b.project_name == project
                ),
                None,
            )
            if book is None:
                print("the workbook is not in the project")
                return 1
            server.workbooks.populate_views(book)
            views = {v.name: v for v in book.views}
            OUT.mkdir(parents=True, exist_ok=True)
            for board in spec["workbook"]["dashboards"]:
                view = views.get(board["name"])
                if view is None:
                    print(f"no view named {board['name']!r}")
                    return 1
                image = render(server, view)
                if not image.startswith(PNG):
                    print(f"{board['sketch']}: the server did not return a PNG")
                    return 1
                target = OUT / f"{board['sketch']}.png"
                target.write_bytes(image)
                print(f"wrote tableau/screenshots/{target.name} ({len(image) // 1024} KB)")
    except (settings.MissingSetting, settings.SignInFailed) as exc:
        print(f"cannot run: {exc}")
        return 1
    except Exception as exc:  # a message may name the server: print the type only
        print(f"cannot run: {type(exc).__name__}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
