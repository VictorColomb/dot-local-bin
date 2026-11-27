#!/usr/bin/env python3
"""
Claude Code PreToolUse hook: require explicit human approval before
`git push` can affect a protected branch (main, master, develop, prod).

Why this exists: a blanket `Bash(git push *)` allow-rule matches on the
*shape* of the command only. `git push` with no refspec pushes whatever
branch is currently checked out, so approving the shape isn't enough --
we have to resolve which branch(es) the push actually targets (from an
explicit refspec, or from the repo's current HEAD) and compare that
against the protected list before deciding.

Install:
  1. Save this file to ~/.claude/hooks/git-branch-guard.py
  2. chmod +x ~/.claude/hooks/git-branch-guard.py
  3. Register it in ~/.claude/settings.json under hooks.PreToolUse
     (see settings.snippet.json for the exact block to merge in).

Behavior:
  - Reads the PreToolUse JSON payload from stdin.
  - Only acts on Bash tool calls whose command contains a `git push`
    invocation (as a real command, not just the words appearing in a
    string/comment -- best effort via shell tokenization).
  - Resolves the target branch(es) for each `git push` found:
      * explicit refspec (branch, HEAD:branch, local:remote, +branch)
      * --delete/-d branch
      * no refspec -> current branch, resolved via
        `git -C <dir> rev-parse --abbrev-ref HEAD` in the tool's cwd
        (also tracks any `git checkout`/`git switch` earlier in the
        same compound command, so `git checkout main && git push`
        is caught even if the shell was previously on another branch)
      * --all / --mirror -> treated as "could touch a protected
        branch", always escalated
  - If any resolved target is in {main, master, develop, prod}, or if
    the command can't be safely parsed, emits a PreToolUse JSON
    decision of "ask" so Claude Code shows the user an explicit
    confirmation prompt -- regardless of any `Bash(git push *)` allow
    rule in settings.json.
  - Otherwise emits nothing and exits 0, deferring to normal
    permission rules.
"""

import json
import re
import shlex
import subprocess
import sys

PROTECTED_BRANCHES = {"main", "master", "develop", "prod"}
OPERATORS = {"&&", "||", ";", "|", "(", ")", "\n"}

# push flags that take a separate following argument (space-separated,
# not attached with '='), so we must skip their value token too.
FLAGS_WITH_SEPARATE_ARG = {"-o", "--push-option"}

# global `git` options (before the subcommand) that take a separate
# following argument.
GIT_GLOBAL_FLAGS_WITH_SEPARATE_ARG = {"-C", "-c", "--namespace"}


def tool_input_command(payload):
    if payload.get("tool_name") != "Bash":
        return None
    return (payload.get("tool_input") or {}).get("command")


def tokenize(command):
    """Tokenize a shell command, splitting on unquoted operators.
    Returns a list of segments, each a list of word tokens."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    tokens = list(lexer)

    segments = []
    current = []
    for tok in tokens:
        if tok in OPERATORS:
            if current:
                segments.append(current)
                current = []
        else:
            current.append(tok)
    if current:
        segments.append(current)
    return segments


def strip_env_assignments(tokens):
    i = 0
    while i < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
        i += 1
    return tokens[i:]


def is_git_invocation(tokens):
    if not tokens:
        return False
    prog = tokens[0]
    base = prog.rsplit("/", 1)[-1]
    return base == "git"


def get_current_branch(workdir):
    try:
        out = subprocess.run(
            ["git", "-C", workdir, "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if out.returncode == 0:
            branch = out.stdout.strip()
            return branch if branch and branch != "HEAD" else None
    except Exception:
        pass
    return None


def parse_git_segment(tokens, cwd, assumed_branch):
    """Parse one `git ...` segment. Returns:
    (kind, data) where kind is one of:
      'push'      -> data = (workdir, remote, refspecs, flags)
      'checkout'  -> data = branch or None
      'other'     -> data = None
    """
    tokens = tokens[1:]  # drop 'git'
    workdir = cwd
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t == "-C":
            if i + 1 < len(tokens):
                nextdir = tokens[i + 1]
                workdir = nextdir if nextdir.startswith("/") else f"{workdir}/{nextdir}"
            i += 2
            continue
        if t in GIT_GLOBAL_FLAGS_WITH_SEPARATE_ARG:
            i += 2
            continue
        if t.startswith("-"):
            i += 1
            continue
        break  # first non-flag token is the subcommand
    if i >= len(tokens):
        return ("other", None)

    subcmd = tokens[i]
    rest = tokens[i + 1 :]

    if subcmd == "push":
        remote = None
        refspecs = []
        flags = set()
        j = 0
        while j < len(rest):
            t = rest[j]
            if t in FLAGS_WITH_SEPARATE_ARG:
                j += 2
                continue
            if t.startswith("-"):
                flags.add(t)
                j += 1
                continue
            if remote is None:
                remote = t
            else:
                refspecs.append(t)
            j += 1
        return ("push", (workdir, remote, refspecs, flags))

    if subcmd in ("checkout", "switch"):
        # e.g. `git checkout main`, `git checkout -b new`, `git switch -c new`
        branch = None
        create = False
        for t in rest:
            if t in ("-b", "-c", "-B", "-C"):
                create = True
                continue
            if t.startswith("-"):
                continue
            branch = t
            break
        return ("checkout", branch)

    return ("other", None)


def resolve_push_targets(workdir, remote, refspecs, flags, assumed_branch):
    """Returns (target_branches: set[str], ambiguous: bool)."""
    if "--all" in flags or "--mirror" in flags:
        return (set(), True)

    is_delete = "--delete" in flags or "-d" in flags

    if not refspecs:
        if is_delete:
            return (set(), True)  # delete with no refspec is invalid/ambiguous
        # no refspec: pushes current branch
        branch = assumed_branch if assumed_branch else get_current_branch(workdir)
        if branch:
            return ({branch}, False)
        return (set(), True)

    targets = set()
    for spec in refspecs:
        s = spec[1:] if spec.startswith("+") else spec
        if ":" in s:
            local, _, remote_ref = s.partition(":")
            name = remote_ref or local
        else:
            name = s
        name = name.replace("refs/heads/", "")
        if name == "HEAD":
            branch = assumed_branch if assumed_branch else get_current_branch(workdir)
            if not branch:
                return (set(), True)
            name = branch
        if name:
            targets.add(name)
    return (targets, False)


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.exit(0)  # can't read input, don't block

    command = tool_input_command(payload)
    if not command:
        sys.exit(0)

    cwd = payload.get("cwd") or "."

    # Fast pre-filter: no point tokenizing commands with no git push in them.
    if not re.search(r"\bgit\b", command) or not re.search(r"\bpush\b", command):
        sys.exit(0)

    try:
        segments = tokenize(command)
    except Exception:
        segments = None

    if segments is None:
        emit_ask(
            "Could not safely parse this command, and it references "
            "`git` and `push`. Requires manual confirmation."
        )
        return

    assumed_branch = get_current_branch(cwd)
    hit_reasons = []

    for seg in segments:
        seg = strip_env_assignments(seg)
        if not is_git_invocation(seg):
            continue
        kind, data = parse_git_segment(seg, cwd, assumed_branch)
        if kind == "checkout" and data:
            assumed_branch = data
        elif kind == "push":
            workdir, remote, refspecs, flags = data
            targets, ambiguous = resolve_push_targets(
                workdir, remote, refspecs, flags, assumed_branch
            )
            if ambiguous:
                hit_reasons.append(
                    "`git push` with no resolvable / broad target "
                    "(e.g. --all, --mirror, or unresolvable current branch) "
                    "-- could affect a protected branch."
                )
            else:
                protected_hit = targets & PROTECTED_BRANCHES
                if protected_hit:
                    hit_reasons.append(
                        f"`git push` targets protected branch(es): "
                        f"{', '.join(sorted(protected_hit))}"
                    )

    if hit_reasons:
        emit_ask(" | ".join(hit_reasons))
        return

    # Either we found `git push` invocation(s) and none targeted a
    # protected branch, or "git" and "push" only appeared in the string
    # incidentally (e.g. in a commit message) without a real invocation.
    # Either way, nothing to guard against.
    sys.exit(0)


def emit_ask(reason):
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": (
                f"Blocked auto-approval: {reason} "
                f"Explicit confirmation is required before pushing to "
                f"main/master/develop/prod."
            ),
        }
    }
    print(json.dumps(output))
    sys.exit(0)


if __name__ == "__main__":
    main()
