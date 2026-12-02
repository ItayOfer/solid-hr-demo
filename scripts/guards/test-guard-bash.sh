#!/usr/bin/env bash
# Feeds the Claude Code Bash guard sample commands and checks it blocks (exit 2) or allows (exit 0) each.
# The commands are only passed to the guard as JSON on stdin; none of them is run.
set -uo pipefail
# Never act on the caller's repository through inherited git variables.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR GIT_NAMESPACE
root="$(git rev-parse --show-toplevel)"
guard="$root/scripts/hooks/guard-bash.sh"

tmp="$(mktemp -d)" || { echo "mktemp failed" >&2; exit 1; }
[[ -n "$tmp" && -d "$tmp" ]] || exit 1
trap 'rm -rf "$tmp"' EXIT
git -C "$tmp" init -q
git -C "$tmp" -c user.name=test -c user.email=test@example.invalid commit -q --allow-empty -m init
git -C "$tmp" update-ref refs/remotes/origin/main HEAD
git -C "$tmp" update-ref refs/remotes/origin/dev HEAD

fails=0
check() {
  local want="$1" cmd="$2" got
  jq -n --arg c "$cmd" '{tool_input:{command:$c}}' | CLAUDE_PROJECT_DIR="$tmp" bash "$guard" >/dev/null 2>&1
  got=$?
  if [[ "$got" == "$want" ]]; then echo "ok   $want  $cmd"; else echo "FAIL want $want got $got  $cmd"; fails=$((fails + 1)); fi
}

# Blocked (exit 2)
check 2 'ALLOW_PROTECTED_COMMIT=1 git commit -m x'
check 2 'export ALLOW_PROTECTED_COMMIT=1'
check 2 'env ALLOW_PROTECTED_COMMIT=1 git commit -m x'
check 2 $'echo first line\nALLOW_PROTECTED_COMMIT=1 git commit -m x'
check 2 $'echo first line\n\tALLOW_PROTECTED_COMMIT=1 git commit -m x'
check 2 'git push origin dev'
check 2 'git push origin main'
check 2 'git push origin dev; echo ok'
check 2 $'git push origin dev\necho ok'
check 2 'git push origin HEAD:refs/heads/dev'
check 2 'git push origin HEAD:dev'
check 2 'git push origin +dev'
check 2 'git -C . push origin dev'
check 2 'git push --force origin feat/p0-t3-doctor'
check 2 'git push -f origin feat/p0-t3-doctor'
check 2 'git push origin +feat/p0-t3-doctor'
check 2 'git commit --no-verify -m x'
check 2 'git commit -n -m x'
check 2 'cat .env'
check 2 'cat .env; echo done'
check 2 'git diff --no-index /dev/null .env'
check 2 'head ~/.snowflake/connections.toml'
check 2 'git add -f .private/x'
# Found by the reviewer on the bootstrap PR (#10): quoted names, other git options, combined flags.
check 2 'git push origin "dev"'
check 2 "git push origin 'main'"
check 2 'git --no-pager push origin dev'
check 2 'git -c color.ui=never push origin dev'
check 2 'git push -fu origin feat/p0-t3-doctor'
check 2 'git commit -nm x'
check 2 'git -c core.hooksPath=/dev/null commit -m x'
check 2 'git config core.hooksPath /dev/null'
check 2 'git config --unset core.hooksPath'
check 2 'cat ".env"'
check 2 'cat .env.local'
# Found by the reviewer on the acceptance PR (#12).
check 2 'git config core.hookspath /dev/null'
check 2 'git config set core.hooksPath /dev/null'
check 2 'git config unset core.hooksPath'
check 2 'git config --remove-section core'
check 2 'git add -Af .private/x'
check 2 'git show HEAD:.env'
check 2 'true;git diff --no-index /dev/null .env'

# Allowed (exit 0)
check 0 'git config core.hooksPath'
check 0 'git config --get core.hooksPath'
check 0 'git config core.hooksPath 2>/dev/null'
check 0 'git check-ignore -q .env'
check 0 'git commit -m "handle the -name flag"'
check 0 'git status --short'
check 0 'grep ALLOW_PROTECTED_COMMIT .githooks/pre-commit'
check 0 'git push -u origin feat/p0-t3-doctor'
check 0 'git push --force-with-lease origin feat/p0-t3-doctor'
check 0 'git push -u origin docs/p0-close'
check 0 'cat .env.example'
check 0 'git add .env.example'
check 0 'git commit -m "feat(doctor): check tools"'
check 0 'ls -la'

echo
if [[ "$fails" -eq 0 ]]; then echo "All guard checks passed."; exit 0; fi
echo "$fails guard check(s) failed." >&2
exit 1
