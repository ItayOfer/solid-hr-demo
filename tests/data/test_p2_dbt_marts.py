"""P2-T5 acceptance: the mart models and their YAML match the spec (docs/phases/P2.md). The YAML
is generated from the spec (test_dbt_yaml_is_generated in test_p2_dbt_core.py). No Snowflake."""

import pytest
from hr_datagen.spec import layer
from p2_helpers import MODELS, SCHEMA, load, model_files_problems, report, yaml_problems

pytestmark = pytest.mark.xfail(strict=True)


def test_marts_models_match_spec() -> None:
    marts = layer(load(SCHEMA), "mart")
    assert len(marts) == 13
    errors = model_files_problems(MODELS / "marts", set(marts))
    assert not errors, report(errors)


def test_marts_yaml_matches_spec() -> None:
    errors = yaml_problems(MODELS / "marts", layer(load(SCHEMA), "mart"))
    assert not errors, report(errors)
