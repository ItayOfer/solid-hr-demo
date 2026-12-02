#!/usr/bin/env bash
# Shows that .githooks/pre-commit blocks what it must, in a throwaway repository.
set -uo pipefail
# Never act on the caller's repository through inherited git variables.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR GIT_NAMESPACE
root="$(git rev-parse --show-toplevel)"

tmp="$(mktemp -d)" || { echo "mktemp failed" >&2; exit 1; }
[[ -n "$tmp" && -d "$tmp" ]] || exit 1
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 1
git init -q -b main
mkdir -p .githooks && cp "$root/.githooks/pre-commit" .githooks/ && chmod +x .githooks/pre-commit
g() { git -c user.name=test -c user.email=test@example.invalid "$@"; }
g commit -q --allow-empty --no-verify -m init
git config core.hooksPath .githooks

fails=0
expect() { # expect <blocked|allowed> <label>; runs `g commit` on what is staged
  local want="$1" label="$2" got
  if g commit -q -m "$label" >/dev/null 2>&1; then got=allowed; else got=blocked; fi
  if [[ "$got" == "$want" ]]; then echo "ok   $want  $label"; else echo "FAIL want $want got $got  $label"; fails=$((fails + 1)); fi
  git reset -q --hard HEAD 2>/dev/null
  git clean -qfdx -e .githooks 2>/dev/null
}

g commit -q --allow-empty -m "on main" >/dev/null 2>&1 && { echo "FAIL commit on main allowed"; fails=$((fails + 1)); } || echo "ok   blocked  commit on main"
git switch -q -c dev
g commit -q --allow-empty -m "on dev" >/dev/null 2>&1 && { echo "FAIL commit on dev allowed"; fails=$((fails + 1)); } || echo "ok   blocked  commit on dev"
git switch -q -c feat/p0-test

mkdir -p .private && echo x > .private/x && git add -f .private/x;   expect blocked ".private/x staged"
echo SECRET=1 > .env && git add -f .env;                               expect blocked ".env staged"
echo key > key.p8 && git add -f key.p8;                                expect blocked "key.p8 staged"
echo ok > notes.md && git add notes.md;                                 expect allowed "normal file on a task branch"

# A leaked file must be removable: track .env behind the hook's back, then remove it.
echo SECRET=1 > .env && git add -f .env && g commit -q --no-verify -m leak
git rm -q --cached .env;                                                expect allowed "git rm --cached .env (deletion)"

echo
if [[ "$fails" -eq 0 ]]; then echo "All pre-commit checks passed."; exit 0; fi
echo "$fails pre-commit check(s) failed." >&2
exit 1
