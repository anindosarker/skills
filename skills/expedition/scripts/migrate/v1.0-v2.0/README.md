# Migration v1.0 to v2.0

Moves one release that is in work from flat spec files and tracker statuses to spec folders, task files and the status file.

## Who needs it

A release folder that has no `status/data/status.json`. Every command refuses such a release with one line that names this guide. After this step, run the next one, [../v2.0-v2.1/README.md](../v2.0-v2.1/README.md): each guide names the next step, and the guide of the last step has the checks for the end of the chain. [../../../reference/migrate.md](../../../reference/migrate.md) lists the steps.

## The folder before this step

- No `status/` folder with a status file. The status of a milestone is its mark in the grid file `status/sprints.md` (`·` not started, `[ ]` running, `[~]` waiting, `[x]` merged, `[!]` stopped) and the `Status:` line of its tracker, for example `Status: done (4f2c9a1)`.
- Each spec is one flat file `plan/specs/NN-<slug>.md`, not a folder. Its milestones are `### Milestone: <name>` blocks, each with a `- Files owned:` line and task lines `- Task N: <title>. Checks: <checks>`. There are no task files.
- `queue.md` is a kanban board of cards in the lanes Open, Decided, Later, Dropped and Autofix (`- [ ] **Q30** <title>`), and `decisions.md` is a kanban board of cards in the lanes To do, In progress and Done.
- An epic file `plan/epics/E<n>.md` has no front matter; its lines `Decisions:`, `Specs:` and `Starts:` are under its title.

## Before you start

- The plan folder has no uncommitted change.
- No milestone is running. The command refuses otherwise; a builder in the middle of a milestone holds the earlier text.
- Run no other command of the skill on the release before the chain is done. `sprints/check.py`, `status/report.py`, `status/progress.py` and `status/status.py` refuse the release; they run after the last step that [../../../reference/migrate.md](../../../reference/migrate.md) lists. Each step checks itself with its own `--dry-run` or `--check`.

## The commands

`<skill>` is the skill's folder. Run from the project folder.

```
python3 -I <skill>/scripts/migrate/v1.0-v2.0/format.py <release> --dry-run
python3 -I <skill>/scripts/migrate/v1.0-v2.0/format.py <release>
```

The dry run prints one line per spec and the counts, and writes nothing. `--force` runs it while a milestone is running; use it only when that builder has been told.

## What it changes

- Each spec `plan/specs/NN-<slug>.md` moves to `plan/specs/NN-<slug>/NN-<slug>.md`; every link to it in the release folder follows.
- In each spec, the old milestone blocks become a task list, numbered milestones and one task file per old task line, with its checks as a Verification list. The heading `1.6 Components` becomes `1.6 Modules`, so the spec can take new work.
- `status/data/status.json` is written from the sprint grid and the trackers. A tracker loses its `Status:` line; its task lines, and a Status text that says more than a hash, stay under `## Before migration`. No line is dropped.
- Epic files get front matter; `process.md` gets `updated`; `.gitignore` keeps `status.json` in git.
- Everything is one commit.

If the command is interrupted, run it again: it finds its marker file, `status/data/.migrating`, finishes the work and commits. The result is the same as an uninterrupted run.

## How to check it worked

- The command prints the counts before and after (specs, milestones, tasks, done milestones). They are equal, or it commits nothing.
- The checks for the end of the chain, among them that every milestone of the old grid is in the output of the scripts, are in the guide of the last step that [../../../reference/migrate.md](../../../reference/migrate.md) lists.

## How to undo it

It is one commit in the repository that holds the plan folder: `git revert <that commit>`.

## Prompt for a lead session

```
The expedition skill reads only the format of the last step of its migrations. Read its CHANGELOG.md and scripts/migrate/v1.0-v2.0/README.md, then re-read SKILL.md whole.
For release <release>: if status/sprints.md has a running milestone (a [ ] cell), do not migrate now: tell me which ones run and wait for my word. Run no other command of the skill on the release until the chain of migrations is done; every other command refuses it.
Otherwise run migrate/v1.0-v2.0/format.py <release> --dry-run, read its lines, then run it without --dry-run, and check that its counts before and after are equal. Then follow scripts/migrate/v2.0-v2.1/README.md: each guide names the next step, and the guide of the last step has the checks for the end of the chain, for a release that came from format 1.0 too.
Do not stop, replace or restart any session or Workflow for this.
Report in under five lines.
```
