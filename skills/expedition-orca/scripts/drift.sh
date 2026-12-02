#!/usr/bin/env bash
# Drift check: commits on ~/.dotfiles master since BASE (the master commit the Orca copies were
# taken from) that change the files expedition-orca copies: expedition's run/runner.sh,
# run/nudge-watch.sh, run/name.py, and the roll-over skill. Read-only: no fetch, no edit.
# Usage: drift.sh          exit 0 and "drift: none since <BASE>", or exit 1 and "drift:" with the
#                          commit lines and the changed files (--stat)
# Env (tests): DRIFT_BASE (replaces the commit in BASE).
set -euo pipefail
base="${DRIFT_BASE:-$(tr -d '[:space:]' < "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/BASE")}"
repo="$HOME/.dotfiles"
paths=(claude/skills/expedition/scripts/run/runner.sh claude/skills/expedition/scripts/run/nudge-watch.sh
       claude/skills/expedition/scripts/run/name.py claude/skills/roll-over)
log="$(git -C "$repo" log --oneline "$base..master" -- "${paths[@]}")"
if [ -z "$log" ]; then
  echo "drift: none since $base"
  exit 0
fi
echo "drift:"
echo "$log"
git -C "$repo" diff --stat "$base" master -- "${paths[@]}"
exit 1
