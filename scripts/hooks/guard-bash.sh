#!/usr/bin/env bash
# Claude Code PreToolUse hook for Bash. Exit code 2 blocks the command and shows the
# message to Claude. It backs up AGENTS.md's hard rules; it is not a full sandbox.
input="$(cat)"

block() { echo "Blocked by scripts/hooks/guard-bash.sh: $1" >&2; exit 2; }

# Never push straight to main or dev; they change only through PRs.
# The one exception is creating them on GitHub for the first time (P0-T1 Part A):
# a push is allowed only while origin has no such branch yet.
for b in main dev; do
  if echo "$input" | grep -Eq "git push[^\"]*([[:space:]]|:)$b([[:space:]]|\"|\$)"; then
    if git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse -q --verify "refs/remotes/origin/$b" >/dev/null 2>&1; then
      block "push to $b. Open a PR from a task branch instead."
    fi
  fi
done
# No force pushes (force-with-lease on your own task branch is allowed).
if echo "$input" | grep -Eq 'git push[^"]*(--force([[:space:]]|"|$)|[[:space:]]-f([[:space:]]|"|$))'; then
  block "force push. Use --force-with-lease on your own task branch if you must."
fi
# Never read secrets into the conversation.
if echo "$input" | grep -Eq '(cat|less|more|head|tail|bat|grep|sed|awk|strings|xxd)[^"]*(\.snowflake/|(^|[[:space:]/])\.env([[:space:]]|"|$))'; then
  block "reading a secrets file. Check that keys exist with make doctor instead."
fi
# Never force-add private files.
if echo "$input" | grep -Eq 'git add[^"]*(-f|--force)[^"]*\.private'; then
  block "adding .private/ to git."
fi
# The pre-commit hook's escape hatch is Itay's alone. Block any assignment to it
# (as a prefix, after export or after env); merely mentioning the name is fine.
if echo "$input" | grep -Eq '(^|[^A-Za-z0-9_])ALLOW_PROTECTED_COMMIT='; then
  block "setting ALLOW_PROTECTED_COMMIT. It is Itay's escape hatch, not an agent's."
fi
exit 0
