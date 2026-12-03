"""Unit tests for scripts/sf/run_dbt.py (P2-T4). No Snowflake and no dbt: both are faked."""

from __future__ import annotations

from pathlib import Path

import pytest
from sf import run_dbt

ENTRY = {
    "account": "fake-account-xy123",
    "user": "fake_user",
    "role": "fake_role",
    "warehouse": "fake_wh",
    "authenticator": "programmatic_access_token",
    "token": "fake-token-0123456789",
    "database": "TEST_SANDBOX",
}


@pytest.fixture
def sandbox(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[tuple[list[str], dict]]:
    """The right target, a fake connection entry, and a fake dbt that records its calls."""
    calls: list[tuple[list[str], dict]] = []
    monkeypatch.setattr(run_dbt, "target", lambda: ("TEST_SANDBOX", "ASSIGNMENT_ITAY"))
    monkeypatch.setattr(run_dbt, "connection_entry", lambda: dict(ENTRY))
    monkeypatch.setattr(run_dbt, "PIPELINE", tmp_path)
    monkeypatch.setattr(run_dbt, "ROOT", tmp_path.parent)

    def fake_run(command: list[str], env: dict, mask) -> int:
        calls.append((command, env))
        print(mask(f"account: {ENTRY['account'].upper()}, user: {ENTRY['user']}, ok"))
        return 0

    monkeypatch.setattr(run_dbt, "run_dbt", fake_run)
    return calls


def test_target_reads_env_file_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SNOWFLAKE_DATABASE", "OTHER")
    (tmp_path / ".env").write_text(
        "SNOWFLAKE_DATABASE=TEST_SANDBOX\nSNOWFLAKE_SCHEMA=ASSIGNMENT_ITAY\n"
    )
    assert run_dbt.target(tmp_path) == ("TEST_SANDBOX", "ASSIGNMENT_ITAY")


def test_environment_carries_settings_and_secret_token() -> None:
    base = {"PATH": "/bin", "DBT_PROFILES_DIR": "/elsewhere", "dbt_target_path": "/x"}
    env = run_dbt.dbt_environment(ENTRY, base)
    assert env["PATH"] == "/bin"
    assert "DBT_PROFILES_DIR" not in env and "dbt_target_path" not in env
    assert env["DBT_SNOWFLAKE_ACCOUNT"] == ENTRY["account"]
    assert env["DBT_SNOWFLAKE_USER"] == ENTRY["user"]
    assert env["DBT_SNOWFLAKE_ROLE"] == ENTRY["role"]
    assert env["DBT_SNOWFLAKE_WAREHOUSE"] == ENTRY["warehouse"]
    assert env["DBT_ENV_SECRET_SNOWFLAKE_TOKEN"] == ENTRY["token"]
    assert env["DO_NOT_TRACK"] == "1"


def test_profile_reads_the_same_variables() -> None:
    profile = (Path(run_dbt.ROOT) / "pipeline" / "profiles.yml").read_text()
    for variable in (*run_dbt.SETTINGS.values(), run_dbt.TOKEN_VARIABLE):
        assert f"env_var('{variable}')" in profile


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"token": ""}, "has no token"),
        ({"role": ""}, "has no role"),
        ({"authenticator": "snowflake"}, "programmatic access token"),
    ],
)
def test_environment_refuses_an_incomplete_connection(change: dict, reason: str) -> None:
    with pytest.raises(run_dbt.Refused, match=reason):
        run_dbt.dbt_environment({**ENTRY, **change}, {})


def test_command_points_dbt_at_the_project() -> None:
    command = run_dbt.dbt_command(["build", "--select", "path:models/core"])
    assert command[1:] == [
        "build", "--select", "path:models/core",
        "--project-dir", "pipeline", "--profiles-dir", "pipeline",
    ]  # fmt: skip
    assert run_dbt.dbt_command(["--version"])[1:] == ["--version"]


def test_mask_hides_settings_and_token() -> None:
    mask = run_dbt.masker(ENTRY)
    text = f"{ENTRY['account'].upper()} {ENTRY['user']} {ENTRY['role']} {ENTRY['warehouse']} "
    text += ENTRY["token"]
    assert mask(text) == "<set> <set> <set> <set> <secret>"


def test_token_scan_finds_files(tmp_path: Path) -> None:
    (tmp_path / "target").mkdir()
    (tmp_path / "target" / "clean.json").write_text("{}")
    (tmp_path / "target" / "leak.log").write_text(f"x {ENTRY['token']} y")
    found = run_dbt.files_with_token(ENTRY["token"], [tmp_path / "target", tmp_path / "logs"])
    assert found == [tmp_path / "target" / "leak.log"]


def test_main_runs_dbt_and_passes_its_code(
    sandbox: list, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_dbt.main(["debug"]) == 0
    ((command, env),) = sandbox
    assert command[1] == "debug" and command[-4:] == [
        "--project-dir", "pipeline", "--profiles-dir", "pipeline",
    ]  # fmt: skip
    assert env["DBT_ENV_SECRET_SNOWFLAKE_TOKEN"] == ENTRY["token"]
    out = capsys.readouterr().out
    assert out == "account: <set>, user: <set>, ok\n"


def test_main_passes_a_failure_through(sandbox: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_dbt, "run_dbt", lambda *_a: 2)
    assert run_dbt.main(["build"]) == 2


def test_main_fails_and_deletes_a_file_holding_the_token(
    sandbox: list, monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:  # fmt: skip
    leak = tmp_path / "logs" / "dbt.log"

    def leaky(*_args) -> int:
        leak.parent.mkdir()
        leak.write_text(f"token={ENTRY['token']}")
        return 0

    monkeypatch.setattr(run_dbt, "run_dbt", leaky)
    assert run_dbt.main(["build"]) == 1
    assert not leak.exists()
    out = capsys.readouterr().out
    assert ENTRY["token"] not in out
    assert "logs/dbt.log" in out


@pytest.mark.parametrize(
    "args",
    [["build", "--target", "prod"], ["run", "--profiles-dir=/x"], ["test", "-t", "x"],
     ["build", "--target-path", "/tmp/x"]],
)  # fmt: skip
def test_main_refuses_redirecting_arguments(
    sandbox: list, args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_dbt.main(args) == 1
    assert not sandbox
    assert capsys.readouterr().out.startswith("refused:")


@pytest.mark.parametrize("args", [["--debug", "build"], ["-x", "run"], ["--log-level=debug"]])
def test_main_refuses_a_leading_flag(
    sandbox: list, args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_dbt.main(args) == 1
    assert not sandbox
    out = capsys.readouterr().out
    assert out.startswith("refused: start with a dbt command")
    assert args[0].split("=")[0] in out


@pytest.mark.parametrize("flag", ["--version", "--help"])
def test_main_allows_version_and_help_first(sandbox: list, flag: str) -> None:
    assert run_dbt.main([flag]) == 0
    ((command, _env),) = sandbox
    assert command[1:] == [flag]


def test_main_refuses_another_target(
    sandbox: list, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    read: list[int] = []
    monkeypatch.setattr(run_dbt, "target", lambda: ("TEST_SANDBOX", "PUBLIC"))
    monkeypatch.setattr(run_dbt, "connection_entry", lambda: read.append(1) or dict(ENTRY))
    assert run_dbt.main(["debug"]) == 1
    assert not sandbox and not read
    assert "PUBLIC" not in capsys.readouterr().out


def test_main_hides_a_reader_error(
    sandbox: list, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def broken() -> dict:
        raise ValueError("/Users/someone/.snowflake/connections.toml: bad token=abc")

    monkeypatch.setattr(run_dbt, "connection_entry", broken)
    assert run_dbt.main(["debug"]) == 1
    assert capsys.readouterr().out == "could not read the named connection (ValueError)\n"
    assert not sandbox
