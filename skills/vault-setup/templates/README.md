# vault

My private home for AI work files: Claude memory, plans, notes and settings.
This repo must stay private. `sync.sh` does not push to a public repo.

## Layout

```
memory/<name>/           Claude memory, one folder per workspace
plans/<name>/            plans of a workspace
workspaces/<name>/       CLAUDE.md and notes of a workspace
skills/<name>/           private skills
settings/claude/         global CLAUDE.md, and a copy of the Claude settings
settings/codex/          a copy of the Codex settings, if Codex is on the machine
settings/previous/       the settings copies from before the last move to a new machine
notes/                   everything else worth keeping
links.txt                every link into this vault
ignore.txt               optional: memory folders that stay out
sync.sh, redact.py       the sync
```

The real files live here. The place that Claude uses holds a link.

## What the sync does

`sync.sh` runs at the end of every Claude Code session, from the SessionEnd hook in `~/.claude/settings.json`:

1. A workspace with a new memory folder: the folder moves to `memory/<name>`, and a link takes its place. Only workspaces under the home folder.
2. New links go into `links.txt`. It finds links to memory, links in `~/.claude`, and the plans and `CLAUDE.md` of the folder of the session.
3. The settings of Claude and Codex are copied to `settings/`. Token values become `REDACTED`. If that fails, there is no new copy.
4. Everything except `plans/` is committed.
5. The commits are pushed, only when GitHub says that the repo is private.

If something goes wrong, the reason is in `~/vault/SYNC-PROBLEM.txt`. The file goes away after the next good sync.
To run the sync by hand: `sh ~/vault/sync.sh`

Plans are not in the sync commit, because a tool can be in the middle of its work on them. Commit them yourself:

```sh
git -C ~/vault add plans && git -C ~/vault commit -m "docs: plans" -- plans
```

The next sync pushes that commit.

## Move files in

Plans of a workspace, here `~/code/my-app`:

```sh
mkdir -p ~/vault/plans
mv ~/code/my-app/.ai/plans ~/vault/plans/my-app
ln -s ~/vault/plans/my-app ~/code/my-app/.ai/plans
echo '~/code/my-app/.ai/plans -> plans/my-app' >> ~/vault/links.txt
```

The `CLAUDE.md` of a workspace:

```sh
mkdir -p ~/vault/workspaces/my-app
mv ~/code/my-app/CLAUDE.md ~/vault/workspaces/my-app/CLAUDE.md
ln -s ~/vault/workspaces/my-app/CLAUDE.md ~/code/my-app/CLAUDE.md
echo '~/code/my-app/CLAUDE.md -> workspaces/my-app/CLAUDE.md' >> ~/vault/links.txt
```

The last line of each block is what brings the link back on a new machine.
If the workspace is a git repo, add the link to its `.gitignore`: it works on your machine only.

## links.txt

One link per line: `<place> -> <path in the vault>`. `~` is the home folder. `{home}` is the home folder in the way Claude writes it in a folder name, so the list also works under another user name.

If you delete or rename something in the vault, fix its line too. The sync adds lines, but it does not remove them.

## ignore.txt

One pattern per line. A memory folder stays out of the vault when its folder name in `~/.claude/projects` matches. This line keeps out every workspace with `my-app` in its path:

```
*my-app*
```

## New machine

1. Install [Claude Code](https://claude.com/claude-code), git, python3 and [gh](https://cli.github.com). Run `gh auth login`.
2. Install the skill: `npx skills add anindosarker/skills --skill vault-setup --global`
3. In Claude Code, run `/vault-setup`. It clones this repo, recreates the links and adds the hook.
4. The settings of the old machine are in `settings/previous/`. Copy what you want from there by hand. Fill in each `REDACTED` value yourself.

Workspaces that are not on the machine yet are skipped. Run `/vault-setup` again when they are there.

Two machines at the same time: before you work on one, run `git -C ~/vault pull --rebase --autostash`. The sync does not pull.

## Rules

- No login files: `~/.claude.json`, `~/.claude/.credentials.json`, `~/.codex/auth.json`, or any file with a key.
- No session transcripts.
- Tokens are removed from the settings copies only. Do not write a token in memory, plans or notes.
- Never make this repo public. The history keeps everything.
