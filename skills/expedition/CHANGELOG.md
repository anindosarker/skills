# Changelog

One section per version of the skill, newest first. The version is `metadata.version` in the front matter of `SKILL.md`. A release folder states the format it has in `status/data/status.json` (`format`); a release with no status file is format 1.0.

## 2.2

What is new:

- Six status words: `to-do`, `in progress`, `blocked`, `done`, `backlog`, `archived`. A queue item uses `to-do`, `blocked`, `done`, `backlog` and `archived` (before: `open`, `decided`, `autofix`, `later`, `dropped`). An epic, a spec, a milestone and a task use `to-do`, `in progress`, `blocked`, `done` and `archived` (before: `not started` and `skipped` in place of `to-do` and `archived`). The owner words "record it", "later" and "drop it" stay; they set `done`, `backlog` and `archived`.
- A closed queue item has a `decider` line: `you`, `lead` or `agent`, who made the call. A command that closes an item takes `--decider`: `queue/item.py <release> D "<title>" --source Q<n> --decider you` (or `lead`), and `--move Q<n> Dropped --decider lead` or `--move Q<n> Autofix --decider agent`. Without it the command writes nothing. The status file gives a `decider` for each epic, spec, milestone and task too, worked out on each write.
- A queue item can wait for other items: `queue/item.py <release> --depends Q<n> "Q14, Q15"` writes its `depends_on` line. The scripts set it `blocked` while an item it names is not `done`, and `to-do` again after that. `queue/next.py` skips a blocked item.
- An epic whose specs are ready is `blocked`, with the reason `waits for delegate`, until the owner says `delegate`.
- The epic file `plan/epics/E<n>.md` has no `decisions:` and no `specs:` line. Its `## Ownership` table is the one copy of both.
- There is no `status/sprints.md`. The status file holds the sprint of each milestone, and `sprints/grid.py <release>` prints the grid and writes nothing.
- `status/index.html` is the dashboard page in place of the task board: six views, Dashboard, Queue, Epics, Milestones, Tasks and Sprints. Dashboard shows what waits for whom. The page loads its scripts from `status/src/`, and its data from `status/data/dashboard.data.js` and `status/data/status.data.js`; `status/data/dashboard.json` holds the same rows for an agent. `queue.data.js` is no longer written. Reference: [board/README.md](board/README.md).
- The side panel of a queue item, in the Dashboard and Queue views, shows its notes, details and options.
- `queue/list.py <release> all` counts the six status words in a release of format 2.2: one line per word with its item count.
- `plan/new_release.py` makes a new release in format 2.2.
- `plan/new_spec.py` writes the flat file `plan/specs/NN-<slug>.md` in a format 1.0 release.
- One file per decision: `decisions/D<n>-<slug>.md`, with the front matter `status`, `decider`, `source`, `epic` and `replaced_by`, the title line and a free body (bullets by default, a table or a code block where it reads better). `decisions.md` is the list of the decision files, written by the scripts. The rules: [reference/formats.md](reference/formats.md), Decision file.
- A decision has the six status words and a `decider`. `to-do`, `in progress`, `blocked` and `done` come from the status rule, `backlog` from `decisions/close.py --backlog`, `archived` from `decisions/supersede.py`, which writes `replaced_by: D<new>` into the old file and nothing into the new one. Every `queue/item.py <release> D` call takes `--decider you`, `lead` or `agent`; a run agent records a deviation it settled with `--decider agent`.
- A decision in no epic that shares a file with a running epic is `blocked`, and `to-do` again when that epic has merged. For a decision that no spec cites, the lead gives its files with `epics/overlap.py <release> D<n> --files "<files>"`.
- `decisions/close.py <release> D<n> --backlog` moves a decision to another release (before: the bullet `- Deferred to`).
- `decisions/decider.py <release> D<n> you|lead|agent` writes the decider of a decision file that has none: a decision recorded before its release moved to decision files.
- `decisions/decider.py <release> D<n> you|lead|agent --change` replaces the decider of a decision file that has one.
- The `Epic ready` message lists the blocked decisions under `**Blocked:**` (before: `**Decided, not in this epic:**`). The lead copies the ready lines and the blocked lines from `epics/overlap.py <release>`, which prints them.
- Item post rules, for a release of every format: during a discussion the lead answers in chat, and the whole item comes again only when the talk on it ended and the proposal changed, or on the new owner word `restate` (before: a repost after each reply that changed the item). Every post of an item, the first post too, passes four checks: each line is needed for this decision, what the owner needs to finish the item is in it, ASD-STE100 words in short lines, and option 2 is a different idea or there is one option. Inside an option: bullets by default, a table or a code block only where bullets do not work. Rules: [reference/discuss.md](reference/discuss.md), Item format.
- A Waits for you line under every message of the lead in a release of format 2.2: `status/waits.py <release>` prints each thing that waits for the owner (`E3 planned: delegate · D14 ready: compose · 05-04: your look`) and, after `Held:`, each decision the owner holds. An entry stays until the owner answers it; the `Epic ready` message is no longer posted once per set. The owner's `hold D<n>` is stored in the status file by `decisions/hold.py`, with `--until <id>` or a reason in words; when the id of `--until` is closed, the line says `D14: hold over, ready: compose`. The held block (`status/waits.py <release> --held`) comes in the first message of a session and with `DONE E<n>`. One push (`PushNotification`, when the session has the tool) when a run is done or blocked and when a thing starts to wait that the owner did not cause; the runner sends `NOTE <task id>: waits for the owner's look` for that. On the dashboard page a ready decision file gets the turn `you`, and a held one gets no turn. A release of format 2.1 or lower works as before. Rules: [reference/discuss.md](reference/discuss.md), Waits for you line, Hold and Push.
- `run/go.py` writes "RUN sent" only when the RUN line is in the runner's own transcript: it waits until the runner's window takes input, types the line, types it once more when it is not there, and else stops with `go E<n> stopped at step 6 (run): <reason>`; the next call does the step again. `run/runner.sh send --confirm` does that wait and check; `send` with no flag is unchanged.
- `run/runner.sh start`, `fork` and a `resume` that starts a dead session type the voice line `/caveman:ultracave` into the new window first, when it takes input, then the start prompt, and check that the prompt is in the transcript. A live window gets no voice line. `EXPEDITION_VOICE` sets the line; empty, nothing is typed and the prompt goes on the claude command line as before. The starter prompt of a lead's handoff and of a runner's roll over handoff begins with the voice line, on a line of its own; the `roll-over` skill types each line of `## Starter prompt` as its own message (before: the first line only). The skill no longer asks a session to load `caveman:ultracave` itself (D26).
- The note watcher (`run/nudge-watch.sh`) finds a new note by the session it was shown to, so side notes still arrive after the store holds 50 notes.
- Status sync, in a release of format 2.2: `status/status.py set` and `sprints/mark.py launch|wait|resume|stop` write the files and make no commit. The new `status/sync.py <release> [-m "<message>"]` commits every change under the release folder in one commit, or prints `nothing to sync`. `sprints/mark.py ... merge` and a status change that makes an epic `done` end with the sync; a session runs it before a handoff and a roll over. `status/report.py` prints `Uncommitted: <n> file(s) in the release folder: run status/sync.py <release>` while the folder has uncommitted changes. The dashboard page reloads its data every 2 seconds (before: 30). A release of format 2.1 or lower commits each status change as before. Rules: [reference/run.md](reference/run.md), Status and tasks.
- Dashboard page: a milestone chip reads M<ref> (M13.1) and a task chip T<spec>-<number> (T13-01), in all six views and the side panel; the search finds both with and without the letter. Ids, data and commands do not change (D27).
- Session names (D28): new runner and spec writer windows get the default names `<code>-<release>-R<n>` and `<code>-<release>-E<n>` (`Exp-2.1-R`, `Exp-2.1-E7`); the new `run/name.py <release> lead --apply` gives the lead `<code>-<release>-L` once; roll over keeps the form (`Exp-2.1-L` to `Exp-2.1-L2`); old names such as `v2.1.x runner3` and `v2.1.x specs E3` stay valid.
- Resume by kind (D30): `run/runner.sh resume "<window name>"` of a runner entry (`Exp-2.1-R`, `v2.1.x runner3`) does what `resume <release>` does for that runner: a live window gets `ultracode resume`, a dead one starts again on the runner's model with its brief (before: it came back on the spec writer model, without the brief). A spec writer entry and `resume <release>` work as before.
- Notes to the runner (D33): the note watcher types each `NUDGE <source>: <text>` line into the runner window of the note's release, or into the spec writer window when that release has no live runner, and never into the lead window (before: into the lead's input box, with any text the owner had half typed there). The runner handles the note or gives it to the one who does that work; what needs the lead comes as a queue item or a `NOTE`. `run/runner.sh fork` starts the watcher too, and the watcher no longer exits when the lead window is gone. A running watcher keeps the old behavior until `run/runner.sh watch stop` and `run/runner.sh watch start`.
- A done spec takes new work (D37): `plan/milestone.py add` adds work to a done spec as to a spec in progress, with and without `--decision`. `plan/task.py add` without `--milestone` is refused on a spec that has no `to-do` milestone (a done spec, or one whose milestones have all started), with a line that names `plan/milestone.py add`. The spec, its epic and the decision of the new work are `in progress` again, and `done` again when the new milestone has merged. No command makes a follow-up spec `NN.M` any more; a spec `NN.M` of a release is read as before. `--epic` of `plan/milestone.py add` is accepted and not used.
- Templates show the format (D37): each template under `templates/` holds only the parts every file of its kind has. A new task file (`plan/milestone.py add`, `plan/task.py add`) has one plain check line under `## Verification`; a `Browser:` or an `Owner:` line, the owner's quote and `## Instructions` are added by hand when the task needs them. A new spec (`plan/new_spec.py`) has no sections 1.3, 1.4, 1.5 and 1.7. `example/README.md`, Optional parts, names each optional part and the example file that shows it.
- Playbooks (D37): a playbook is a guide for one mode of work, not a rule. Two playbooks: long work (the default) and quick iteration. The list is [reference/playbooks.md](reference/playbooks.md); the playbooks are in `reference/playbooks/`. The lead reads the list at the start of a release, and on the owner's word copies a playbook's lines into `process.md`. Rules: [SKILL.md](SKILL.md), Playbooks.
- A `LEAD` line holds the session name only (D39): `run/runner.sh send` refuses a `LEAD` line whose name is not the name of the calling session, with one line that says what to send, and stores no sentence as the lead's name. The registry key `lead` keeps one entry per release under `releases`, so the lead of one release no longer overwrites the lead of another; the old form of the key stays readable, and the note watcher passes over a note shown to the lead of any release.
- Plan commits at the sync (D38): no plan script commits by itself any more. `queue/item.py`, the decision scripts, `epics/new.py`, `epics/overlap.py D<n> --files`, `plan/milestone.py add`, `plan/task.py add` and `status/status.py drop` write their files and print their lines without `; committed`. `status/sync.py <release>` commits the release folder in one commit at fixed points: `run/go.py` makes one sync, `docs(plan): <release> E<n> go`, before the RUN line (before: two commits); `sprints/mark.py ... launch` syncs first when the release folder has uncommitted changes; a milestone merge and an epic that becomes `done` sync as before. A release in work: expect no commit from a plan script and no commit of a hand edit; run `status/sync.py <release>` before a `NOTE` line about a new milestone, before a launch of a milestone the runner added itself, before a handoff and a roll over. Rules: [SKILL.md](SKILL.md), Scripts.
- Items in discussion and the label of the page (D44): the lead stores `## Details` and `## Options:` in the item file in the same turn as each post of the item, the first post and each repost; that write records no decision and changes no status. The dashboard page shows a `to-do` item that waits for the owner as "in discussion". The label "updated ..." of the page shows when the page data was last written, not the last status change.
- The page is written again after a change by hand (D44): `status/status.py <release> render` writes the dashboard page and its data from the files and changes nothing else; the lead runs it after each targeted edit of a plan file. The note watcher runs it for a release whose plan files are newer than its page data, and writes `status/data/live.data.js`, the sessions of the release and whether each is live, every 10 seconds (`NUDGE_LIVE_EVERY`).
- Epic statuses (D43, D44): an epic is `in progress` from the owner's `compose`, `blocked` only while its specs are ready and it waits for `delegate`, and `in progress` again after it until `done`; it is never `to-do` once its table has a row. Its entry in the status file and its dashboard row have a `step`: `specs`, `run starts` or `build`; the entry also has `changed`. `epics/new.py <release> E<n> <D ids> --go`, on `compose delegate`, writes `go: given` into the epic file, so that epic never waits for `delegate`.
- Live work on the page (D44): an epic in progress shows its step, its milestone counts (`1 of 2 started, 0 done`) and who works on it (`spec writer works`, `runner works`, `1 builder works`), or `no one works on it` in the color of `blocked`, from `status/data/live.data.js` that the note watcher writes; a milestone in progress shows `step: <step>`, an item whose lookup runs shows `lookup runs`, and the side panel of an epic and of a milestone shows the last change. No card shows a time. New commands: `sprints/mark.py <release> <milestone> step build|checks|review|merge` (`launch` sets `build`; `merge`, `wait` and `stop` clear it; the builder sets `checks` and the runner `merge`) and `queue/item.py <release> --lookup Q<n> on|off` (the lead, when a lookup agent starts and when its report arrives). With `status/status.py <release> render` and the third job of the note watcher (above) they keep the page live.
- Workflow stages set the step (D44): in a Workflow from `templates/workflow.js`, the first agent of the review stage runs `step review`, the verifier `step checks` and the merger `step merge` before the merge; a Workflow script copied before this shows `step: build` until the merge.

What changes for a release in work:

- A release in format 2.1 or lower has to be migrated before any other command runs on it (Old formats removed, below). Before that removal it kept its words, its epic file lines and its `status/sprints.md`, with its rules in the section Format 2.1 releases of `SKILL.md` and in `reference/old-form/format-2.1.md`.
- To use the new words and the dashboard page, migrate the release. The migration is one commit, keeps every id and every line of the item files and of the decision cards, and can be undone with `git revert`. A migrated `decided` or `dropped` item, and a migrated decision, has no `decider` line, because the files of format 2.1 do not say who made the call.
- A release of format 2.2 whose `decisions.md` is still the board is refused too (Old formats removed, below). The same migration command moves only its decisions to decision files: [scripts/migrate/v2.1-v2.2/README.md](scripts/migrate/v2.1-v2.2/README.md), A release of format 2.2 with the board.
- A session that read the skill before this version re-reads it before it creates a release or migrates one.

What stops working:

- Old formats removed (D31, D34): the scripts and the skill text read format 2.2 only. A release of format 1.0, 2.0 or 2.1, or of format 2.2 that still keeps the `decisions.md` board, is refused with one line that names its next migration guide; the three migrations take it to 2.2, in order ([reference/migrate.md](reference/migrate.md)). `status/status.py` no longer takes the old status words `not started` and `skipped`. The migrations keep their own frozen old-format code in `scripts/migrate/lib/` (`scripts/lib/board.py` moved there). Deleted: `reference/old-form/` (5 files), `templates/spec-flat.md`, `templates/queue.md`, `templates/decisions.md`, `templates/item.md` (its `Say:` block is now at the end of `templates/queue-item.md`), `example/item-examples.md`, `scripts/plan/new_fix.py` (use `plan/milestone.py add`), `scripts/queue/sync.py`, `board/swimlanes.html`, `board/swimlanes.tw.css` and `board/task-board.html`. The sections Format 2.1, 2.0 and 1.0 releases left `SKILL.md`. `63e9b2a` is the last skill commit whose scripts read the old formats; a release that must stay in an old format uses the skill at that commit.
- In a release of format 2.2, no script writes `status/sprints.md`, and `queue.data.js` is not written.
- In a release with decision files, `queue/item.py <release> D` without `--decider` is refused, and `decisions/supersede.py` writes no `- Supersedes` line into the new decision.
- Files with no reader are deleted (D31): `scripts/migrate/pre-v1.0/` (8 files) and its 7 forwarders (`scripts/migrate/decisions.py`, `epics.py`, `fixes.py`, `layout.py`, `queue.py`, `statuses.py`, `scripts/sprints/backfill_starts.py`), `scripts/plan/new_cycle.py` (use `plan/new_release.py`), and the pointer files `reference/specs.md`, `reference/example-plan.md` and `templates/root-layout.md`. Commit `c86eacc` is the last that holds them. A folder older than format 1.0 (no `plan/` folder, a `status/ownership.md` or a free-standing fix tracker `run/trackers/fix-<slug>-tracker.md`) is refused with one line: the skill does not support it.

Migration: [scripts/migrate/v2.1-v2.2/README.md](scripts/migrate/v2.1-v2.2/README.md).

## 2.1

What is new:

- Each queue item is its own file, `queue/Q<n>-<slug>.md`: front matter (`status`, `decision`, `option`), the title `# Q<n>. <title>`, `## Notes`, `## Details` and `## Options:`. `queue.md` is a plain list of the item files, written by the scripts. The commands stay `queue/item.py`, `queue/next.py` and `queue/list.py`; what each does on item files: `reference/scripts.md`.
- The task board has a Queue view: every item with its status, notes, details and options. It reads `status/data/queue.data.js`, written for a release of format 2.1.
- The item in chat is the title, `Details` and `Options:` as they are in its file, then the `Say:` block; `## Notes` is not shown. During the back and forth nothing is written to the file. The lead writes `## Details` and `## Options:` to the file when the item settles: the owner reaches a final state on it, or the talk moves to another item, or another item comes in. An item is recorded with `queue/item.py <release> D "<title>" --source Q<n> --option <n>`.
- `templates/queue-item.md` and `templates/queue-list.md` are the shapes; the example release is in format 2.1, with filled items in `example/v1.0.x/owner/queue/`.
- One command moves a release from format 2.0 to 2.1: `scripts/migrate/v2.0-v2.1/format.py <release>`, guide [scripts/migrate/v2.0-v2.1/README.md](scripts/migrate/v2.0-v2.1/README.md).
- `plan/new_release.py` makes a new release in format 2.1: a `queue.md` list and an empty `queue/` folder.
- A runner started with no `--model` and no `$EXPEDITION_RUNNER_MODEL` runs on `opus` (before: `fable`); a live runner keeps its model. `SKILL.md` says near its start that how the owner works in a release is in `process.md`, a change is a `process.md` update, and every agent follows it.

What changes for a release in work:

- Nothing has to change at once. A release in format 2.0 keeps its queue as a kanban board, and every script reads and writes it as before. Its rules: `reference/old-form/queue-board.md`; its item chat form: `templates/item.md`.
- To use item files and the Queue view, migrate the release. The migration is one commit, keeps every line of every card, and can be undone with `git revert`.
- A session that read the skill before this version re-reads it before it creates a release or migrates one.

What stops working:

- Nothing that a 2.0 release used is removed.
- In a release of format 2.1, `queue.md` is not dragged in a kanban extension and not edited by hand, and `queue/sync.py` has nothing to sync.

Migration: [scripts/migrate/v2.0-v2.1/README.md](scripts/migrate/v2.0-v2.1/README.md).

## 2.0

What is new:

- One kind of spec, always a folder: `plan/specs/NN-<slug>/NN-<slug>.md` with its task files in `tasks/`. A spec has modules (what is wanted, with the decision cite), tasks (one file each: Goals and a Verification checklist) and numbered milestones (the tasks built and merged together).
- A spec in work grows: a new piece of work is the next module, its task files and its own milestone, added with `plan/milestone.py add`. `plan/task.py add` adds one more task. A spec that is done takes nothing; later work is a new spec.
- One status file, `status/data/status.json`, holds the status of every epic, spec, milestone and task in five words: not started, in progress, blocked, done, skipped. One command reads and writes it, `status/status.py`. The sprint grid and the `status:` line of each file are copies it writes.
- A task whose only open check is the owner's own look is blocked with that reason, and shows as such.
- A release in format 2.0 has the task board at `status/index.html`, in place of the swimlane page. It reads `status/data/status.data.js`, written from the status file on every change, and reloads every 30 seconds.
- The process file starts from a short template and carries `updated`, the time its facts were last checked.
- `templates/` holds the shape of every authored file, `example/` one small release with every kind of file filled in, and `board/` the status pages.
- `SKILL.md` is short; the detail of each stage is in its own file under `reference/` (`discuss.md`, `plan.md`, `run.md`, `triage.md`), the commands in `reference/scripts.md`. `reference/planning-guidelines.md` describes the 2.0 plan file; the 1.0 text is in `reference/old-form/`.
- `plan/new_cycle.py` is now `plan/new_release.py`; the old name still runs it.
- Migrations sit in `scripts/migrate/`, one folder per version step, each with a guide.

What changes for a release in work:

- Nothing has to change at once. A release in format 1.0 is read as before, and `plan/new_spec.py` and `plan/new_fix.py` still write the earlier form there.
- To use task files and the status command, migrate the release when no milestone is running. The migration is one commit and the reports print the same before and after.
- A session that read the skill before this version re-reads it before it creates a release or migrates one.

What stops working:

- Nothing that a 1.0 release used is removed.
- In a migrated or new release, a status is no longer written into a tracker or the grid by hand or by a prompt: `sprints/mark.py` needs `--reason` for a wait or a stop and `--commit` for a merge.

Changed after the tag `expedition-v2.0`, same format:

- The runner no longer starts a Workflow for every milestone. It judges each one: a Workflow only for several builders at the same time, a second opinion, the release milestone, or a word from the lead or the owner. Every other milestone is built by one agent and merged by the runner.
- A failed Workflow stage is resumed when that is possible; a plain agent may do it otherwise.
- In discuss, the lead fills the module and the task file of a milestone it adds to a spec in progress.
- `queue/item.py` refuses a second `--bullet`.
- Owner words: `compose`, `delegate` and `compose delegate` replace `epic`, `go` and `epic go`, which stay accepted as old names.
- Messages to the owner end with a `Say:` block of lettered commands; a letter alone is the command. `Epic ready: E<n>` and `Epic planned: E<n>` have a template (`templates/epic-messages.md`) and filled examples. The `Held:` line and the `Changed:` report are gone: a waiting decision is listed under `Decided, not in this epic:`, and the lead reports nothing it fixed in its check.
- Every session of a release starts in the `caveman:ultracave` voice when that skill is installed.
- Repost rules: a reply that changes an item gets the whole item posted again, every line word for word except the lines the owner asked to change, with no rephrasing and no "unchanged" line. A reply that changes nothing in the item gets no repost: the lead answers and names the open item in one line. When a decision is recorded, lines taken from the picked option stay word for word.
- Item format: a template (`templates/item.md`) and filled items (`example/item-examples.md`). Fixed are the title and the numbered options, recommended first; the rest is free. Wording: ASD-STE100 words, caveman shortness, key details kept.
- New owner word `iterate`: the open item is decided, planned by the regular steps and sent to the runner at once, as the next module of its spec or as a new spec with its own epic. The runner chooses the moment it starts.

Migration: [scripts/migrate/v1.0-v2.0/README.md](scripts/migrate/v1.0-v2.0/README.md).

## 1.0

The skill before versions were kept. Folders older than that were moved by the scripts of `scripts/migrate/pre-v1.0/`, deleted in 2.2 (last held at commit `c86eacc`).
