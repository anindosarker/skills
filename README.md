# Skills

Agent skills for Claude Code. Each folder in `skills/` is one skill with a `SKILL.md`.

| Skill | What it does |
| --- | --- |
| [autopilot](skills/autopilot) | Hands off agreed work for unattended execution with a self-paced `/loop`. |
| [expedition](skills/expedition) | Runs long, multi-part work as a release: discuss, plan, run, triage. See its [README](skills/expedition/README.md). |
| [naming](skills/naming) | Suggests, compares and refines names for skills, repos, features and other concepts. |
| [product-video](skills/product-video) | Makes a short product intro or demo video: script, storyboard, real captures, cuts on the beat, render, mix, checks. |
| [recall](skills/recall) | Recovers facts that a new session, a handoff or a compaction left out. |
| [root-folder](skills/root-folder) | Sets up a root folder around one project repo: CLAUDE.md, workspace file, worktrees, plans, tmp. |
| [roll-over](skills/roll-over) | Rolls a full session over in place: writes a handoff, clears, restarts from it. |
| [scout](skills/scout) | Finds popular, new and trending tools, repos and libraries from many sources. |
| [vault-setup](skills/vault-setup) | Keeps Claude memory, the global CLAUDE.md, plans and settings in a private GitHub repo, with links in their old places and a sync after every session. |
| [video-script](skills/video-script) | Writes the script for a short promo or launch video: pitch, hooks, takes with character, word budget, fact gate, scores, rewrite loop. |
| [write-handoff](skills/write-handoff) | Writes a handoff doc so a fresh agent can continue the work. |

## Install

All skills, or one with `--skill <name>`:

```sh
npx skills add anindosarker/skills
```

Or clone and link the skills you want:

```sh
git clone https://github.com/anindosarker/skills.git ~/skills
ln -s ~/skills/skills/recall ~/.claude/skills/recall
```

The skills call their own scripts through `~/.claude/skills/<name>/`, so the folder must be reachable at that path.
