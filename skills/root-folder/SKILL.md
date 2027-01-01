---
name: root-folder
description: Sets up the current folder as a root folder around one project repo. The root is a local git repo of its own with a short CLAUDE.md, a VS Code workspace file, a .gitignore, a tmp/ folder and a <repo>.worktrees/ folder. Plans go in the project repo's .ai/plans/, not in the root, unless the user asks. Use when the user runs /root-folder or asks to set up, organize or update a root folder for a project.
argument-hint: "[optional: git URL of the project repo]"
---

# Root folder

A root folder holds one project repo and everything around it. The user creates the folder and opens the agent in it. Templates: [templates/plans-in-root/](templates/plans-in-root/) and [templates/plans-in-repo/](templates/plans-in-repo/). They show the result; `my-app` stands for the project repo.

Plans go in the project repo (`<repo>/.ai/plans/`). Do not ask about it. Use `--plans root` only when the user asks for plans in the root.

## Steps

1. Arguments: `$ARGUMENTS`. A git URL: run `git clone <url>` in the current folder. If `CLAUDE.md` already names a project repo that is not there yet, clone into that name: `git clone <url> <name>`.
2. Run `python3 ${CLAUDE_SKILL_DIR}/scripts/setup_root.py scan`. It prints JSON: `repos` (each with `has_ai`), `configured_repos`, `root_has_remote`.
3. Decide:
   - `root_has_remote` true: stop. Tell the user this folder is a project repo, not a root, and to run the skill in the folder around it.
   - `configured_repos` not empty: the root is set up. Run `apply` with no flags. It adds new repos to `.gitignore` as reference repos.
   - One repo: run `apply --repo <name> --plans repo`.
   - No repo: normal for a new project. Do not ask for a URL or a name. Take the project name from the user's message; if there is none, use the root folder name in kebab-case without a trailing `-root` (`My App-Root` becomes `my-app`). Run `apply --repo <name> --init --plans repo`. It creates the project repo as an empty git repo with an init commit, which the user publishes later. Say in the reply which name was used.
   - Anything else (several repos, a back end and a front end): ask the user which repos are the project and, if there are several, which one holds the plans. Then run `apply` with one `--repo` per project repo, `--plans repo`, and `--plans-repo <name>` when there are several. Every repo not passed with `--repo` is a reference repo: `.gitignore` only.
4. `apply` is `python3 ${CLAUDE_SKILL_DIR}/scripts/setup_root.py apply ...`. Run it exactly; do none of its work by hand. It never overwrites a file, and it commits the root files to the root repo.
5. Output ends in `OK`: reply with the list of created files and the commit line. Output ends in `ERROR: <reason>`: fix what the reason says, or ask the user, then run it again.
