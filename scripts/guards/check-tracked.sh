#!/usr/bin/env bash
# Fails if anything private or secret is tracked by git. Runs in CI and in make gate-p0.
set -euo pipefail
bad="$(git ls-files | grep -E '^\.private/|(^|/)\.env($|\.)|\.(p8|pem|key)$' | grep -v '\.env\.example$' || true)"
if [[ -n "$bad" ]]; then
  echo "Tracked files that must never be in git:" >&2
  echo "$bad" >&2
  exit 1
fi
echo "OK: nothing private or secret is tracked."
