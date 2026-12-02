#!/usr/bin/env bash
# Claude Code PreToolUse hook for Bash. Exit code 2 blocks the command and shows the
# message to Claude. It backs up AGENTS.md's hard rules; it is not a full sandbox.
# Tests: scripts/guards/test-guard-bash.sh.
input="$(cat)"

block() { echo "Blocked by scripts/hooks/guard-bash.sh: $1" >&2; exit 2; }

# Check the command itself, not its JSON wrapper, so line breaks and quotes are real.
cmd="$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)" || cmd=""
[[ -z "$cmd" ]] && cmd="$input"
has() { printf '%s\n' "$cmd" | grep -Eq -- "$1"; }

q="'"
end="([[:space:];&|)\"${q}]|\$)"   # where a word ends
before="[[:space:]:+\"${q}]"        # what may come right before a branch name
# `git`, then any global options (-C <path>, -c <key=value>, --no-pager, ...), then the subcommand.
# gitbody has no word-boundary anchor, so it can sit inside other patterns that bring their own.
gitbody='git(([[:space:]]+-[Cc][[:space:]]+[^[:space:]]+)|([[:space:]]+-[^[:space:]]+))*[[:space:]]+'
git_="(^|[^A-Za-z0-9_-])${gitbody}"

# Never push straight to main or dev; they change only through PRs. Any refspec form counts
# (dev, "dev", +dev, HEAD:dev, HEAD:refs/heads/dev). The one exception is creating them on
# GitHub for the first time (P0-T1 Part A): allowed only while origin has no such branch yet.
for b in main dev; do
  if has "${git_}push[^;&|]*${before}(refs/heads/)?${b}${end}"; then
    if git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse -q --verify "refs/remotes/origin/$b" >/dev/null 2>&1; then
      block "push to $b. Open a PR from a task branch instead."
    fi
  fi
done
# No force pushes: --force, -f (alone or combined, like -fu) or a +refspec.
# --force-with-lease on your own task branch is allowed.
if has "${git_}push[^;&|]*[[:space:]](--force|-[A-Za-z]*f[A-Za-z]*)${end}" \
  || has "${git_}push[^;&|]*[[:space:]][\"${q}]?\+[^[:space:]]"; then
  block "force push. Use --force-with-lease on your own task branch if you must."
fi
# Never skip or switch off the pre-commit hook. Short flags may be combined (-nm); the letters
# allowed beside n are git commit's own short flags, so a word like -name in a message passes.
if has "${git_}commit[^;&|]*[[:space:]](--no-verify|-[apsvqiouzm]*n[apsvqiouzm]*)${end}"; then
  block "skipping the pre-commit hook (--no-verify)."
fi
# Changing core.hooksPath (any letter case, any git config form) switches the hook off; reading
# it is fine. A value is anything after the key that is not a redirect such as 2>/dev/null.
hasi() { printf '%s\n' "$cmd" | grep -Eiq -- "$1"; }
if hasi 'core\.hookspath=' \
  || hasi "config[^;&|]*core\.hookspath[[:space:]]+[^[:space:];&|<>0-9-]" \
  || hasi "config[^;&|]*(--unset|--unset-all|--replace-all|--add|[[:space:]]set|[[:space:]]unset)[^;&|]*core\.hookspath" \
  || hasi "config[^;&|]*(--remove-section|[[:space:]]remove-section|--rename-section|[[:space:]]rename-section)[[:space:]]+core${end}"; then
  block "changing core.hooksPath. The pre-commit guard stays on; make hooks sets it."
fi
# The pre-commit hook's escape hatch is Itay's alone. Block any assignment to it
# (as a prefix, after export or after env, on any line); merely mentioning the name is fine.
if has '(^|[^A-Za-z0-9_])ALLOW_PROTECTED_COMMIT='; then
  block "setting ALLOW_PROTECTED_COMMIT. It is Itay's escape hatch, not an agent's."
fi
# Never read secrets into the conversation: .env, .env.<anything> except .env.example, and
# anything under ~/.snowflake/. Readers are the file printers plus the git subcommands that print
# file contents (git check-ignore or git status naming .env are fine).
readers="(cat|less|more|head|tail|bat|grep|egrep|rg|sed|awk|strings|xxd|od|nl|${gitbody}(show|diff|grep|log|cat-file|blame|archive))"
secret="[[:space:]/=~:\"${q}](\.snowflake/|\.env(\.[A-Za-z0-9_-]+)?${end})"
plain="${cmd//.env.example/}"
if printf '%s\n' "$plain" | grep -Eq -- "(^|[^A-Za-z0-9_-])${readers}([[:space:]][^;&|]*)?${secret}"; then
  block "reading a secrets file. Check that keys exist with make doctor instead."
fi
# Never force-add private files (-f, --force, or -f combined with other flags such as -Af).
if has "${git_}add[^;&|]*[[:space:]](--force|-[A-Za-z]*f[A-Za-z]*)[[:space:]][^;&|]*\.private"; then
  block "adding .private/ to git."
fi
exit 0
