# File structure

## The skill folder

```
expedition/
  SKILL.md  README.md  CHANGELOG.md  evals.json
  docs/         5: architecture, file-structure, statuses, dashboard, upgrading
  reference/    15: discuss, item-writing, plan, planning-guidelines, run, tick, triage, files, formats, scripts, first-run, migrate, playbooks, transport, learn
                playbooks/ (3): long-work, quick-iteration, unattended
                transport/ (2): tmux, orca
  templates/    15: plan, spec, task, epic, epic-messages, queue-item, queue-list, decision, decisions-list,
                process, tracker, unattended, runner-brief, runner-settings.json, workflow.js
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
    run/        8: runner.sh, go, name, nudge-watch.sh, guard, check, runs, quick
                transport/ (2): pick.sh, pick.py; tmux/ (2): steps.sh, steps.py; orca/ (3): steps.sh, steps.py, orca_term.py
    lead/       1: step
    dev/        2: test_skill, test_run
    migrate/    lib/ (the frozen old-format code of the migrations); v1.0-v2.0/, v2.0-v2.1/, v2.1-v2.2/, v2.2-v2.3/ (README.md, format.py each)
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
  plan/epics/E<n>.md      one epic: its start sprint, and a table of its decisions and specs
  plan/specs/NN-<slug>/   one spec, with its task files in tasks/
  run/trackers/           the run notes of each milestone
  run/handoffs/           notes for the next session
  run/quick.json          the small changes: what was asked, the commit, and your answer
  run/unattended.md       the last unattended run: your limits, what was decided for you, what waits for you
  status/data/status.json the status of everything, and the sprint of each milestone
  status/data/runs.json   the live state of each build (its step, the statuses of its tasks, the id of its merge commit); not in git
  status/index.html       the dashboard page, generated
```
