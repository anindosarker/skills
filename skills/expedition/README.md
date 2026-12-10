# Expedition

Requires: tmux or the Orca app, the `claude` command, python3.

Expedition is a skill for long work that does not fit one session. It keeps the plan of a release in a folder of plain files, lets the owner decide things in conversation, and has a second session build what was decided while the conversation goes on. This page explains how it fits together. The rules the agent follows are in `SKILL.md`.

## The three roles

- The lead is the session the owner talks to. It discusses, records decisions and plans the work.
- The runner is a second session. It starts the builders, merges what they finish and reports back to the lead.
- The builders are agents the runner starts, one group per milestone. Each works on its own branch.

## How a piece of work goes from discussion to merged

1. The owner raises a remark or a problem. The lead files it as an item in the queue: one file per item, and `queue.md` lists them.
2. The lead posts the item with its details and options. The owner decides; the lead writes the item to its file and records the decision.
3. Decisions that are ready are grouped into an epic. A spec writer turns the epic into specs.
4. A spec says what is wanted in modules, lists the work as task files, and groups the tasks into milestones.
5. On the owner's `delegate`, the runner builds each milestone: a builder does the tasks and ticks each task's checks.
6. A milestone merges when its checks pass. A check that only the owner can make waits for the owner's look.
7. The decision is done when its milestones are merged. Problems found on the way come back as new queue items.

## The skill folder

```
expedition/
  SKILL.md  README.md  CHANGELOG.md  evals.json
  reference/    14: discuss, item-writing, plan, planning-guidelines, run, tick, triage, files, formats, scripts, first-run, migrate, playbooks, transport
                playbooks/ (2): long-work, quick-iteration
                transport/ (2): tmux, orca
  templates/    14: plan, spec, task, epic, epic-messages, queue-item, queue-list, decision, decisions-list,
                process, tracker, runner-brief, runner-settings.json, workflow.js
  board/        6: README.md, dashboard.html, src/ (core.js, parts.js, views.js, style.css)
  example/      31: README.md, epic-messages.md, v1.0.x/owner/ (29)
  scripts/
    lib/        9: common, status, ownership, grid, queue, decisions, specs, dashboard, sessions
    plan/       6: new_release, new_spec, milestone, task, process, find_rules
    queue/      3: item, next, list
    decisions/  4: close, supersede, hold, decider
    epics/      4: new, overlap, table, tag
    sprints/    6: check, refresh, grid, mark, swimlanes, sync_epic_sprints
    status/     6: status, sync, report, progress, waits, tokens
    run/        7: runner.sh, go, name, nudge-watch.sh, guard, check, runs
                transport/ (2): pick.sh, pick.py; tmux/ (2): steps.sh, steps.py; orca/ (3): steps.sh, steps.py, orca_term.py
    lead/       1: step
    dev/        2: test_skill, test_run
    migrate/    lib/ (the frozen old-format code of the migrations); v1.0-v2.0/, v2.0-v2.1/, v2.1-v2.2/ (README.md, format.py each)
```

- `SKILL.md` holds the rules for the agent and the skill's version; `CHANGELOG.md` says what each version changed; `evals.json` holds the test scenes of the skill.
- `reference/` has one file per stage (discuss, plan, run, triage), the examples for writing an item (`item-writing.md`), then files, formats, scripts, the first run, the migrations, the playbooks: the list `playbooks.md` and one file per playbook in `playbooks/`, and the window of a session: the shared `transport.md` and one file per tool in `transport/`.
- `templates/` has the shape of each file the agent writes; `example/` is one small release with every kind of file filled in.
- `board/` is the dashboard page; `scripts/` holds the commands that do the mechanical steps, `scripts/run/transport/` the steps on a window, one folder per tool, and `scripts/migrate/` one folder per version step, each with a guide.

## A release folder

```
.ai/plans/v0.<n>.x/<owner>/
  <release>-plan.md       goals, and one row per spec
  decisions.md            the list of the decisions, written by the scripts
  decisions/D<n>-<slug>.md one decision: its status, who made it, where it came from, and what was decided
  queue.md                the list of every item raised, written by the scripts
  queue/Q<n>-<slug>.md    one item: its status, who closed it, what it waits for, notes, details and options
  process.md              the facts of this project
  plan/epics/E<n>.md      one epic: its status, its start sprint, and a table of its decisions and specs
  plan/specs/NN-<slug>/   one spec, with its task files in tasks/
  run/trackers/           the run notes of each milestone
  run/handoffs/           notes for the next session
  status/data/status.json the status of everything, and the sprint of each milestone
  status/index.html       the dashboard page, generated
```

## The status words

There are six status words: to-do, in progress, blocked, done, backlog, archived.

- Every epic, spec, milestone and task has one of five of them: to-do, in progress, blocked, done, archived. A blocked or archived one has a short reason. These statuses are kept in one file and set by one command, so no file has to be edited to change one.
- A queue item has one of five of them: to-do, blocked, done, backlog, archived. Backlog is for a queue item only, and a queue item is never in progress. A closed item also says who made the call: you (the owner), the lead or an agent. An item that waits for other items is blocked until they are done; the scripts set that.
- An epic is in progress from the owner's `compose`: its specs are being written, then it runs. It is blocked while its specs are ready and it waits for the owner's `delegate`; after `compose delegate` it never waits.
- A decision uses all six. It is to-do when decided and in no epic, in progress in an epic, and done when its work has merged or there is nothing to run. It is blocked when it is in no epic and needs a file that a running epic changes; it is to-do again when that epic has merged. It is backlog when it moves to another release, and archived when a later decision replaces it. A decision file also says who made the call. The scripts set every status.
- `scripts/sprints/grid.py <release>` prints the grid: the milestones by sprint, with one mark for each status.

## Starting in a new project

Run `/expedition discuss` in the project. On the first run the lead shows a suggested folder layout and asks one question about where the plans should be. After that it creates the first release folder and the conversation starts. `example/` shows what a release looks like once it is in work.

Start the lead with the short tool list: `claude --settings '{"env":{"ENABLE_TOOL_SEARCH":"true"}}'`. With the value `auto` in the user settings, a session sends every tool definition, about 167, while its MCP tools are under 10 percent of the context window; the sessions that `scripts/run/runner.sh` starts get `true` from `templates/runner-settings.json` (D51).

## After a skill update

Read `CHANGELOG.md` first: it says what is new and what a release in work has to do. The scripts read a release of format 2.2 only: every command refuses a release in an older format with one line that names the guide of the next migration step. Each migration folder under `scripts/migrate/` has a guide with the commands, a way to check the result, a way to undo it, and a prompt to paste into the lead session.

## The dashboard page

A release has the dashboard page at `status/index.html`: open that file in a browser. It has six views: Dashboard, Queue, Epics, Milestones, Tasks and Sprints. Dashboard shows what waits for whom; Queue shows every queue item with its notes, details and options. Its scripts are in `status/src/`. Its data is in `status/data/`, written from the item files, the decision files and `status/data/status.json` on every change: `status.data.js` for the four plan views, and `dashboard.data.js` for Dashboard and Queue. `dashboard.json` holds the same rows for an agent to read. The page loads its data again every 2 seconds, so a status change shows at once; no plan script commits by itself (a status change too makes no commit). A commit is a checkpoint (D74): the record of a decision of the owner, the code commit of an agent (its ticked boxes and tracker lines go into it), the launch and the merge of a milestone, an epic that becomes `done`, and `scripts/status/sync.py <release> --checkpoint handoff|roll-over|refused-merge|owner`. Between two checkpoints the release folder has open changes, and no plan file gets a commit of its own. `reference/formats.md`, section Status, lists what the files hold.

The page shows live work (D44). An epic that is `in progress` shows its step (`specs`, `run starts` or `build`), its milestone counts (`1 of 2 started, 0 done`) and who works on it (`spec writer works`, `runner works`, `1 builder works`), or `no one works on it` in the color of `blocked` when no live session has it. A milestone that is `in progress` shows its step (`build`, `checks`, `review` or `merge`), and a queue item whose lookup runs shows `lookup runs`. No card shows a time; the side panel of an epic and of a milestone shows its last change. Who works comes from `status/data/live.data.js`, which the note watcher (`scripts/run/nudge-watch.sh`) writes while a window of the release is live; a missing or old file means no one works. `board/README.md`, section Live work, has the rules.
