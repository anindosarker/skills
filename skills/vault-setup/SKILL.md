---
name: vault-setup
description: Sets up ~/vault, a private GitHub repo that keeps Claude Code memory, the global CLAUDE.md, plans and settings, with links in their old places and a hook that syncs after every session. Also restores an existing vault on a new machine. Use when the user runs /vault-setup or asks to back up, sync, move or restore their Claude memory or settings.
---

# Vault setup

Used once per machine. It works out by itself whether to make a new vault or to clone the one the user has. The vault gets its own `sync.sh`, so nothing depends on this skill afterwards.

`SCRIPT` below is `python3 ${CLAUDE_SKILL_DIR}/scripts/vault_setup.py`. Run it exactly; do none of its work by hand. If `python3` is missing, stop and tell the user to install it.

## Steps

1. Run `SCRIPT check`. It changes nothing.
   - Output ends in `ERROR: <reason>`: tell the user what the reason says they must do. Stop. Do not log in, rename a repo or move a folder for them.
2. Show the user the lines under `message for the user:` word for word, and any `note:` line. Ask for a yes. Do nothing before the yes.
3. Run `SCRIPT apply --case <case>`, with the case that `check` printed.
4. Output ends in `OK`: reply with a short list of what was created, moved, linked and skipped. Tell the user that `~/vault/README.md` explains how to move plans or a workspace `CLAUDE.md` in. After a restore, tell them that the settings of the old machine are in `~/vault/settings/previous/`, and offer to show the difference with the live ones.
5. Output ends in `ERROR: <reason>`: fix what the reason says, or ask the user, then run step 3 again. A new run keeps the work that is done.

## Conflicts

A `conflict` line means that a file, a folder or another link sits where a link must go. Both sides are untouched.

1. Read both sides and show the user the difference.
2. Ask which side to keep, or whether to merge them.
3. Do only what the user chose. Move the other side to a backup name; never delete it.
4. Run `SCRIPT apply --case rerun`.

## Limits

- Never print a token value, and never fill in a `REDACTED` value.
- Do not copy settings from the vault over live settings. Show the difference, and change only the keys that the user picks.
