#!/usr/bin/env bash
# Claude Code status line — mirrors the robbyrussell Oh My Zsh theme

input=$(cat)
cwd=$(echo "$input" | jq -r '.workspace.current_dir // .cwd')
dir=$(basename "$cwd")

# ANSI colors (dimmed-friendly)
bold=$'\033[1m'
nobold=$'\033[22m'
cyan=$'\033[36m'
blue=$'\033[34m'
red=$'\033[31m'
yellow=$'\033[33m'
grey=$'\033[37m'
reset=$'\033[0m'

# Git worktree
if git -C "$cwd" rev-parse --git-dir > /dev/null 2>&1; then
    # In a worktree, show the main worktree's directory name (first entry listed)
    main_wt=$(git -C "$cwd" worktree list --porcelain 2>/dev/null | head -1)
    [ -n "${main_wt#worktree }" ] && dir=$(basename "${main_wt#worktree }")
    # Linked worktrees have a git-dir different from the common dir
    gd=$(git -C "$cwd" rev-parse --path-format=absolute --git-dir 2>/dev/null)
    cd_=$(git -C "$cwd" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
    if [ "$gd" != "$cd_" ]; then
        wt=$(basename "$(git -C "$cwd" rev-parse --show-toplevel)")
        wt_info="${bold}${blue}wt:${nobold}${wt}${reset} "
    fi
fi

# Context window used percentage (always shown)
ctx_used=$(echo "$input" | jq -r '.context_window.used_percentage // empty')
ctx_info=""
if [ -n "$ctx_used" ]; then
    ctx_pct=$(printf '%.0f' "$ctx_used")
    ctx_info="${bold}${grey}ctx:${nobold}${ctx_pct}%${reset} "
fi

# Rate-limit usage (shown only when >= 75%)
rate_info=""
five_pct_raw=$(echo "$input" | jq -r '.rate_limits.five_hour.used_percentage // empty')
week_pct_raw=$(echo "$input" | jq -r '.rate_limits.seven_day.used_percentage // empty')

if [ -n "$five_pct_raw" ]; then
    five_pct=$(printf '%.0f' "$five_pct_raw")
    five_resets_at=$(echo "$input" | jq -r '.rate_limits.five_hour.resets_at // empty')
    five_remaining=""
    if [ -n "$five_resets_at" ]; then
        now=$(date +%s)
        secs_left=$(( five_resets_at - now ))
        if [ "$secs_left" -gt 0 ]; then
            mins_left=$(( secs_left / 60 ))
            hrs_left=$(( mins_left / 60 ))
            rem_mins=$(( mins_left % 60 ))
            if [ "$hrs_left" -gt 0 ]; then
                five_remaining="${hrs_left}h${rem_mins}m"
            else
                five_remaining="${mins_left}m"
            fi
        else
            five_remaining="0m"
        fi
    fi
    five_suffix="${five_pct}%"
    [ -n "$five_remaining" ] && five_suffix="${five_pct}%/${five_remaining}"
    if [ "$five_pct" -ge 90 ]; then
        rate_info="${rate_info}${bold}${red}5h:${nobold}${five_suffix}${reset} "
    elif [ "$five_pct" -ge 75 ]; then
        rate_info="${rate_info}${bold}${yellow}5h:${nobold}${five_suffix}${reset} "
    else
        rate_info="${rate_info}${bold}${grey}5h:${nobold}${five_suffix}${reset} "
    fi
fi

if [ -n "$week_pct_raw" ]; then
    week_pct=$(printf '%.0f' "$week_pct_raw")
    if [ "$week_pct" -ge 90 ]; then
        rate_info="${rate_info}${bold}${red}7d:${nobold}${week_pct}%${reset} "
    elif [ "$week_pct" -ge 75 ]; then
        rate_info="${rate_info}${bold}${yellow}7d:${nobold}${week_pct}%${reset} "
    else
        rate_info="${rate_info}${bold}${grey}7d:${nobold}${week_pct}%${reset} "
    fi
fi

printf "${bold}${cyan}dir:${nobold}%s${reset} %s%s%s" "$dir" "$wt_info" "$ctx_info" "$rate_info"
