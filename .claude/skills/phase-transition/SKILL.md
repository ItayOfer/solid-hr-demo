---
name: phase-transition
description: Start or close a phase exactly as docs/process/phase-transition.md says. Use when starting a new phase, checking a phase spec's readiness, or closing a phase at its gate.
argument-hint: "start P<N> | close P<N>"
disable-model-invocation: true
---

Follow `docs/process/phase-transition.md`. Argument: `$ARGUMENTS`.

## start P<N>

1. Confirm the session is fresh (Itay ran `/clear`) and you are in plan mode.
2. Read: `AGENTS.md`, `docs/traceability.md`, `.private/assignment.md`, `docs/phases/README.md`, the previous phase spec and its handoff note, `docs/gates.md` (G12's row lists the steps only Itay takes at the end), `.private/working-plan.md`.
3. Write or update `docs/phases/P<N>.md` in the structure of `P0.md`. Every task: owner agent, model, effort, paths, acceptance criteria as commands with expected results. List the gate's hand checks for Itay.
4. Spawn the **phase-auditor** for the readiness check. Fix every gap it lists and re-run it until it answers READY.
5. Show Itay the spec summary: tasks, gates, needs from him, anything you are unsure of. Wait for his go.
6. Tests first: commit the acceptance tests, failing, on `test/p<N>-acceptance`, and open one issue per task in milestone P<N>.
7. Set `docs/phases/CURRENT` to `P<N>` and add a journal line.

## close P<N>

1. Run `make gate-p<N>`; it writes `docs/phases/P<N>-gate.md`.
2. Spawn the **phase-auditor** for the exit audit, giving it the spec and the gate report only, not your summary. Fix failures and repeat until it answers PASS, or write a decision record for any criterion that can't pass.
3. Give Itay his hand checks as a numbered list, with exactly what to open and what to look for. Wait for each result.
4. When everything is green: open the closing PR `docs/p<N>-close` into `dev` with the gate report, the handoff note in `P<N>.md`, the Evidence column in `docs/traceability.md`, the release's `CHANGELOG.md` section, a journal line and `docs/phases/CURRENT` set to the next phase; after it merges, open the release PR `release: v0.N.0 <phase>` from `dev` into `main`; after Itay merges it, tag and publish the release.
5. Tell Itay the phase is closed and ask him to run `/clear` before the next phase starts.
