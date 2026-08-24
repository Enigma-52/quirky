#!/usr/bin/env bash
# Minimal Powerlevel10k-style status line for Claude Code
# Segments: directory | git branch (+dirty) | model | session spend | 5h/7d usage

export GIT_OPTIONAL_LOCKS=0

input=$(cat)

model=$(echo "$input" | jq -r '.model.display_name')
cwd=$(echo "$input" | jq -r '.workspace.current_dir')
session_cost=$(echo "$input" | jq -r '.cost.total_cost_usd // empty')
five_hour_pct=$(echo "$input" | jq -r '.rate_limits.five_hour.used_percentage // empty')
five_hour_resets_at=$(echo "$input" | jq -r '.rate_limits.five_hour.resets_at // empty')
seven_day_pct=$(echo "$input" | jq -r '.rate_limits.seven_day.used_percentage // empty')

dir=$(basename "$cwd")

# Colors (ANSI 256, rendered dim in-terminal)
RESET=$'\033[0m'
BLUE=$'\033[38;5;110m'
GREEN=$'\033[38;5;150m'
YELLOW=$'\033[38;5;222m'
RED=$'\033[38;5;174m'
MAGENTA=$'\033[38;5;182m'
GREY=$'\033[38;5;245m'

SEP="${GREY} │ ${RESET}"

# Directory segment
out="${BLUE} ${dir}${RESET}"

# Git segment
if git -C "$cwd" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  branch=$(git -C "$cwd" symbolic-ref --short HEAD 2>/dev/null || git -C "$cwd" rev-parse --short HEAD 2>/dev/null)
  if [ -n "$branch" ]; then
    if [ -n "$(git -C "$cwd" status --porcelain 2>/dev/null)" ]; then
      dirty="${YELLOW}*${RESET}"
    else
      dirty=""
    fi
    out="${out}${SEP}${GREEN} ${branch}${dirty}${RESET}"
  fi
fi

# Model segment
out="${out}${SEP}${MAGENTA}${model}${RESET}"

# Session spend segment (client-side estimate; not the account credit balance)
if [ -n "$session_cost" ]; then
  cost_fmt=$(printf '%.2f' "$session_cost")
  out="${out}${SEP}${BLUE}[\$] ${cost_fmt}${RESET}"
fi

# 5-hour rate limit segment
if [ -n "$five_hour_pct" ]; then
  five_pct=$(printf '%.0f' "$five_hour_pct")
  time_left=""
  if [ -n "$five_hour_resets_at" ]; then
    now=$(date +%s)
    diff=$(( ${five_hour_resets_at%.*} - now ))
    if [ "$diff" -gt 0 ]; then
      hrs=$(( diff / 3600 ))
      mins=$(( (diff % 3600) / 60 ))
      if [ "$hrs" -gt 0 ]; then
        time_left="  ${GREY}(resets in ${hrs}h ${mins}m)${RESET}"
      else
        time_left="  ${GREY}(resets in ${mins}m)${RESET}"
      fi
    fi
  fi
  out="${out}${SEP}${YELLOW}[5h] ${five_pct}% used${RESET}${time_left}"
fi

# 7-day rate limit segment
if [ -n "$seven_day_pct" ]; then
  week_pct=$(printf '%.0f' "$seven_day_pct")
  out="${out}${SEP}${RED}[7d] ${week_pct}% used${RESET}"
fi

printf '%s' "$out"
