"""Acceptance tests for P0-T3 `make doctor` (docs/phases/P0.md).

Written before the code exists, so each test is marked as an expected failure (strict). The T3 PR
removes the marks; a test that passes before the code exists makes CI fail and gets rewritten.

`doctor` is imported inside each test, so a missing module fails the test instead of the collection.
The fake `.env` and connection file hold marker secrets; no test may ever see them in the output.
"""

from pathlib import Path

import pytest

# Fake values that stand in for secrets; they are not credentials.
SECRET_TOKEN = "MARKER-SECRET-TOKEN-3f9a"  # gitleaks:allow
SECRET_ENV = "MARKER-SECRET-ENV-77c1"  # gitleaks:allow
# Account details are not secrets, but they must not appear either (AGENTS.md).
ACCOUNT = "MARKERACCOUNT42"
USER = "MARKERUSER42"

# Fake tools: each is a tiny shell script on a PATH that holds nothing else.
TOOLS = {
    "git": 'echo "git version 2.39.5"',
    "gh": "exit 0",  # `gh auth status` succeeds
    "uv": 'case "$1" in --version) echo "uv 0.11.28" ;; python) echo "/fake/python3.12" ;; esac',
    "node": 'echo "v22.11.0"',
    "gitleaks": 'echo "8.30.1"',
}

NOT_BUILT = pytest.mark.xfail(strict=True, reason="P0-T3: scripts/doctor.py is not built yet")


def make_path(tmp: Path, missing: tuple[str, ...] = ()) -> str:
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    for name, body in TOOLS.items():
        if name in missing:
            continue
        tool = bin_dir / name
        tool.write_text(f"#!/bin/sh\n{body}\n")
        tool.chmod(0o755)
    return str(bin_dir)


def make_home(tmp: Path, connection: str = "solid_hr") -> Path:
    home = tmp / "home"
    (home / ".snowflake").mkdir(parents=True)
    (home / ".snowflake" / "connections.toml").write_text(
        f'[{connection}]\naccount = "{ACCOUNT}"\nuser = "{USER}"\ntoken = "{SECRET_TOKEN}"\n'
    )
    return home


def make_project(tmp: Path) -> Path:
    project = tmp / "project"
    project.mkdir()
    (project / ".env.example").write_text(
        "SNOWFLAKE_CONNECTION_NAME=solid_hr\nTABLEAU_PAT_SECRET=\nANTHROPIC_API_KEY=\n"
    )
    (project / ".env").write_text(
        f"SNOWFLAKE_CONNECTION_NAME=solid_hr\nTABLEAU_PAT_SECRET={SECRET_ENV}\nANTHROPIC_API_KEY=\n"
    )
    return project


def run_doctor(capfd: pytest.CaptureFixture[str], **kwargs: object) -> tuple[int, list[str]]:
    import doctor  # scripts/doctor.py, on the path through pytest's `pythonpath`

    code = doctor.main(**kwargs)
    captured = capfd.readouterr()  # file-level capture: also catches what the tools print
    everything = captured.out + captured.err
    for value in (SECRET_TOKEN, SECRET_ENV, ACCOUNT, USER):
        assert value not in everything
    return code, captured.out.splitlines()


@NOT_BUILT
def test_all_present(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd, home=make_home(tmp_path), project=make_project(tmp_path), path=make_path(tmp_path)
    )
    assert code == 0
    assert len(lines) == 8
    assert all(line.split()[0] in {"ok", "warn"} for line in lines)


@NOT_BUILT
def test_tool_missing(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path),
        project=make_project(tmp_path),
        path=make_path(tmp_path, missing=("gitleaks",)),
    )
    assert code == 1
    assert any(line.startswith("fail") and "gitleaks" in line for line in lines)


@NOT_BUILT
def test_connection_missing(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    code, lines = run_doctor(
        capfd,
        home=make_home(tmp_path, connection="some_other_connection"),
        project=make_project(tmp_path),
        path=make_path(tmp_path),
    )
    assert code == 1
    assert any(line.startswith("fail") and "connection" in line for line in lines)
