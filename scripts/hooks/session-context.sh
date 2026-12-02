#!/usr/bin/env bash
# Claude Code SessionStart hook: its output is added to the session's context at every
# start, resume, /clear and compaction, so the north star and the current phase are
# always in view. Tool-neutral equivalent: AGENTS.md, "Start of every session".
set -euo pipefail
root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
cd "$root"

phase="$(tr -d '[:space:]' < docs/phases/CURRENT 2>/dev/null || echo unknown)"
branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo 'no commits yet')"

echo "=== solid-hr-demo session context (scripts/hooks/session-context.sh) ==="
echo "Current phase: ${phase} (spec: docs/phases/${phase}.md) | branch: ${branch}"
echo "Before acting: read AGENTS.md, the phase spec and its predecessor's handoff note."
echo "Say in one line which phase and task you are on. Stop at gates. Never commit on main or dev."
echo
cat docs/traceability.md
echo
echo "=== Open items only Itay can provide (docs/process/needs-from-you.md) ==="
grep -E '^\| N[0-9]+ ' docs/process/needs-from-you.md | grep -E '\| open \|$' || echo "None open."
