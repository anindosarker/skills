---
name: expedition-orca
description: The expedition skill run inside the Orca app. Each runner and spec writer opens as its own Orca terminal tab in the lead's Orca workspace instead of a tmux window, so Orca's sidebar lists it as an agent. Use when the user runs /expedition-orca. Not for small or single-session tasks.
argument-hint: "<discuss|plan|run|triage> [release, e.g. v0.5.x]"
disable-model-invocation: true
metadata:
  version: "2.2-orca.1"
---

# Expedition on Orca

Read the `expedition` skill (`~/.claude/skills/expedition/SKILL.md`) whole and follow it in full, with the arguments given here. `${CLAUDE_SKILL_DIR}` and `<skill>` in its text mean `~/.claude/skills/expedition`, except for the replaced scripts below. Only the transport is different: Orca terminals (the `orca` CLI) in place of tmux. Where expedition says tmux window, pane or session, read Orca terminal tab, terminal, or workspace.

## Replaced scripts

| expedition | expedition-orca |
|---|---|
| `scripts/run/runner.sh` | `~/.claude/skills/expedition-orca/scripts/run/runner.sh` |
| `scripts/run/nudge-watch.sh` | `~/.claude/skills/expedition-orca/scripts/run/nudge-watch.sh` |
| `scripts/run/name.py` | `~/.claude/skills/expedition-orca/scripts/run/name.py` |
| (none) | `scripts/run/orca_term.py`: every `orca` call of the three |

Every other script, template and reference is expedition's, not copied. The three copies read them from `~/.claude/skills/expedition` (`EXPEDITION_SKILL_DIR` overrides). What each copy changes: [TRANSPORT-DIFF.md](TRANSPORT-DIFF.md).

## Rules

- Run `run/runner.sh` and `run/name.py` from the expedition-orca folder above, never from expedition's folder: expedition's copies use tmux.
- `lead/step.py` and `run/go.py` call runner.sh through `EXPEDITION_RUNNER_SH`. It must be set in the lead's environment (start below). Unset: prefix each call `EXPEDITION_RUNNER_SH=~/.claude/skills/expedition-orca/scripts/run/runner.sh`.
- runner.sh starts the Orca `nudge-watch.sh`. A watcher that expedition's runner.sh started (tmux) uses the same pid file: once, run `runner.sh watch stop`, then `runner.sh watch start`, with the Orca runner.sh.
- New runner and spec writer tabs open with `orca terminal create` in the caller's Orca workspace (`$ORCA_WORKTREE_ID`), titled with the session name, and get `EXPEDITION_RUNNER_SH` exported.
- Registry: the same file and fields. `tmux` and `pane` hold the Orca terminal handle (`term_...`); `orca_pid` holds the pid of the tab's login process. An old tmux entry reads as a dead window: `start`, `fork` and `resume` bring it back in a new Orca tab.
- After an Orca restart the handles go stale. runner.sh and the watcher find each terminal again by its tab title (the entry name). Do not rename a runner or spec writer tab by hand.
- Drift: at start the lead runs `~/.claude/skills/expedition-orca/scripts/drift.sh`. On exit 1 it tells the owner the commits it printed and changes nothing itself.
- To clear drift: port each listed change into the Orca copy, leaving the transport code as it is, then set `BASE` to the new master commit.
- Outside an Orca terminal (`ORCA_TERMINAL_HANDLE` unset) the scripts print what to type by hand, as expedition does outside tmux.

## Start the lead

In a terminal tab of the Orca workspace (no tmux):

```
export EXPEDITION_RUNNER_SH=~/.claude/skills/expedition-orca/scripts/run/runner.sh
claude --settings '{"env":{"ENABLE_TOOL_SEARCH":"true"}}'
```

Then `/expedition-orca <stage> <release>`. A handoff's starter prompt says `/expedition ...`. In an Orca terminal the `roll-over` skill types it as `/expedition-orca ...`. When you type it by hand, use `/expedition-orca ...` with the same arguments.

## Known gaps

- A runner and a spec writer load expedition's text, not this file. A runner's roll over registers its new entry with expedition's `run/runner.sh adopt`, which records no terminal. The `roll-over` skill sets the tab title to the new name, and the Orca runner.sh and watcher then fill in that entry's handle and `orca_pid` from the tab with that title. No manual adopt is needed.
