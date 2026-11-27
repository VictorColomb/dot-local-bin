# AGENTS.md

This repo holds dotfiles under `home/`, which mirrors `$HOME`: every file is symlinked to the same relative path in `~`. `home/.local/bin/` is a flat collection of standalone quality-of-life executables; `home/.claude/` holds Claude Code settings, statusline and hooks, kept verbatim as they are in `~/.claude` (the script conventions below apply only to `.local/bin`). No build, no test suite, no package. Each file in `home/.local/bin/` is self-contained and independently runnable — there is no shared library, and scripts never source or import each other.

`README.md` holds a one-line summary per executable. Adding or removing a script means updating that table.

## Commands

```bash
mise run install                    # symlink everything under home/ into ~
mise run install <path> [<path>...] # just these, relative to home/ (file or dir)
mise run install --force            # replace existing non-linked files
```

Install symlinks per file, never whole directories, and refuses to overwrite without `--force`. Run a script directly to test it: `./home/.local/bin/pdf-watermark --help`. Python scripts resolve their own dependencies through `uv` on first run.

## Script conventions (`home/.local/bin`)

Two flavors, both marked executable (`chmod +x`) and both starting with `# -*- coding: utf-8 -*-` plus the author/copyright pair.

**Bash** — `#!/usr/bin/env bash`, then:

- `set -euo pipefail` and `IFS=$'\n\t'`
- A `## Usage: ...` / `## Options:` comment block that doubles as help text, printed by a `usage()` function that greps it back out of `$0` (`sed -n '/^##/,/^$/s/^## \{0,1\}//p' "$0"`)
- Hand-rolled `while [[ "$1" =~ ^- ... ]]; case $1 in` option loop, uppercase globals for parsed values
- Tab indentation; `# === Section ===` banners separating phases

**Python** — `#!/usr/bin/env -S uv run --script` with a PEP 723 `# /// script` inline metadata block declaring `requires-python` and `dependencies`. Prefer `typer` for the CLI (`typer.run(main)` for a single command, `typer.Typer(no_args_is_help=True)` when subcommands or richer help are wanted); `argparse` is acceptable for a script with no other dependencies to justify typer. Errors print to `stderr` and exit via `typer.Exit(<code>)` with a meaningful non-zero status. 4-space indentation.

Distinct exit codes carry meaning (e.g. `ecs-tail`: 1 bad args, 2 timeout, 3 container failure) — keep that habit.

## Commit style

`type(scope): Subject` where scope is the executable name (or `claude` for `home/.claude`), e.g. `feat(pdf-watermark): New executable`, `fix(git-amend): Stash to allow rebasing`. Repo-wide changes drop the scope.
