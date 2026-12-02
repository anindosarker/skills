#!/usr/bin/env bash
# Forwarder: expedition-orca is a name for the expedition skill. Sessions that hold this path
# (EXPEDITION_RUNNER_SH, a note watcher started by the old copy) run the one script of expedition.
exec bash "${EXPEDITION_SKILL_DIR:-$HOME/.claude/skills/expedition}/scripts/run/nudge-watch.sh" "$@"
