"""P2-T4 acceptance: the dbt project's settings, profile, sources, staging and core models match
the spec, and its YAML is generated from it (docs/phases/P2.md). No Snowflake."""

import re

import pytest
from hr_datagen.spec import layer
from p2_helpers import (
    MODELS,
    PIPELINE,
    ROOT,
    SCHEMA,
    load,
    model_files_problems,
    report,
    sources,
    yaml_problems,
)

pytestmark = pytest.mark.xfail(strict=True)

FORBIDDEN_PROJECT_KEYS = {"schema", "+schema", "database", "+database", "store_failures"}
FORBIDDEN_PROJECT_KEYS |= {"+store_failures"}
SETTINGS = ("account", "user", "role", "warehouse")
SECRETS = ("password", "token", "private_key", "private_key_path", "private_key_passphrase")
# The whole value is one env_var() call with one argument: no default, no literal around it.
ENV_VAR = re.compile(r"^\{\{\s*env_var\(\s*['\"](\w+)['\"]\s*\)\s*\}\}$")
TARGET = re.compile(r"^\{\{\s*target\.(database|schema)\s*\}\}$")


def keys(value: object) -> set[str]:
    """Every mapping key anywhere in a parsed YAML document."""
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in keys(v)}
    if isinstance(value, list):
        return {k for v in value for k in keys(v)}
    return set()


def folder_config(project: dict, folder: str, key: str) -> object:
    """A model config for one folder: the folder's own value, else the project-wide one."""
    models = (project.get("models") or {}).get("parcelo") or {}
    value = None
    for level in (models, models.get(folder) or {}):
        for name in (key, f"+{key}"):
            if name in level:
                value = level[name]
    return value


def test_dbt_project_settings() -> None:
    project = load(PIPELINE / "dbt_project.yml")
    errors = []
    if project.get("name") != "parcelo" or project.get("profile") != "parcelo":
        errors.append("project and profile must both be named parcelo")
    for folder, materialized in (("staging", "view"), ("core", "table"), ("marts", "table")):
        if folder_config(project, folder, "materialized") != materialized:
            errors.append(f"models/{folder} must be materialized as {materialized}s")
        docs = folder_config(project, folder, "persist_docs") or {}
        if docs.get("relation") is not True or docs.get("columns") is not True:
            errors.append(f"models/{folder}: persist_docs must be on for relations and columns")
    found = keys(project) & FORBIDDEN_PROJECT_KEYS
    if found:
        errors.append(f"dbt_project.yml must not set {sorted(found)}")
    for name in ("packages.yml", "dependencies.yml"):
        if (PIPELINE / name).exists():
            errors.append(f"pipeline/{name}: no dbt packages (ADR-012)")
    for folder in ("seeds", "snapshots"):
        files = [p for p in (PIPELINE / folder).glob("**/*") if p.is_file()]
        if any(not p.name.startswith(".") for p in files):
            errors.append(f"pipeline/{folder}/ must be empty (ADR-012)")
    assert not errors, report(errors)


def test_dbt_profile_has_no_credentials() -> None:
    profile = (load(PIPELINE / "profiles.yml") or {}).get("parcelo") or {}
    outputs = profile.get("outputs") or {}
    errors = []
    if profile.get("target") not in outputs:
        errors.append("profile parcelo has no output for its target")
    for name, output in outputs.items():
        if output.get("type") != "snowflake":
            errors.append(f"output {name}: type must be snowflake")
        if output.get("database") != "TEST_SANDBOX" or output.get("schema") != "ASSIGNMENT_ITAY":
            errors.append(f"output {name}: must target TEST_SANDBOX.ASSIGNMENT_ITAY")
        for key in SETTINGS:
            if key in output and not ENV_VAR.match(str(output[key]).strip()):
                errors.append(f"output {name}: {key} must be exactly {{{{ env_var('NAME') }}}}")
        for key in SECRETS:
            if key not in output:
                continue
            match = ENV_VAR.match(str(output[key]).strip())
            if not match or not match[1].startswith("DBT_ENV_SECRET_"):
                errors.append(f"output {name}: {key} must be env_var('DBT_ENV_SECRET_…')")
    assert not errors, report(errors)


def test_staging_core_models_match_spec() -> None:
    schema = load(SCHEMA)
    errors = model_files_problems(MODELS / "staging", set(layer(schema, "stg")))
    errors += model_files_problems(MODELS / "core", set(layer(schema, "core")))
    declared = (load(MODELS / "sources.yml") or {}).get("sources") or []
    if [s.get("name") for s in declared] != ["raw"]:
        errors.append("models/sources.yml must declare exactly one source, raw")
    else:
        raw = declared[0]
        if not TARGET.match(str(raw.get("database", "")).strip()) or "database" not in str(
            raw.get("database")
        ):
            errors.append("source raw: database must be {{ target.database }}")
        if not TARGET.match(str(raw.get("schema", "")).strip()) or "schema" not in str(
            raw.get("schema")
        ):
            errors.append("source raw: schema must be {{ target.schema }}")
        tables = {t.get("name"): t for t in raw.get("tables") or []}
        want = {f"raw_{s['name']}": s["comment"] for s in sources()}
        if set(tables) != set(want):
            errors.append(f"source raw: tables {sorted(tables)} != {sorted(want)}")
        for name, comment in want.items():
            if name in tables and tables[name].get("description") != comment:
                errors.append(f"source raw: {name}'s description is not its source's comment")
    assert not errors, report(errors)


def test_staging_core_yaml_matches_spec() -> None:
    schema = load(SCHEMA)
    errors = yaml_problems(MODELS / "staging", layer(schema, "stg"))
    errors += yaml_problems(MODELS / "core", layer(schema, "core"))
    assert not errors, report(errors)


def test_dbt_yaml_is_generated(monkeypatch: pytest.MonkeyPatch) -> None:
    from hr_datagen import dbt_yaml

    monkeypatch.chdir(ROOT)
    assert dbt_yaml.main(["--check"]) == 0
