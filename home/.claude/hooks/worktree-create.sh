#!/usr/bin/env bash
# Create worktrees in ~/Documents/worktrees/<repo-name>/<worktree-name>
set -euo pipefail
input=$(cat)
name=$(jq -r '.name' <<<"$input")
cwd=$(jq -r '.cwd' <<<"$input")
repo_root=$(cd "$cwd" && git rev-parse --show-toplevel)
dir="$HOME/Documents/worktrees/$(basename "$repo_root")/$name"
mkdir -p "$(dirname "$dir")"
cd "$repo_root"
git worktree add -b "worktree-$name" "$dir" HEAD >&2

# Honor .worktreeinclude: copy gitignored files matching its patterns
if [[ -f .worktreeinclude ]]; then
  git ls-files -z --others --ignored --exclude-from=.worktreeinclude \
    | git check-ignore -z --stdin \
    | xargs -0 -r cp --parents -t "$dir" >&2 || true
fi
echo "$dir"
