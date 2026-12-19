# Migration v2.2 to v2.3

Moves one release to format 2.3 (D82): the status file is the one store of the statuses, and the live state of a build is in the run file, which git ignores. The `status:` line leaves the spec, task and epic files.

## Who needs it

- A release whose `status/data/status.json` says `"format": "2.2"`. Every command but this one refuses it with one line that names this guide.
- A release in format `2.1` or lower runs the steps before this one first, from [../../../reference/migrate.md](../../../reference/migrate.md). A release of format 2.2 that still keeps the `decisions.md` board runs [../v2.1-v2.2/README.md](../v2.1-v2.2/README.md) again first: this command refuses it with one line that names that guide.

## The folder before this step

- Each spec file, task file and epic file has a `status:` line in its front matter, a copy of the status file that the scripts write.
- Each milestone in `status/data/status.json` has the keys `launched`, `step` and `commit`: that it started, the step of its build, the id of its merge commit. A milestone that builds is `in progress` or `blocked` there, and so are its tasks.
- `status/data/runs.json`, when it exists, holds the run id of each milestone (`run`, `session`, `at`).
- After each merge, `status/data/status.json` is open in git until the next commit of the release folder.

## What changes for you

- The `status:` line leaves the spec files (`plan/specs/<NN-slug>/<NN-slug>.md`), the task files (their `tasks/` folder) and the epic files (`plan/epics/E<n>.md`). Any other file under `plan/` keeps its front matter. A spec file whose front matter holds nothing else loses its front matter. Every other line stays as it was. `status/data/status.json` is the one store of the statuses: no script reads or writes the line.
- `launched`, `step` and `commit` leave the status file and go into the entry of the milestone in the run file, `status/data/runs.json`, beside `run`, `session` and `at`.
- A milestone that builds keeps its live state in the run file: its status, reason and time, and those of its tasks. The status file says `to-do` for it and its tasks until its merge, which writes `done` there. The dashboard page, `progress` and `status/status.py list` show what they showed before.
- The id of a merge commit is in the run file only, so it is on this machine only. A clone of the repository shows a done milestone with no commit id.
- A status change, a step and a task status no longer change a file that git follows. The go and the merge make the plan commits.
- The status file says `"format": "2.3"`.

## What stays

- Every id, every status, every sprint, every decision and every queue item.
- The `status` line of a decision file and of an item file, `type:` of a task file, `starts:` and `go:` of an epic file.
- Every command and every flag.

## Before you start

- A milestone may be in progress: the migration does not stop a run. It types into no window.
- Open changes of the release folder do not stop it. It commits them first, in their own commit.
- A worktree of a builder keeps its copy of the plan files as it is, `status:` lines included, until the merge. `sprints/mark.py <release> <milestone> merge --commit <sha> --worktree <path>` takes the open changes of its plan files, not the files.

## The commands

`<skill>` is the skill's folder. Run from the project folder.

```
python3 -I <skill>/scripts/migrate/v2.2-v2.3/format.py <release> --check
python3 -I <skill>/scripts/migrate/v2.2-v2.3/format.py <release>
```

The first line, on stderr, tells the session to read the skill again. `--check` prints one line per file that loses its `status:` line, one line per milestone whose values move to the run file, the milestones in build that become `to-do` in the status file, and the queue files that step 2 writes, and writes nothing.

The run, under the lock of the release folder:

1. When git does not ignore `status/data/runs.json`, it adds the ignore lines of the status renders to the repository's `.gitignore`.
2. It writes the status of each item that the blocked check changes, and `queue.md` again from the item files when the list is out of step, then commits every open change of the release folder, and that `.gitignore`: `docs(plan): <release> sync before format 2.3`. With nothing open, no commit.
3. It removes the `status:` lines, moves the values to the run file, and writes the status file of format 2.3 last.
4. It commits the release folder: `docs(plan): <release> moved to format 2.3`.

The command refuses, and writes nothing, when the release is not in format 2.2 (a second run is refused: the format is 2.3), when a release of format 2.2 still keeps the `decisions.md` board, when `status/data/runs.json` is not valid JSON, or when a spec, task or epic file is not UTF-8 (the line names the file: save it as UTF-8).

A failure after the first commit puts every file the step wrote back as it was after that commit, the run file included, and makes no second commit. Correct the cause the error line names, then run the command again.

### A merge conflict in a task file

On a few milestone branches an agent edited a `status:` line of a task file by hand. When such a branch merges after the migration, git stops with a conflict in that task file: one side has the line, the other has not. Take the side without the line, keep every other change of both sides, and go on with the merge.

A worktree made before the migration holds the same hand edit as an open change: then `sprints/mark.py <release> <milestone> merge --commit <sha> --worktree <path>` prints `not taken: <task file>: the change of <path> does not apply in the main checkout`, and the boxes the agent ticked in that file are not in the merge. Before the worktree is removed, tick the same boxes in the task file of the main checkout. The next go or merge commits it.

## How to check it worked

- `git log -2 --format=%s` in the repository of the plans prints `docs(plan): <release> moved to format 2.3`, and before it `docs(plan): <release> sync before format 2.3` when something was open.
- `grep -rn "^status:" <release folder>/plan` prints no front matter line of a spec, task or epic file. A line inside the body of a file, such as an example in a code block, stays, and so does the front matter of any other file under `plan/`.
- `git status --porcelain -- <release folder>` prints no line.
- `python3 -I <skill>/scripts/status/status.py <release> list` exits 0. Each milestone that a `would set to-do` line of `--check` named is `in progress` or `blocked` in its output, as before the step, and no other status changed. `python3 -I <skill>/scripts/status/report.py <release>` exits 0.

### A release that came from a lower format

These are the checks for the end of the chain. Run them after this step when the release started in a lower format.

- `python3 -I <skill>/scripts/sprints/check.py <release>`, `python3 -I <skill>/scripts/status/report.py <release>` and `python3 -I <skill>/scripts/status/progress.py <release>` exit 0.
- From format 1.0: every milestone of the old grid is in their output. `python3 -I <skill>/scripts/status/status.py <release> list --status blocked` shows what waits, and `python3 -I <skill>/scripts/sprints/grid.py <release>` prints the grid.
- From format 2.0: the `Queue:` line of `status/report.py` counts as many items as the board had cards.
- From format 2.1: its `Decisions:` line counts as many decisions in `decisions/` as the board had cards, and its `Queue:` line counts the items. Set the decider of each decision it lists, when you know who made the call: `python3 -I <skill>/scripts/decisions/decider.py <release> D<n> you|lead|agent`.

## How to undo it

`git revert` of the second commit (`moved to format 2.3`) brings the `status:` lines and the three keys of the status file back, and the release is in format 2.2 again. Every command but the migration refuses it again until it runs. The first commit holds work of the release and stays. The run file keeps its new values; the scripts of format 2.2 do not read them.

## Prompt for a lead session

```
The expedition skill keeps the statuses only in status/data/status.json from format 2.3 on, and the live state of a build in status/data/runs.json, which git ignores. Read its CHANGELOG.md and scripts/migrate/v2.2-v2.3/README.md, then re-read SKILL.md whole.
For release <release>: run no other command of the skill on it before this step; every other command refuses it until it is in format 2.3. Run migrate/v2.2-v2.3/format.py <release> --check, read its lines, then run it without --check. Then run status/status.py <release> list and status/report.py <release>; both exit 0. If the release came from a lower format, also run the checks of "A release that came from a lower format" in this guide.
Do not stop, replace or restart any session or Workflow for this. A milestone may build meanwhile.
Report in under five lines.
```
