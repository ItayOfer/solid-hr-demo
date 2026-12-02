#!/usr/bin/env bash
# Claude Code PreToolUse hook for Bash. Exit code 2 blocks the command and shows the
# message to Claude. It backs up AGENTS.md's hard rules; it is not a full sandbox.
input="$(cat)"

block() { echo "Blocked by scripts/hooks/guard-bash.sh: $1" >&2; exit 2; }

# Check the command itself, not its JSON wrapper, so line breaks and quotes are real.
cmd="$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)" || cmd=""
[[ -z "$cmd" ]] && cmd="$input"
has() { printf '%s\n' "$cmd" | grep -Eq -- "$1"; }

q="'"
end="([[:space:];&|)\"${q}]|\$)"                       # where a word ends
git_='(^|[^A-Za-z0-9_-])git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+'

# Never push straight to main or dev; they change only through PRs. Any refspec form
# counts (dev, +dev, HEAD:dev, HEAD:refs/heads/dev). The one exception is creating them
# on GitHub for the first time (P0-T1 Part A): allowed only while origin has no such branch.
for b in main dev; do
  if has "${git_}push[^;&|]*[[:space:]:+](refs/heads/)?${b}${end}"; then
    if git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse -q --verify "refs/remotes/origin/$b" >/dev/null 2>&1; then
      block "push to $b. Open a PR from a task branch instead."
    fi
  fi
done
# No force pushes: --force, -f or a +refspec. --force-with-lease on your own task branch is allowed.
if has "${git_}push[^;&|]*[[:space:]](--force|-f)${end}" || has "${git_}push[^;&|]*[[:space:]]\+[^[:space:]]"; then
  block "force push. Use --force-with-lease on your own task branch if you must."
fi
# Never skip the pre-commit hook.
if has "${git_}commit[^;&|]*[[:space:]](--no-verify|-n)${end}"; then
  block "skipping the pre-commit hook (--no-verify)."
fi
# The pre-commit hook's escape hatch is Itay's alone. Block any assignment to it
# (as a prefix, after export or after env, on any line); merely mentioning the name is fine.
if has '(^|[^A-Za-z0-9_])ALLOW_PROTECTED_COMMIT='; then
  block "setting ALLOW_PROTECTED_COMMIT. It is Itay's escape hatch, not an agent's."
fi
# Never read secrets into the conversation.
readers='(cat|less|more|head|tail|bat|grep|egrep|rg|sed|awk|strings|xxd|od|nl|git)'
if has "(^|[^A-Za-z0-9_-])${readers}([[:space:]][^;&|]*)?[[:space:]/=~](\.snowflake/|\.env${end})"; then
  block "reading a secrets file. Check that keys exist with make doctor instead."
fi
# Never force-add private files.
if has "${git_}add[^;&|]*[[:space:]](-f|--force)[[:space:]][^;&|]*\.private"; then
  block "adding .private/ to git."
fi
exit 0
