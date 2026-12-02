# ADR-005 Tableau's sign-in to Snowflake: the order we try

- **Status:** Accepted (the method that worked is recorded at G0)
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** A2.1, A2.2

## Context

Itay's Snowflake user requires MFA through an authenticator app, and Tableau can't answer a phone prompt. The Tableau Cloud trial doesn't include Tableau Desktop, and Tableau's key-pair sign-in to Snowflake needs a data source published from Desktop.

## Options, in the order we try them

1. **A Snowflake programmatic access token** entered as the password in Tableau Cloud's Snowflake connection.
2. **OAuth sign-in** in the browser, if Tableau Cloud offers it for this Snowflake account.
3. **Key-pair sign-in** through the separate Tableau Desktop trial.
4. **Our own connector:** build the extract in Python (Tableau's Hyper API) from Snowflake and publish it through Tableau's REST API, as we would for a client with an unusual setup.

## Decision

Try 1 to 4 in order at P0-T6 and stop at the first that works. Record the result here.

## Result

_Filled at G0: method used, any limits._

## Why

The most general option first, with no extra software; the fallback still keeps one published extract as the single source of truth.

## At scale

A service user with key-pair sign-in, owned by the client's data team, and scheduled extract refreshes.
