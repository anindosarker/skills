---
name: expedition-orca
description: Another name for the expedition skill, kept so that /expedition-orca still works. Runs the expedition skill with the same arguments; expedition picks tmux or the Orca app by itself. Use when the user runs /expedition-orca.
argument-hint: "<discuss|plan|run|triage|learn> [release, e.g. v0.5.x]"
disable-model-invocation: true
---

# Expedition (another name)

Read the `expedition` skill (`~/.claude/skills/expedition/SKILL.md`) whole and follow it in full, with the arguments given here. This skill has no rule and no version of its own.

The four files in `scripts/run/` only forward to the scripts of `expedition`, for sessions that still hold their old paths.
