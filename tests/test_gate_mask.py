"""The gate report's masking (issue #19): nothing that names the Snowflake user, role, warehouse or
account may reach the committed docs/phases/P0-gate.md, even when sign-in fails.

These tests need no Snowflake: they use fake values and a fake connection.
"""

import pytest
from gates import gate_p0

USER, ROLE, WAREHOUSE = "FAKEUSER42", "FAKE_ROLE_42", "FAKE_WH_42"


@pytest.fixture(autouse=True)
def clean_known() -> None:
    gate_p0.KNOWN.clear()


def test_masks_setting_lines() -> None:
    text = gate_p0.redact(f"user: {USER}\nrole = {ROLE}\nwarehouse: {WAREHOUSE}\nschema: S")
    for value in (USER, ROLE, WAREHOUSE):
        assert value not in text
    assert "schema: S" in text


def test_masks_quoted_names_in_errors() -> None:
    text = gate_p0.redact(f"Role '{ROLE}' specified in the connect string is not granted")
    assert ROLE not in text


def test_masks_login_url_query_strings() -> None:
    url = (
        "error sending request for url (https://zz9.east-us-2.azure.snowflakecomputing.com"
        f"/session/v1/login-request?warehouse={WAREHOUSE}&roleName={ROLE})"
    )
    text = gate_p0.redact(url)
    for value in (ROLE, WAREHOUSE, "zz9"):
        assert value not in text


def test_learns_live_names_and_masks_them_anywhere() -> None:
    class Cursor:
        def execute(self, sql: str) -> "Cursor":
            return self

        def fetchone(self) -> tuple[str, str, str]:
            return USER, ROLE, WAREHOUSE

    class Conn:
        def cursor(self) -> Cursor:
            return Cursor()

    gate_p0.KNOWN.extend(gate_p0.live_names(Conn()))
    text = gate_p0.redact(f"signed in as {USER.lower()} with {ROLE} on {WAREHOUSE}")
    for value in (USER, ROLE, WAREHOUSE):
        assert value.lower() not in text.lower()


def test_sf_ping_masks_sign_in_errors() -> None:
    """scripts/sf/ping.py prints a failed sign-in as one masked line (deferred from #17)."""
    from sf import ping

    error = RuntimeError(
        "error sending request for url (https://zz9.east-us-2.azure.snowflakecomputing.com"
        f"/session/v1/login-request?warehouse={WAREHOUSE}&roleName={ROLE}): "
        f"Role '{ROLE}' specified in the connect string is not granted"
    )
    text = ping.masked(error)
    for value in (ROLE, WAREHOUSE, "zz9"):
        assert value not in text
    assert text.startswith("RuntimeError: ")
