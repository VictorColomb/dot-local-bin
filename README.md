# dotfiles

Personal dotfiles and quality-of-life executables. The `home/` directory mirrors
`$HOME`: each file under it is symlinked to the same relative path in `~`.

## 📁 Layout

- `home/.local/bin/`: executables, listed below
- `home/.claude/`: Claude Code `settings.json`, `statusline-command.sh` and the
  `hooks/` it references (`worktree-create.sh`, `worktree-remove.sh`,
  `git-branch-guard.py`)

## 🔧 Executables (`~/.local/bin`)

| Executable | Summary |
| --- | --- |
| `cloudwatch-tail` | Tail a CloudWatch log group/stream, stripping the timestamp prefix; optionally filter JSON output with a jq expression |
| `cloudwatch-widget-png` | Render a CloudWatch metric widget JSON definition into a PNG image |
| `ecr-build-push` | Build a Docker image, push it to ECR (tagged with the current git SHA), register a new ECS task definition revision, and optionally update an ECS service |
| `ecs-tail` | Tail the CloudWatch logs of all containers in a running ECS task and wait for it to finish, reporting each container's exit code |
| `elasticache-password` | Generate a short-lived IAM-authenticated password for an ElastiCache Valkey cluster |
| `gh-diff-pr` | Show what changed in a GitHub PR since your last review, as a `git range-diff` against the PR's base branch |
| `gh-pr-automerge` | Watch a GitHub PR's checks and merge it via the async merge API once they're all green |
| `git-amend` | Amend the latest commit in-place, or create a fixup commit for an older ref and immediately autosquash it |
| `git-main` | Switch to the main branch, pull the latest changes, and prune stale local branches |
| `git-wt` | Interactively create, open, or delete git worktrees using fzf; opens the result in Zed or VS Code |
| `pdf-watermark` | Overlay a diagonal semi-transparent text watermark on every page of a PDF |
| `pg-delete-from-table` | Delete all rows from a PostgreSQL table in configurable batches, with optional primary-key range bounds |
| `pg-update-table` | Set a column to a fixed value across an entire PostgreSQL table in configurable batches, with optional primary-key range bounds |
| `redrive-dynamodb-lambda` | Replay current DynamoDB table items to a Lambda function as synthetic stream INSERT events, with partition-key/sort-key filtering and dry-run support |
| `valkey-flush` | Scan an ElastiCache Valkey cluster and delete all keys whose name matches a regex, with dry-run support |

## ⬇️ Install

- Install [mise]
- Install [uv]

```shell
mise run install                           # everything under home/
mise run install .claude                   # a directory
mise run install .local/bin/git-wt         # a single file
mise run install --force                   # replace existing files in ~
```

Files are symlinked one by one, so unrelated files already in `~/.claude/hooks`
etc. are left alone. Without `--force`, install refuses to replace an existing
file that isn't already linked to this repo.

## 🏗️ Development

### New executable

Create a new file in `home/.local/bin/`, add a shebang at the top of it and make it executable.

```shell
cat >home/.local/bin/my-new-executable <<EOF
#!/usr/bin/env bash
EOF

chmod +x home/.local/bin/my-new-executable
git add home/.local/bin/my-new-executable
```

[mise]: https://mise.jdx.dev
[uv]: https://docs.astral.sh/uv
