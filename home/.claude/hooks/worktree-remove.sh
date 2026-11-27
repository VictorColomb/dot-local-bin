#!/usr/bin/env bash
set -euo pipefail
wt=$(jq -r '.worktree_path' <<<"$(cat)")
cd "$wt"
branch=$(git branch --show-current)
main=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
cd "$main"
git worktree remove "$wt"
[ -n "$branch" ] && git branch -D "$branch"
exit 0
