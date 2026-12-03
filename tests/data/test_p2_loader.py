"""P2-T3 acceptance: the loader touches only raw_ tables and its own temporary zz_ objects, inside
TEST_SANDBOX.ASSIGNMENT_ITAY, and refuses any other target (docs/phases/P2.md). No Snowflake."""

import re
import tempfile
from pathlib import Path

import pytest
from hr_datagen.spec import load
from p2_helpers import SCHEMA, declared, sources

pytestmark = pytest.mark.xfail(strict=True)

ALLOWED = {
    "stage": re.compile(r"^create (or replace )?temporary stage (if not exists )?zz_\w+\b"),
    "format": re.compile(r"^create (or replace )?temporary file format (if not exists )?zz_\w+\b"),
    "table": re.compile(r"^create or replace table raw_(\w+)\s*\("),
    "put": re.compile(r"^put '?file://(\S+?)'?\s+@zz_\w+"),
    "copy": re.compile(r"^copy into raw_(\w+)\b"),
    "drop_stage": re.compile(r"^drop stage if exists zz_\w+$"),
    "drop_format": re.compile(r"^drop file format if exists zz_\w+$"),
}
QUOTED = re.compile(r"'(?:[^']|'')*'")
QUALIFIED = re.compile(r"\b[a-z_]\w*\.[a-z_]\w*\b")


def loader():
    from sf import load_raw

    return load_raw


def header_only_files() -> Path:
    folder = Path(tempfile.mkdtemp(prefix="p2-loader-"))
    for source in sources():
        (folder / f"{source['name']}.csv").write_text(",".join(declared(source)) + "\n")
    return folder


def kind(statement: str) -> tuple[str, re.Match] | None:
    for name, pattern in ALLOWED.items():
        if match := pattern.match(statement):
            return name, match
    return None


def test_loader_plan_touches_only_raw_tables() -> None:
    folder = header_only_files()
    originals = [" ".join(s.split()) for s in loader().plan(load(SCHEMA), folder)]
    statements = [s.lower() for s in originals]  # paths keep their case in `originals`
    names = {s["name"] for s in sources()}
    assert statements[0] == "use schema test_sandbox.assignment_itay", statements[:1]
    kinds = [kind(s) for s in statements[1:]]
    unknown = [s[:80] for s, k in zip(statements[1:], kinds, strict=True) if k is None]
    assert not unknown, f"statements of a kind the loader may not run: {unknown}"
    found = [k[0] for k in kinds]
    ends = set(found[-2:])
    assert ends == {"drop_stage", "drop_format"}, "it must end by dropping its zz_ objects"
    assert "drop_stage" not in found[:-2] and "drop_format" not in found[:-2]
    tables = [m[1] for k, m in kinds if k == "table"]
    copies = [m[1] for k, m in kinds if k == "copy"]
    assert sorted(tables) == sorted(names), "one create or replace table raw_<name> per source"
    assert sorted(copies) == sorted(names), "one copy into raw_<name> per source"
    puts = [o for o, k in zip(originals[1:], kinds, strict=True) if k[0] == "put"]
    assert len(puts) == len(names), "one put per source file"
    for statement in puts:
        path = Path(re.match(ALLOWED["put"].pattern, statement, re.IGNORECASE)[1])
        assert path.parent.resolve() == folder.resolve(), f"put reads {path}"
        assert path.stem in names and path.suffix == ".csv", f"put reads {path.name}"
    for statement in statements[1:]:
        bare = QUOTED.sub("''", statement)
        bare = re.sub(r"file://\S+|@\S+", "", bare)
        assert not QUALIFIED.search(bare), f"names another database or schema: {statement[:80]}"


def test_loader_refuses_another_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    load_raw = loader()
    folder = header_only_files()
    calls: list[tuple[str, str]] = []

    def fake_connect(*_args, **_kwargs):
        calls.append(current[0])
        raise ConnectionError("fake: no connection in this test")

    current = [("", "")]
    monkeypatch.setattr(load_raw, "connect", fake_connect)
    for pair in (("TEST_SANDBOX", "OTHER"), ("OTHER", "ASSIGNMENT_ITAY"), ("PROD", "PUBLIC")):
        current[0] = pair
        monkeypatch.setattr(load_raw, "target", lambda pair=pair: pair)
        assert load_raw.main(["--from", str(folder)]) == 1
    assert not calls, f"connected for {calls}"
    # The control: with the right target, the loader does go on to connect.
    current[0] = ("TEST_SANDBOX", "ASSIGNMENT_ITAY")
    monkeypatch.setattr(load_raw, "target", lambda: ("TEST_SANDBOX", "ASSIGNMENT_ITAY"))
    try:
        load_raw.main(["--from", str(folder)])
    except ConnectionError:
        pass
    assert calls == [("TEST_SANDBOX", "ASSIGNMENT_ITAY")]
