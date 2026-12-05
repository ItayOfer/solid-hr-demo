# ADR-005 Tableau's sign-in to Snowflake: the order we try

- **Status:** Accepted, 2026-12-02 (result recorded in P0-T6)
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** A2.1, A2.2
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

The owner's Snowflake user requires MFA through an authenticator app, and Tableau can't answer a phone prompt. Tableau Cloud alone doesn't include Tableau Desktop, and Tableau's key-pair sign-in to Snowflake needs a data source published from Desktop.

## Options, in the order we try them

1. **A Snowflake programmatic access token** entered as the password in Tableau Cloud's Snowflake connection.
2. **OAuth sign-in** in the browser, if Tableau Cloud offers it for this Snowflake account.
3. **Key-pair sign-in** through a separate Tableau Desktop.
4. **Our own connector:** build the extract in Python (Tableau's Hyper API) from Snowflake and publish it through Tableau's REST API, as we would for a client with an unusual setup.

## Decision

Try 1 to 4 in order at P0-T6 and stop at the first that works. Record the result here.

## Result

- **Method:** token
- On 2 December 2026, in Tableau Cloud in the browser, Itay created a Snowflake connection with Username and Password, the password being the programmatic access token from P0-T4 (ADR-010). He opened `TEST_SANDBOX.ASSIGNMENT_ITAY.ZZ_PROBE_TABLEAU` and saw its 3 rows (`alpha`, `beta`, `gamma`). This is G0 hand check 1; his screenshot is kept in `.private/`, never committed.
- Tableau Cloud's servers reached Snowflake, so no network policy blocks them: options 2 to 4 were not needed.
- The probe table was dropped right after the check, by the same script that created it (`make sf-probe-tableau ACTION=drop`).

**Known limits.** The token has a limited lifetime. When it is renewed (ADR-010), the credential saved in Tableau Cloud's Snowflake connection must be updated too, or extract refreshes will fail. Tableau signs in as the owner, with the assignment's role.

## Why

The most general option first, with no extra software; the fallback still keeps one published extract as the single source of truth.

## At scale

A service user with key-pair sign-in, owned by the client's data team, and scheduled extract refreshes.
