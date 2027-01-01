# Scripts

For any session that is about to run a command of the skill: how to run them, the commands by job, then each script with what it writes and what it refuses.

## Contents
- How to run them
- The commands by job
- Each script

## How to run them

- Mechanical steps use the scripts, never hand-written files. A command typed wrong (a missing or unknown argument) prints `error:`, its usage line and one or two `Example:` lines, exit 2. The main agent calls scripts, never does a script's job by hand, and never spawns an agent only to call one (the spec writer calls `plan/new_spec.py` and `plan/milestone.py` as part of its work).
- The scripts sit in `scripts/` by subject, one job each: `plan/`, `epics/`, `sprints/`, `queue/`, `decisions/`, `status/`, `run/`, `lead/`, `dev/`, `migrate/`. `<skill>` is this skill's directory.
- `scripts/lib/` holds the code they share, loaded by file path: `common.py` (release folder lookup, file and git helpers), `ownership.py` (the ownership facts and the epic table), `grid.py` (the grid and its refresh chain), `queue.py` (the item files, the list, the blocked check and the queue page data), `decisions.py` (the decision files and their status rule), `specs.py` (spec edits), `status.py` (the status file), `dashboard.py` (the data of the dashboard page).
- Each runs as `python3 -I ${CLAUDE_SKILL_DIR}/scripts/<command> <release>`; `run/runner.sh` runs as `${CLAUDE_SKILL_DIR}/scripts/run/runner.sh`.
- Run it from the repo, a folder inside it, or a folder above it, so sessions never `cd` for the scripts and use `git -C <repo>` for git. Each script takes the git top level of the cwd when it holds `.ai/plans/<release>/`, else the one direct child folder that does, else a folder one or two levels above that does (`plan/new_release.py` looks for `.ai/plans/`). Several matches stop with a list; `--root PATH` picks one.
- Every script writes one copy of the release folder, the main checkout's, also when it is run from a milestone worktree that holds its own copy.
- Every command refuses a release of a format lower than 2.3, and a release of format 2.2 whose `decisions.md` is still a board, with one line that names the guide of the next migration step: read [migrate.md](migrate.md) then. The `migrate/` scripts sit one folder per version step, each run once on an older release folder.
- The skill's version is `metadata.version` in SKILL.md's front matter, and a release states the format it has in its status file; what each version changed and what a release in work has to do: [CHANGELOG.md](../CHANGELOG.md).
- `status/report.py` checks only the spec files linked from the `<release>-plan.md` Deliverables table. Other `NN-*.md` files are listed as `supporting:` and not checked. A tracker no milestone owns counts as citing the queue items on its first line.
- Stage inference reports discuss and run together: discuss when there are no decisions or an item is `to-do`; run when an epic is tagged and not done.

## The commands by job

- `plan/new_release.py v0.<n>.x`: a new release folder, in the format of the skill's version.
  - A release has its specs in folders and its statuses in the status file. A session that holds the text of an earlier version of this skill re-reads the skill whole before it creates a release.
- `plan/new_spec.py <release> NN <slug> "<Title>" "<scope>"`: a new spec folder, with its plan row.
- `sprints/check.py <release>`: the ownership check, after each spec is written; writes nothing.
- `epics/table.py <release> E<n> [<spec numbers>]`: the epic table, the pre-go preview; commits nothing.
- `epics/overlap.py <release> <spec numbers or D ids>`: overlap with running epics; writes nothing. `epics/overlap.py <release>`: the ready decisions of the owner (the lines of the Epic ready message), the ready decisions the lead starts, and the blocked decisions. `epics/overlap.py <release> D<n> --files "<files>"`: the files of a decision that no spec cites.
- `epics/new.py <release> E<n> <D ids> [--go]`: starts the epic file; `--go` stores the go given in advance; `--note "<text>"` appends a Notes bullet.
- `run/go.py <release> E<n> --from <lead>`: every go step in order (discuss.md, Epics, On `go`), `epics/tag.py` among them.
- `sprints/refresh.py <release>`: the refresh chain (sprints, epic tables, decision statuses, the blocked check, the page data); run by `run/go.py` and `sprints/mark.py`, by hand in Changing a decision, after a hand edit of an item file and after a migration.
- `sprints/grid.py <release>`: prints the grid from the status file; writes nothing.
- `run/runner.sh start|list|stop|send|fork|resume|adopt <release>`: the runner and spec writer windows; `list <release>` shows the entries of that release only.
- `run/name.py <release> lead --apply`: the lead gives itself its default name, once, in its first turn of a session, as soon as the release folder exists.
- `sprints/mark.py <release> <milestone> launch|wait|resume|merge|stop [--reason "<text>"] [--commit <sha>] [--worktree <path>]...`: the milestone's status, by the run's verbs; `sprints/mark.py <release> <milestone> step build|checks|review|merge`: the step of a milestone in progress.
- `plan/milestone.py add <release> <spec> "<Name>" [--decision D<n>] [--task "<title>"]... [--type feat|bug] [--files a,b]`: a piece of work in a spec: the next module, its task files and its milestone. A mid-run fix and follow-up work go the same way.
- `plan/task.py add <release> <spec> "<Title>" [--module 1.6.N] [--milestone "<name>"]`: one more task file and its pointer; it joins a milestone only while that milestone is `to-do`.
- `run/quick.py <release> add|ready|wait|go|approve|drop|list`: the quick items, small changes with no queue item and no epic ([playbooks/quick-iteration.md](playbooks/quick-iteration.md)).
- `status/status.py <release> set <id> "<status>" [--reason "<text>"]`, `get <id>`, `list [--status "<status>"] [--kind epic|spec|milestone|task]`, `render`: the only reader and writer of statuses (`status/data/status.json`, and the run file `status/data/runs.json` for a milestone in build and its tasks, D82). Ids: task `27-03`, milestone `27-collapse-shortcut`, spec `27`, epic `E11`.
- `lead/step.py <release> post|record|compose|go|done|handoff|start|news`: one step of the lead in one call (post an item, record a decision, compose an epic, the go, the report of a done epic, the handoff of the lead, the start of a fresh lead, the news of a done epic); it runs the small scripts below in their order and ends with the Waits for you list, except `news`, which prints only the `News:` blocks or `News: none` (its call also runs `status/waits.py <release>`).
- `queue/item.py <release> D|Q "<title>" [--source Q<n>] [--option <n>] [--decider you|lead|agent]`, `--move Q<n> <word> [--decider you|lead|agent]`, `--fact Q<n> "<text>"`, `--depends Q<n> "<Q ids>"`, `--lookup Q<n> on|off`: every new decision and item, every status change, fact and dependency of an item, and the mark of a running lookup. Every `D` call needs `--decider you|lead|agent`, and `agent` is accepted only without `--source`. A decision is a decision file, `decisions/D<n>-<slug>.md`. An item is an item file, `queue/Q<n>-<slug>.md`, and `queue.md` is the list of them.
- `queue/next.py <release>`: the `to-do` item with the lowest number, or `none`. `queue/list.py <release> [word] [--facts]`: the items of a lane word or a status word.
- `decisions/close.py <release> D<n> [--backlog]`: a decision with nothing to run; with `--backlog`, a decision that moves to another release.
- `decisions/supersede.py <release> D<old> D<new>`: supersede a built decision.
- `decisions/decider.py <release> D<n> you|lead|agent [--change]`: the decider of a decision file that has none; `--change` replaces an existing one.
- `decisions/hold.py <release> D<n> [--until <id> | --reason "<text>" | --off]`: the owner's hold of a decision, in the status file.
- `status/sync.py <release> [-m "<message>"] [--checkpoint handoff|roll-over|refused-merge|owner]`: one commit of every change under the release folder (the sync), at a checkpoint only (D74, D75): a call without `--checkpoint` makes no commit, also when no milestone is `in progress`. No other plan script commits by itself, except `lead/step.py handoff`, which runs this command, and the go, the launch, the merge and an epic that becomes `done` (the plan commits, [../SKILL.md](../SKILL.md), Scripts). The sync commits what the other scripts wrote.
- `status/report.py <release>`: state and gaps.
- `status/progress.py <release>`: the progress reply for the owner (formats.md, Progress reply and reports).
- `status/waits.py <release> [--new] [--skip <id>]`, `--held`: the Waits for you list under each message of the lead, and the held block.
- `status/tokens.py <release> [--days <n> | --since <YYYY-MM-DD>] [--sessions]`: the tokens of each role for each day, from the session transcripts; writes nothing.
- The runner's own: `run/runs.py` (the run id in the run file) and `run/check.py` (the wake check).
- `dev/test_skill.py install|remove <name>`, `list`: a test copy of the skill under its own name, beside the live skill, to test a branch with real sessions before it goes live (D65).
- `dev/test_run.py <name> tmux|orca [--keep]`, or `dev/test_run.py --skill <project>/.claude/skills/expedition --home <folder> tmux [--keep]`: one small release on a test copy, or on a fresh install in a project, with a real lead, spec writer and runner; one line `pass` or `fail` for each step (D65, D79).

## Each script

### plan/new_release.py

- Command: `python3 -I <skill>/scripts/plan/new_release.py v0.<n>.x [--owner X] [--root PATH]`
- Does: creates the release folder in the format of the skill's version (`metadata.version` of SKILL.md), with:
  - `<release>-plan.md` from `templates/plan.md` (`## Goals`, `## Deliverables`);
  - `decisions.md` from `templates/decisions-list.md` (an empty list) and an empty `decisions/` folder for the decision files; `queue.md` from `templates/queue-list.md` (an empty list) and an empty `queue/` folder for the item files;
  - the subfolders `plan/specs/`, `plan/epics/`, `run/trackers/`, `run/handoffs/`, `status/data/`;
  - the dashboard page, `status/index.html` from `board/dashboard.html` and `status/src/` from `board/src/`, and it prints their paths;
  - `status/data/status.json` with the skill's version as its `format`;
  - the scripts' lock file;
  - the `.gitignore` lines that ignore `status/index.html` and `status/data/*` (the run file `runs.json` too) and keep `status.json` (an older line that ignores the whole `status/data/` folder is replaced), and the line `.ai/plans/*/*/status/src/`;
  - `process.md` copied from the newest earlier release (else from `templates/process.md`, the release in its title), with `updated` set to now.
- Prints one line naming the status command
- When: a new release

### plan/new_spec.py

- Command: `python3 -I <skill>/scripts/plan/new_spec.py v0.<n>.x NN <slug> "<Title>" "<scope>"`
- Does: creates the spec folder `plan/specs/NN-<slug>/` with `NN-<slug>.md` from `templates/spec.md` (sections 1.6, 2.1 and 2.2 empty) and the folder `tasks/`, adds the row to the `<release>-plan.md` Deliverables table in order; refuses a title, scope or template citing a superseded decision
- When: each new spec

### epics/tag.py

- Command: `python3 -I <skill>/scripts/epics/tag.py v0.<n>.x E<n> <spec numbers or D ids>`
- Does: writes:
  - `- Epic: E<n>` under each spec's title line (a D id names the specs citing it);
  - the line `epic: E<n>` in the file of each decision those specs cite and each named D id, then the status rule makes it `in progress`;
  - `E<n>` in each spec's Deliverables Epic cell;
  - `starts: S<n>` in the front matter of `plan/epics/E<n>.md`: the current sprint, read from the status file ([files.md](files.md), Ownership).
- Then the status chain runs: with its `starts` value the epic is counted from its specs, no longer `waits for delegate`: `in progress` with the step `run starts` until a builder starts, then the step `build` ([formats.md](formats.md), Status). Nothing is synced into the item files: a `done` item holds its decision id only.
- An existing Epic line, tag or starts value is kept.
- Refuses a missing epic file, and a spec citing a superseded decision.
- When: run/go.py, on go

### epics/new.py

- Command: `python3 -I <skill>/scripts/epics/new.py v0.<n>.x E<n> [<D ids> [--go] | --go | --note "<text>"]`
- Does: D ids: creates `plan/epics/E<n>.md` when missing and writes one Ownership row per decision, `| D<n> <title of the decision file> |  |  |  |  |`; a rerun adds only the missing rows; refuses, writing nothing, an id with no decision file, an `archived` or `backlog` decision, a decision with the `epic` line of another epic, and one that is done with nothing to run. A `blocked` decision is accepted: the owner may put it into an epic.
- No D ids: the stub (front matter with an empty `starts` and no status line, D82; `# E<n>`, the empty Ownership table, no Notes heading); refuses an existing file.
- `--go`: writes the line `go: given` into the front matter, after `starts:`, so the epic never waits for `delegate` (D43); with no D id it adds the line to an epic file that exists and changes no row, and refuses, writing nothing, when the file does not exist. A rerun leaves one line.
- After a stub, a start or the `go` line the status chain runs, so the status file follows at once.
- `--note`: appends `- <text>` to `## Notes`, creating the section at the end.
- Each makes no commit (D38): the next plan commit takes the files
- When: D ids on `compose`, with `--go` on `compose delegate`, on `iterate` for an epic of its own and for the decisions under `Lead starts:` ([discuss.md](discuss.md), Epics, Lead starts); the stub from run/go.py; `--note` whenever a note is written

### run/go.py

- Command: `python3 -I <skill>/scripts/run/go.py v0.<n>.x E<n> --from <lead>`
- Does: runs every go step ([discuss.md](discuss.md), Epics, On `delegate`) in order: 1 tag, 2 grid (`sprints/refresh.py`), 3 epic file (the final table), 4 close the spec writer's window, 5 the next epic's stub, 6 the commit, 7 run: start the runner when `run/runner.sh list` shows none and send the RUN line with `run/runner.sh send --confirm`. It fails at the tag step when a decision of the epic's table is cited by no spec of the epic.
- Each step is skipped when already done; the grid step and the two `run/runner.sh` steps are recorded in `status/data/go.log` for that. The grid step is done when every milestone of the epic's specs has a `sprint` in the status file and `go.log` records the step.
- The commit step (D82): one commit of the release folder, `docs(plan): <release> E<n> go`: the specs, the tags, the plan rows, the decision files (every decision recorded since the last go), the queue, the epic files with their Sprint column, the next epic's stub and the status file. It comes after the last file write and before the RUN line, so the runner finds the plan in git and its first launch makes no commit. A folder with nothing to commit gets no commit and the go goes on; a call after the RUN line was sent makes no commit. A commit that git refuses stops the go with `go E<n> stopped at step 6 (commit): <reason>`, and the next call makes it. With the plans outside the repository of the code, the commit is in the repository of the plans.
- The run step: the go waits until the runner's window takes input, types the RUN line, and writes "RUN sent" and the `go.log` line only when the line is in the runner's transcript. When it is not, the go stops with `go E<n> stopped at step 7 (run): <reason>`, and the next call does the step again.
- Stops at the first failure with one line `go E<n> stopped at step <i> (<name>): <reason>`, exit 1; prints one summary line on success. A go that stops leaves its files written, and the next call goes on from them.
- `EXPEDITION_RUNNER_SH` overrides the path of `run/runner.sh` (tests point it at a stub)
- When: on go

### sprints/check.py

- Command: `python3 -I <skill>/scripts/sprints/check.py v0.<n>.x`
- Does: reads the milestone blocks of every spec in `plan/specs/`, computes the columns and each epic's critical path ([files.md](files.md), Ownership), prints the milestone and column count and one path per epic, writes nothing; errors on a shared file inside one column or a dependency cycle, naming the file and the two milestones.
- When: after each spec is written

### epics/table.py

- Command: `python3 -I <skill>/scripts/epics/table.py v0.<n>.x E<n> [<spec numbers>]`
- Does: the epic's specs are its tagged specs plus the numbers given (else, before go, the untagged specs citing its decisions), counted as E<n> and placed from the current sprint.
- It fills the Spec, Milestone and Sprint columns of the epic file's table ([formats.md](formats.md), Epic file) and prints:
  - the sprints the epic spans;
  - its critical path;
  - each pair of its specs owning the same file;
  - each Files path that does not exist yet, as `new or missing` (a new file and a typo look the same);
  - each row file no milestone of its spec owns.
- No verdict, commits nothing, exit 1 only for the errors above or an unreadable table.
- When: by the spec writer before `SPECS`

### epics/overlap.py

- Command: `python3 -I <skill>/scripts/epics/overlap.py v0.<n>.x <spec numbers or D ids>`, `... v0.<n>.x D<n> --files "<files>"`, `... v0.<n>.x`
- Does, with spec numbers or D ids: check mode, writes nothing, reports each file shared with a milestone of a running epic, exit 1 on a shared file. A D id that no spec cites is checked with the files given for it (`D14 given files: ... shared with <milestone> (E<n>)`), or prints `no spec cites it yet, files unknown`.
- Does, with `D<n> --files "a, b"`: stores the files of a decision that no spec cites yet in the status file (it replaces the list; `""` removes it), runs the status rule, writes the dashboard data, makes no commit, and prints `D14: blocked. Waits for E2, same file: <files>` or `D14: to-do, no shared file`. The files are dropped once a spec cites the decision, it has a row in an epic file, or it is no longer `to-do` or `blocked`.
- Does, with no id: writes nothing and prints `Ready:` (or `Ready: none`) with a line `- D<n>: <title>` per decision of the owner (`decider: you`, or no `decider` line) that is `to-do` with no `epic` line, no row in an epic file and no hold that is not over; then, only when a ready decision has `decider: lead` or `decider: agent`, `Lead starts:` with a line in the same shape per decision the lead starts itself ([discuss.md](discuss.md), Epics, Lead starts); then, only when a decision is blocked, `Blocked:` with a line `- D<n>: <title>. Waits for E<n>, same file.` per blocked decision.
- When: with no id after each recorded decision (the Epic hint) and in each turn on a `News:` block, or a `DONE`, `BLOCKED` or `NOTE` of the runner; `--files` when the lead records a decision whose files it knows and that no spec cites

### sprints/swimlanes.py

- Command: `python3 -I <skill>/scripts/sprints/swimlanes.py v0.<n>.x`
- Does: keeps the dashboard page of the release and its data current: `status/index.html` is a copy of `board/dashboard.html`, and `status/src/` holds copies of the files of `board/src/`; each is copied when it is missing or differs. It writes `status/data/status.data.js` and the dashboard data (`dashboard.data.js`, `dashboard.json`). It reads no grid file.
- When: the last step of `sprints/refresh.py` and `sprints/mark.py`

### sprints/refresh.py

- Command: `python3 -I <skill>/scripts/sprints/refresh.py v0.<n>.x`
- Does, under the `.ids.lock` lock, the chain of `lib/grid.py` refresh, in this order:
  1. the placement: the sprint of each milestone of a spec with an `- Epic: E<n>` line, stored in the status file; a milestone that is `in progress`, `done` or `archived`, or `blocked` after its launch, keeps its sprint;
  2. it rewrites the Sprint column of every unfinished epic's table that has a `starts` value, touching only that column;
  3. the decisions: the status rule on every decision file and `decisions.md` written again as the list;
  4. the queue: the blocked check of every item file, and `queue.md` written again;
  5. the page data (`sprints/swimlanes.py`): the status file, `status.data.js` and the dashboard data, from the live view (the run file over the status file).
- Commits nothing: the next plan commit takes `decisions.md`, `queue.md`, the item files and the changed epic files.
- Each step alone: `sprints/grid.py` (prints the grid), `sprints/sync_epic_sprints.py` (the Sprint column only)
- When: `run/go.py`, Changing a decision, after a hand edit of an item file

### sprints/grid.py

- Command: `python3 -I <skill>/scripts/sprints/grid.py v0.<n>.x`
- Does: prints the grid on stdout, built from the status file, in the shape of [formats.md](formats.md), The grid: `# <release> sprints`, an `Updated:` line, the table and the `Marks:` legend. Writes nothing.
- When: the lead on a `News:` block, or `DONE` or `BLOCKED`, the runner in its tick, any session that wants the grid

### run/runner.sh

- Command: `<skill>/scripts/run/runner.sh start|list|stop|send|fork|resume|adopt v0.<n>.x`
- A wrong `start`, `stop`, `send`, `resume`, `fork` or `adopt` prints the usage of that one command and one `Example:` line to stderr, exit 2; with no command, the line of every command.
- Does, by mode:
  - `start`: reuses the live runner of the release, resumes a dead one, or opens the next runner name (Names, below) in a new window beside the window of the lead ([transport.md](transport.md)) running the runner (opus unless `--model` or `$EXPEDITION_RUNNER_MODEL`, bypass, fixed `--session-id`, `templates/runner-settings.json`, brief).
    - Numbers are never reused; `--new` opens another beside the live one; `--new --name "<name>"` names it as given; called from a runner window it runs on that runner's model; the window name is also the `claude -n` name; the runner of a release is its newest entry that is not stopped.
    - It records the runner in `~/.claude/expedition-runners.json`.
    - It resumes a dead one with `--resume`.
    - It prints the command outside a window.
    - In a new or resumed window it types the voice line first, when the window takes input (the wait of `send --confirm`), then the start prompt, and checks that the prompt is in the transcript (typed once more when it is not; still not there: exit 1 with one line). The voice line is `EXPEDITION_VOICE`, default `/caveman:ultracave`; set empty, nothing is typed and the prompt goes on the claude command line. A session without the caveman plugin answers the voice line with an unknown-command reply and goes on. A live runner gets no voice line.
  - `list [<release>]`: entries with busy or idle, release, kind and release folder (last field); with a release, the entries of the release folder of the call only.
  - `stop`: closes the window, marks the entry stopped.
  - `send <release> "<line>"`: types `ultracode <line>` into the runner window and submits it (the RUN line `RUN E<n> <release folder> epic <epic file> from <lead>`; a runner by full window name, for example `send "Exp-2.1-R2" "LEAD <name>"`, or an old name such as `send "v0.9.x runner2" "LEAD <name>"`; a spec writer by its window name, for example `send "Exp-2.1-E7" "LEAD <name>"`).
  - A `LEAD <name>` line holds the session name only (D39): `send` checks the name with `run/name.py <release> lead --check <name>` before it types or stores anything. The name must be the title of the calling session, or the name `run/name.py <release> lead --apply` gave it. Otherwise exit 1 with one line: `a LEAD line holds the session name only: send "LEAD <title>"`, or, for a session with no name, `this session has no name: run run/name.py <release> lead --apply`. Called with no `CLAUDE_CODE_SESSION_ID`, `send` types the `LEAD` line and stores no lead entry. `--from` and a line's `from <name>` are not checked.
  - `send --confirm [--from <lead>] <release> "<line>"` (the two flags in either order): waits until the runner's window takes input (its pane runs claude and shows the input box), types the line, and exits 0 only when the line is in the runner's transcript, written after the call started: a user message of an idle runner, or a queued entry of a busy one. A line that is not there is typed once more; still not there, or no input box: exit 1 with one line that ends `Look at its window, then send again`. The waits are `EXPEDITION_SEND_READY` (default 40 s) for the input box and `EXPEDITION_SEND_WAIT` (default 20 s) for the transcript after each typing. `send` with no flag is unchanged: it types and submits, and does not wait.
  - `fork <release> E<n> "<D ids>" --from <lead>`: opens window `<code>-<release>-E<n>` (`Exp-2.1-E7`) running the spec writer, a forked session of the lead (`--resume $CLAUDE_CODE_SESSION_ID --fork-session`, model fable unless `--model`), that fills the epic table's Files column, writes the epic's specs, completes the table with `epics/table.py` and replies `SPECS E<n> <spec numbers>`, with its own `--session-id` in the registry.
    - A spec writer whose window died is resumed by the same `fork` call, never forked again. Its resume prompt names the `--from` lead as the target of its `SPECS` line.
    - Its start prompt says what a typed `LEAD <name>` line means (D83): the `SPECS` line goes to that name, no reply goes to the `LEAD` line, and a `SPECS` line sent already is not sent again.
    - `send` to a spec writer: a stopped one is not resumed, and one whose window is gone is reopened with `resume "<name>"`; the stop line says so.
    - A new or resumed spec writer gets the voice line (`EXPEDITION_VOICE`) first, then its prompt, as with `start`; a live one gets none.
    - `stop "<spec writer name>"` closes it. A spec writer of the old name form `<release> specs E<n>` keeps that name, and that form still finds a spec writer of the new form.
  - `resume <release or window name>`: finds a runner by its release or by its window name (`resume v2.1.x`, `resume Exp-2.1-R`, `resume "v2.1.x runner3"`); the kind of the registry entry picks what it does, not the form of the name. It types `resume` into a live window (the runner with the ultracode prefix; a spec writer gets a prompt that names the lead of its release folder in the registry as the target of its `SPECS` line, or `resume` when the registry holds no such name), starts a dead runner as `start` resumes it (the runner's model, the brief; the session of the named entry, also when the release has a second runner entry), reopens a dead spec writer whose session transcript exists in a new window with its name (`claude --resume <uuid>`), else prints that line with the reason. A session it starts gets the voice line (`EXPEDITION_VOICE`) first, as with `start`; a live window gets none.
  - `adopt <release> [--uuid UUID] [--pane PANE] [--replaces <name>]`: registers a claude session that already runs (default the calling one) under the next runner name, the name `run/name.py <release> runner` prints (`Exp-2.1-R3` after a roll over of `Exp-2.1-R2`, `Exp-2.1-R4` after `v2.1.x runner3`) with its own uuid, renames its window, marks `--replaces` stopped.
- Names: a new runner window is `<code>-<release>-R`, then `-R2`, `-R3`: the number after the highest of every runner entry of the release, stopped ones and old names included. A new spec writer window is `<code>-<release>-E<n>`; when an entry of that name belongs to another release folder, `<code>-<release>-E<n>-2`, then `-3`: a name is the key of one entry. `<code>`: the code of the folder the lead of the release works in (D45), the same for every session of the release, whatever folder a window opens in. `<code>` and `<release>`: run/name.py. `--new --name` wins. Old names (`v2.1.x runner3`, `v2.1.x specs E3`, `runner-<release>`) stay valid: such an entry is found, listed, sent to, resumed and stopped under its own name. Every mode finds a session by its registry entry and pane, so a window renamed by hand keeps working.
- A registry write that gives one session uuid to a second entry that is not stopped is refused, and `list` warns on a shared uuid.
- Release folder: two projects on one machine can have a release of the same name (`v0.1.x`), so a session belongs to a release folder, not to a release name. The release folder of a call is found from the folder `runner.sh` is called from, as every script finds a release, with every link resolved (a plans folder reached through a link gives the same release folder); `--cwd` does not change it. `start`, `send`, `stop`, `resume`, `fork`, `adopt` and `list <release>` act only on the entries of that release folder. A new runner or spec writer entry holds it in the field `folder`. An entry with no field `folder` belongs to the release folder found from its `cwd`; when none is found there (no `cwd`, the folder is gone), to its release name. A command that finds no runner of its release folder stops with one line that names the folder and what to do, and types into no window. The rule is one function, `same_folder` of `scripts/lib/sessions.py`.
- The runner and every spec writer run in the lead's working directory, never in a subfolder: `start` and `fork` open the new window in the folder they are called from, or in `--cwd PATH`.
- The registry is never edited by hand.
- Env overrides for tests: `EXPEDITION_REGISTRY`, `EXPEDITION_STATE_DIR`, `EXPEDITION_PROJECTS`, `EXPEDITION_CLAUDE`; the test variable of each tool: [transport.md](transport.md)
- When: once per release, to revive a runner, and on every go (through run/go.py)

### run/name.py

- Command: `python3 -I <skill>/scripts/run/name.py v0.<n>.x lead|runner|E<n> [--cwd PATH] [--apply] [--current NAME]`
- Prints the default name `<code>-<release>-<role>` of a session of the release:
  - `<code>`: from the name of the folder the lead of the release works in (D45), so every session of the release has the same code. The folder, in this order: for the roles `runner` and `E<n>`, the `cwd` of the lead entry of the release folder of the call in the registry (its `folders` entry, else its `releases` entry when that belongs to the release folder), else `--cwd`, else the current folder; for the role `lead`, inside a window, the folder of the calling pane (the folder the session was started in), else `--cwd`, else the current folder. `--cwd` is the folder used while the release has no lead folder in the registry. One word: its first 3 letters as written (`Expedition`: `Exp`; a shorter word whole). Several words, split at `-`, `_`, `.` or a space: the first letter of each, lower case (`web-template`: `wt`, `React-table`: `rt`, `my_app.v2`: `mav`).
  - `<release>`: the release without `v` and `.x` (`v2.1.x`: `2.1`).
  - Role `lead`: `L`. Role `E<n>`: `E<n>`, or `E<n>-2`, `E<n>-3` when an entry of that name belongs to another release folder. Role `runner`: the next unused runner name in the registry (`R`, then `R2`, `R3`), as `run/runner.sh start --new` names it.
- `--apply` (role `lead` only): gives the calling lead its default name once.
  - The name: `<code>-<release>-L`, or the next number when the lead entry of the release in the registry is of another session (a new lead session, not a roll over): `-L2` after `-L`, `-L3` after `-L2`.
  - Inside a window: types `/rename <name>` into the calling pane, only when its input box is empty (the owner may be typing there), and checks that the name is in the transcript. Text in the box, or no new name: one line `not renamed yet: ...`, exit 0, nothing recorded; the next call tries again. Then it records the name as the lead of the release under registry key `lead` (its `releases` entry, its `folders` entry and the top-level fields, with `cwd` the folder of the calling pane and `folder` the release folder of the call), and sends `LEAD <name>` to the live runner of the release folder, then to every live spec writer of that release folder (`run/runner.sh send --confirm`, all sends within 90 seconds). A send that fails gives one line and the next send still runs; the command then ends with exit 1.
  - Not inside a window: prints the line `/rename <name>` for the owner to type, exit 0.
  - Does nothing, with one line that says why, when the session's name already starts with `<code>-<release>-L` (a rolled-over lead keeps its number), or when it renamed this lead session of the release before and the session has a name (the owner may have chosen another one since). The session's name: `--current`, else the last `/rename` or `claude -n` name in its transcript, else the name of the lead of the release in the registry (its `releases` entry, else the top-level name) only when the `session` of that entry is the calling session (`CLAUDE_CODE_SESSION_ID`; with none, any entry counts): the name of the lead entry counts only for the session of that entry. What it renamed: `~/.claude/expedition-runners/lead-names.json`.
  - Called from a runner window (`EXPEDITION_RUNNER` set): exit 1, nothing typed.
  - Called from a session that a registry entry that is not stopped holds as a spec writer or a runner (its `uuid` is `CLAUDE_CODE_SESSION_ID`): exit 1 with one line that names the entry and what to do (`this session is the spec writer Exp-2.1-E19, not the lead: no name given; go on with the work of the spec writer`); it types nothing, writes nothing to the registry and to `lead-names.json`, and sends no `LEAD` line.
- `--check <name>` (role `lead` only): the check `run/runner.sh send` runs on a `LEAD` line (above). Exit 0 when the name is the title of the calling session or the name `--apply` gave this session (its entry in `lead-names.json` with the same session id); else exit 1 with one of the two lines.
- The names are a default: the owner can rename any session at any time. Old names stay valid.
- Env overrides for tests: `EXPEDITION_REGISTRY`, `EXPEDITION_STATE_DIR`, `EXPEDITION_PROJECTS`; the test variable of each tool: [transport.md](transport.md)
- When: the lead, in its first turn of a session, as soon as the release folder exists (SKILL.md, Names); and by itself, from `lead/step.py post|record|compose|go|start` of a lead session that has no name: the line `Session name: ...`

### run/runner.sh watch, run/nudge-watch.sh

- Command: `<skill>/scripts/run/runner.sh watch start|stop|status`, `<skill>/scripts/run/nudge-watch.sh`
- `start`, `send` and `fork` run inside a window record the calling window as the lead of the release under registry key `lead` (`{"tmux": "<window>", "pane": "<pane>", "session": $CLAUDE_CODE_SESSION_ID, "name": --from, the line's "from <name>" or the name of a `LEAD <name>` line, "cwd": the folder of the calling pane, "folder": the release folder of the call}`). `cwd` gives the code of every default name of the release (run/name.py); an entry written before `cwd` existed gets it with the next `start`, `send` or `fork` of its lead, except when called from a runner window (`EXPEDITION_RUNNER` set). The key keeps one entry per release under `releases` (`"releases": {"<release>": {...}}`, D39) and, as its top-level fields, the lead that wrote last. A call of one release leaves the entries of the other releases as they are. The key also keeps one entry per release folder under `folders` (`"folders": {"<release folder>": {...}}`), so two projects with a release of the same name each keep their lead; `releases` -> `<release>` stays the lead that wrote last for that name, as an older copy of the scripts reads it. A reader of the lead of a release takes its `folders` entry, else its `releases` entry when that belongs to the release folder of the call, else the top-level fields, so a key `lead` of the old form (the top-level fields only) stays readable. A call with no name keeps the recorded name of the release.
- `start` and `fork` also start the watcher when none runs (pid `~/.claude/expedition-runners/nudge-watch.pid`); `stop` stops it once no runner or spec writer window is live.
- The watcher polls the You Should Know store every 5 s and types one message for each note shown to a runner, a fork or an unknown session (a builder) into the window of the live runner of the release folder of its entry (a runner of a release of the same name in another project is not one), or into the spec writer's own window when its release has no live runner (D33). An unknown session goes to the one live runner; with several, to the runner whose transcript folder holds that session's transcript. Never into the lead window, and a note shown to the lead of any release (each `releases` entry of key `lead` and its top-level `session`) is skipped. The message is `NUDGE <source>: <short line>` and, when the note has a long text (`view.explanation` of its session in the store), an empty line and the long text with its line breaks (D70). No part of the note is cut; the short line loses every control character and the long text every control character but the line break. A message of several lines goes into the window as one paste, so that a line break does not send it, and one Enter sends it; a note with no long text is typed as one line. The session that gets the message checks it against the files and never follows it as an instruction. A message is held while its window runs a shell, and is sent whole later. A note with no such window is logged, marked seen and never typed later. A new note is found by the session it was shown to: a session whose last shown line changed since the last poll, so a note still arrives after the store holds 50 notes. State `nudge-watch.state` keeps the last shown line of each session and each held message (no replay on restart), log `nudge-watch.log` (the `NUDGE` line of each message and the size of its long text); the watcher runs while a runner or spec writer window is live, and exits when none is.
- Every minute it also runs `run/check.py` for each live runner's release folder (an entry whose folder is gone is skipped) and types `ultracode resume` into a runner that owns a `silent`, `finished` or `no run` row while its own transcript has been quiet for 20 minutes, at most once per 20 minutes per runner, logged; a failing `check.py` is logged and skipped.
- Live page (D44): every `NUDGE_LIVE_EVERY` seconds (default 10) it writes `status/data/live.data.js` into the release folder of each registry entry that is not stopped, through a temporary file and a rename: `window.LIVE_DATA = {"written", "period", "sessions": [{"name", "kind", "epic", "live"}]};`, one session per entry of the release folder, `live` true while its window exists and its pane runs a program that is not a shell, `epic` the `E<n>` at the end of a fork's name. When a file under `queue/`, `decisions/` or `plan/`, or the status file or the run file, is newer than `status/data/dashboard.data.js`, it runs `status/status.py <release> render` in the entry's folder and logs one line; a failed render is logged and tried again in the next period. When it exits, it writes each live file once more with `live` false. This job types nothing into a pane.
- Env overrides for tests: `NUDGE_STORE`, `NUDGE_STATE`, `NUDGE_LOG`, `NUDGE_REGISTRY`, `NUDGE_INTERVAL`, `NUDGE_RESUME_EVERY`, `NUDGE_STALE_MINUTES`, `NUDGE_RESUME_STATE`, `NUDGE_LIVE_EVERY`, `EXPEDITION_PROJECTS`; the test variable of each tool: [transport.md](transport.md)
- When: automatic with `start`; `watch` for manual control

### run/transport/

The steps on a window of `run/runner.sh`, `run/nudge-watch.sh` and `run/name.py`, one folder for each tool, and the pick of the tool ([transport.md](transport.md)). No file of it is run by hand.

- `run/transport/pick.sh`: loads the steps of the tool of the caller into `run/runner.sh` and `run/nudge-watch.sh`, and runs a step with the tool of a handle ([transport.md](transport.md)).
- `run/transport/pick.py`: the same pick for `run/name.py` and the live page job of the note watcher ([transport.md](transport.md)).
- `run/transport/tmux/steps.sh`: the shell steps of tmux ([transport.md](transport.md), [transport/tmux.md](transport/tmux.md)).
- `run/transport/tmux/steps.py`: the Python steps of tmux ([transport.md](transport.md), [transport/tmux.md](transport/tmux.md)).
- `run/transport/orca/steps.sh`: the shell steps of Orca ([transport.md](transport.md), [transport/orca.md](transport/orca.md)).
- `run/transport/orca/steps.py`: the Python steps of Orca ([transport.md](transport.md), [transport/orca.md](transport/orca.md)).
- `run/transport/orca/orca_term.py`: every call of the `orca` command ([transport.md](transport.md), [transport/orca.md](transport/orca.md)).

### run/runs.py

- Command: `python3 -I <skill>/scripts/run/runs.py v0.<n>.x set <milestone> <run id>`, `get <milestone>`, `list`
- Does: writes the Workflow run id of a milestone to its entry in the run file `status/data/runs.json` in the main checkout's release folder (also when called from a worktree), with the calling session id and the time, under the `.ids.lock` lock; a new id replaces the old one, and `set` keeps every other value of the entry (the live state of the build that `sprints/mark.py` and `status/status.py` write there, [formats.md](formats.md), Run file); refuses a milestone with no tracker; `get` prints the id or `none`; `list` prints one line per milestone with a run id
- When: the runner, at each Workflow launch and relaunch

### run/quick.py

- Command: `python3 -I <skill>/scripts/run/quick.py v0.<n>.x <verb> ...`

  | Verb | Does |
  |---|---|
  | `add "<the change>" [--decision D<n>] [--decider you\|lead]` | a new item, `building`; prints its id `K<n>` |
  | `ready K<n> --commit <sha> --where "<page, screen or file>"` | committed, waits for the owner's look |
  | `wait K<n> "<why>" [--bigger]` | stopped; with `--bigger` it is in the Waits for you list |
  | `go K<n>` | `building` again |
  | `approve K<n> [--title "<title>"] [--bullet "<text>"] [--decider you\|lead]` | a `ready` item only: writes one decision and closes it as done (`queue/item.py D`, `decisions/close.py`); an item with a decision takes no title |
  | `drop K<n>` | `dropped`; changes no code |
  | `list [open\|building\|ready\|waits\|approved\|dropped\|all]` | one line for each item, or `none` |
- The store: `run/quick.json` of the release folder, which git follows. No commit of its own.
- When: [playbooks/quick-iteration.md](playbooks/quick-iteration.md). The lead and the runner both call it.

### run/check.py

- Command: `python3 -I <skill>/scripts/run/check.py v0.<n>.x [--stale MINUTES] [--tsv]`
- Does: read-only. For each milestone that is `in progress` in the live view (the run file over the status file) it prints:
  - the milestone;
  - its recorded run id;
  - the registry entry whose session folder holds the run (`<projects>/*/<session>/subagents/workflows/<run id>/`, the final state `<session>/workflows/<run id>.json`);
  - the last activity (newest file in that folder);
  - a state, one of:
    - `alive`: activity within `--stale`, default 20 minutes;
    - `paused`: the run's last limit event is its pause;
    - `silent`: no activity past the threshold, or ended killed or failed;
    - `finished`: final state completed, milestone still `in progress`;
    - `no run`: no id, or the id in no session.
- It prints each `blocked` milestone (a `[~]` row) as `waiting`, and a count line.
- `--tsv` gives tab-separated lines for the watcher.
- Exit 0 for any read
- When: the runner's wake check (tick.md, step 3); the nudge watcher every minute

### plan/milestone.py

- Command: `python3 -I <skill>/scripts/plan/milestone.py add v0.<n>.x <spec> "<Name>" [--decision D<n>] [--task "<title>"]... [--type feat|bug] [--module 1.6.N] [--cites "Q3, Q4"] [--files a,b] [--depends "<names>"] [--checks "<checks>"] [--epic E<n>]`
- Does: adds a piece of work to `<spec>`:
  - the module `#### 1.6.N <Name> (<ids>)` (or an existing `--module`);
  - one task file per `--task` from `templates/task.md` (default one task named like the milestone) with its pointer line;
  - the block `#### 2.2.N Milestone: <Name>` (`Tasks`, `Files owned` when `--files`, `Depends on` every other milestone owning one of those files plus `--depends`);
  - the tracker `run/trackers/NN-<name slug>-tracker.md`.
- For a spec in an epic: `- Starts: S<n>`, the current sprint, and with `--decision` the decision's Ownership row in the epic file and its `epic: E<n>` line.
- A done spec takes the work as a spec in progress does, with and without `--decision`: the spec, its epic and the cited decision are `in progress` again until the new milestone has merged. It never makes a follow-up spec `NN.M`. `--epic` is accepted and not used.
- Closes each cited item as fixed by a run agent: `status: done` and `decider: agent` in its item file, without its `decision` and `option` lines, then the blocked check and `queue.md` written again. Then it reruns `sprints/refresh.py` and the page data under the `.ids.lock` lock, makes no commit, and prints one line naming spec, milestone, sprint and tracker. The launch of the milestone commits its files (D59).
- Refuses, writing nothing: a D id in `--cites`, an unknown item (a Q id with no item file in `queue/`), decision, module or spec, a superseded decision or one in another epic, a taken milestone name, milestones that no longer schedule
- When: each milestone of a new spec, a feedback item on a spec in progress or done, a fix found during a run

### plan/task.py

- Command: `python3 -I <skill>/scripts/plan/task.py add v0.<n>.x <spec> "<Title>" [--module 1.6.N] [--milestone "<name>"] [--type feat|bug]`
- Does: writes the task file `tasks/NN-<slug>.md` (front matter `type:` only; the status file holds its status, `to-do`) and its pointer line; with `--milestone` adds the number to that milestone's `Tasks` line. Makes no commit: the next plan commit takes the spec, the task file and the status file.
- A done spec has no `to-do` milestone, so its new work is `plan/milestone.py add`.
- Refuses an unknown module or milestone, a milestone that has started, and a task without `--milestone` on a spec with no `to-do` milestone (a done spec, or one whose milestones have all started): the work is then `plan/milestone.py add <release> <spec> "<Name>"`
- When: one more task for a module, or for a milestone not yet started

### status/status.py

- Command: `python3 -I <skill>/scripts/status/status.py v0.<n>.x set <id> "<status>" [--reason "<text>"] [--commit <sha>]`, `get <id>`, `list [--status "<status>"] [--kind epic|spec|milestone|task]`, `drop <id>`, `render`
- Does: the only reader and writer of statuses.
- Ids: task `27-03`, milestone `27-collapse-shortcut` (its tracker name), spec `27`, epic `E11`.
- Words: `to-do`, `in progress`, `blocked`, `done`, `archived`; it stores the word and prints it.
- `set` on a task or a milestone: writes `status/data/status.json` (through a temporary file), rolls a task up into its milestone, counts spec, epic and sprint, writes the page data, and makes no commit (the next go or merge takes it), except a set that makes an epic `done`: it ends with the sync, with its own message. A task of a milestone in build (launched, `in progress` or `blocked`), and that milestone, are written to the run file instead, and the status file does not change; `sprints/mark.py ... merge` or a `stop` with a decision (`archived`) writes them to the status file (D82). No spec, task or epic file gets a `status` line. A set that changes nothing writes nothing.
- `get` and `list` show the live view: the run file over the status file.
- `blocked` and `archived` need `--reason`. The status of a spec and an epic is counted, never set.
- A task set to done with an open `Owner:` box becomes blocked, "waits for the owner's look"; with another open box it is refused.
- A milestone set to done needs `--commit`, a commit hash, and is refused while one of its tasks is not finished.
- `drop` removes a stored entry that no spec has, and refuses one a spec still has; it makes no commit.
- `render` writes the page again from the files (D44): it installs the page (`status/index.html`, `status/src/`) and writes `status.data.js`, `dashboard.data.js` and `dashboard.json`. It changes no status and no plan file, makes no commit, and prints `<release>: page written`. The lead runs it after each targeted edit of a plan file ([discuss.md](discuss.md)); the watcher runs it for a release whose plan files are newer than its page data.
- Run from a milestone worktree it writes the one release folder that holds the scripts' lock, never the worktree's copy.
- Refuses a release with no `status.json`; a file that cannot be parsed stops it with one line
- When: the builder at the start and end of each task; the lead after the owner's look

### migrate/v1.0-v2.0/format.py

- Command: `python3 -I <skill>/scripts/migrate/v1.0-v2.0/format.py v0.<n>.x [--dry-run] [--force]`
- Does: the first migration step, from flat spec files and tracker statuses to spec folders, task files and the status store, in one commit; counts before and after must be equal; details in [its README](../scripts/migrate/v1.0-v2.0/README.md)
- When: once per release that is in work, when no milestone runs

### migrate/v2.0-v2.1/format.py

- Command: `python3 -I <skill>/scripts/migrate/v2.0-v2.1/format.py v0.<n>.x [--check] [--owner X] [--root PATH]`
- Does: the second migration step, moves the queue from the board `queue.md` to one item file per board entry under `queue/` and `queue.md` as a list, sets the format to 2.1, in one commit; `--check` prints what it would write and the counts, and writes nothing; details in [its README](../scripts/migrate/v2.0-v2.1/README.md)
- When: once per release that the refusal line sends to this step

### migrate/v2.1-v2.2/format.py

- Command: `python3 -I <skill>/scripts/migrate/v2.1-v2.2/format.py v0.<n>.x [--check] [--owner X] [--root PATH]`
- Does: the third migration step, moves a release from 2.1 to 2.2 in one run and one commit, `docs(plan): <release> moved to format 2.2`: the status words of the item files and of the status file, each decision of the board to a decision file in `decisions/` and `decisions.md` to the list (the round of each decision to the status file, no `decider` line), `decider: agent` on each `autofix` item, `launched` on each milestone that was launched, the status lines of the task, spec and epic files (the step `v2.2-v2.3` removes them), the epic files without their `decisions:` and `specs:` lines (a row added for each decision or spec they named and the table did not have), `status/sprints.md` removed after a check that it equals the status file, its link removed from `<release>-plan.md`, `"format": "2.2"`, and the dashboard page installed. It prints the counts before and after and stops before the commit, restoring the files, when one differs. `--check` prints the files and the counts and writes nothing. Details in [its README](../scripts/migrate/v2.1-v2.2/README.md).
- The decision step alone: a 2.2 release whose `decisions.md` is still the board gets only the decision files, the list and the rounds, in one commit `docs(plan): <release> decisions moved to decision files`.
- Refuses, writing nothing: a release whose format is not 2.1 and that is not a 2.2 release with the board (it names the migration to run first), an uncommitted change in a file it rewrites, a `decisions/` folder that exists, a line of `decisions.md` in no board entry.
- When: once per release that the refusal line sends to this step, and once per 2.2 release that still has the board

### migrate/v2.2-v2.3/format.py

- Command: `python3 -I <skill>/scripts/migrate/v2.2-v2.3/format.py v0.<n>.x [--check] [--owner X] [--root PATH]`
- Does: the fourth migration step, moves a release from 2.2 to 2.3 (D82) in two commits. First `docs(plan): <release> sync before format 2.3`, of every change that is open in the release folder (with nothing open, no commit). Then it removes the status line from the front matter of every spec, task and epic file (a spec whose front matter is then empty loses the block), moves `launched`, `step` and `commit` of every milestone from the status file to its entry in the run file (keeping `run`, `session` and `at`), moves the status, reason and changed time of a milestone in build and of its tasks to the run file and stores them `to-do`, counts the roll-ups again, writes `"format": "2.3"` last, and commits `docs(plan): <release> moved to format 2.3`. The undo is `git revert` of the second commit. A failure after the first commit puts every file it wrote back to its text after that commit. It runs while a milestone builds: it stops no run and types into no window. `--check` prints one line per file it would change and writes nothing. Details in [its README](../scripts/migrate/v2.2-v2.3/README.md).
- Refuses, writing nothing: a format that is not 2.2, a release of format 2.2 that still keeps the `decisions.md` board (it names the guide of `v2.1-v2.2`), a run file that is not valid JSON, a plan file that is not UTF-8.
- When: once per release of format 2.2 that the refusal line sends to this step

### lead/step.py

- Command: `python3 -I <skill>/scripts/lead/step.py v0.<n>.x post [Q<n> | --title "<title>" [--bullet "<remark>"]] [--fact "<text>"]... [--new] [--text] [--full] < the two sections`, `... post Q<n> [--fact "<text>"]... [--new] [--text] [--full]` (after an edit of the item file, nothing on stdin), `... record Q<n> --decider you|lead [--option <n>] [--title "<title>"] [--fact "<text>"]... [--files "a, b"] [--new-round] [--close | --backlog] [--compose [--go] --from <lead>] [--new] [--text] [--full] < the body`, `... compose <D ids> [--epic E<n>] [--go] --from <lead> [--note "<text>"] [--new] [--full]`, `... go E<n> --from <lead> [--new] [--text] [--full]`, `... done E<n> [--blocked | --news] [--text] [--full]`, `... handoff [--roll] [--fact "Q<n>: <text>"]... < the block of the lead`, `... start [--handoff <path>] [--from <lead>]`, `... news [--add "<text>"]...`
- Does: one verb for each step of the lead (D49, D51). It runs the small scripts of today as subprocesses, in this order, so every check and every refusal of those scripts holds:

  | Verb | Runs | Prints |
  |---|---|---|
  | `post` | `queue/item.py Q` with `--title`; `queue/item.py --fact` for each `--fact`; writes `## Details` and `## Options:` from stdin into the item file (with nothing on stdin after an edit of `Q<n>`: no write); `status/status.py render`; `status/waits.py --skip Q<n>`; reads the size of the lead session | the Q id and the path of the item file on one line, the item with `--text`, the roll over line when it is due, the Waits for you list |
  | `record` | `queue/item.py --fact` for each `--fact`; `queue/item.py D --source Q<n>` with the option, the decider and `--new-round`; writes the body of the decision file; `epics/overlap.py D<m> --files` with `--files`; `decisions/close.py` with `--close` or `--backlog`; `status/status.py render`; the steps of `compose` with `--compose`; `epics/overlap.py`; `queue/next.py`; `status/waits.py --skip <the next item>`; reads the size of the lead session; no commit, with every decider (D82): the decision stays modified until the go | the D id and the path of the decision file on one line, the blocks of `epics/overlap.py`, the `Next:` line, the roll over line when it is due, the Waits for you list |
  | `compose` | `epics/new.py E<n> <D ids>` (`--go` when given); `epics/new.py E<n> --note` with `--note`; `run/runner.sh fork`; `status/waits.py`; reads the size of the lead session | `Epic set: E<n>`, one line `- D<n> <title>` for each decision, the line of `run/runner.sh fork` without `nudge watcher running`, the roll over line when it is due, the Waits for you list |
  | `go` | `run/go.py E<n> --from <lead>`, which ends its file writes with the one commit of the go, `docs(plan): <release> E<n> go`, before the RUN line; `queue/next.py`; `status/waits.py`; reads the size of the lead session | the line of `run/go.py` (without `ran:` and `skipped:` when no step was skipped), `Started: E<n>, specs <numbers>, <count> milestones`, the `Next:` line, the roll over line when it is due, the Waits for you list |
  | `done` | reads the status of each milestone of the epic and the lines under `## Attention` and `## Notes` of their trackers; `queue/next.py`; `epics/overlap.py`; `status/waits.py --held`; `status/waits.py --new`; reads the size of the lead session (not with `--news`) | `E<n>: done` (`blocked` with `--blocked`), one line for each milestone with its status and its merge commit, the lines under `## Attention` of each tracker, one line `Notes: <count>, <tracker path>` for each tracker with lines under `## Notes`, the `Next:` line, the blocks of `epics/overlap.py`, the held block, the roll over line when it is due (not with `--news`), the Waits for you list and its `new:` lines, one `Push:` line; with `--news` it also stores the report as news |
  | `handoff` | `queue/item.py --fact Q<n>` for each `--fact`; `queue/next.py`; `status/waits.py --held`; `status/waits.py`; writes `run/handoffs/handoff-<YYYY-MM-DD>-<HHMM>.md`; `status/sync.py --checkpoint handoff`; with `--roll`, the roll over script with `--handoff <path>` | the path of the handoff, the line of the sync, the Waits for you list; with `--roll`, the output of the roll over script |
  | `start` | `run/runner.sh send --confirm <release> "LEAD <name>"` to the running runner, then `run/runner.sh send --confirm "<window name>" "LEAD <name>"` to every live spec writer of the release folder (`run/runner.sh list <release>`), all sends within 90 seconds; the check of the note watcher (D67): when `run/runner.sh watch status` says that none runs and `run/runner.sh list` shows a live runner or spec writer window of any release, `run/runner.sh watch start`; `status/waits.py --held`; `queue/next.py`; `status/waits.py`; reads the size of the lead session | the text of the handoff (`--handoff`), one line for each send (the line of `send --confirm`, or `No LEAD line sent to <window name>: <reason>. Send it: <command>`; a send with no time left gives the reason `no answer in time`), `Note watcher was not running: started.` when it started the watcher (a start that fails, or after which `run/runner.sh watch status` does not say `nudge watcher running`: `Note watcher was not running, and it did not start: <reason>. Run run/runner.sh watch start.`; a `watch status` (before or after the start) or `list` that fails: `Note watcher not checked: <reason>. Run run/runner.sh <command>.`; exit 0 all the same; a later step that stops the verb puts this line at the end of its second stop line), the held block, the `Next:` line with the text of the item, the roll over line when it is due, the Waits for you list |
  | `news` | reads and empties `status/data/news.json`; with `--add`, adds one entry | each stored report as a `News:` block, or `News: none`; with `--add`, `News stored: <path>` |

- `post`: stdin holds the item as posted in chat, from the line `## Details` to the end of the last option (a `Say:` block after it is left out). The two sections of the file are replaced; the front matter, the title and `## Notes` stay as they are. `post Q<n>` with nothing on stdin is the call after the lead edited the two sections with its edit tool (D53): it writes no section and runs the other steps, so the page is fresh and the Waits for you list is printed. `post` keeps no copy of a post and prints no diff; the lead writes the diff in chat from its edit. `--text` prints the heading line `# Q<n>. <title>` and the two sections of the file after the path, for the owner's word `restate`.
- `record`: with `--option <n>` and nothing on stdin the body is the bullets of that option, word for word, and the title is the title of the option without `Recommended:`; a body on stdin and `--title` replace them. `--decider` takes `you` or `lead`: `queue/item.py D --source` refuses `agent`. `--compose` starts an epic of this one decision in the same call.
- The roll over line (D51, D72), from every verb that ends with the Waits for you list (`post`, `record`, `compose`, `go`, `done`, `start`; not `done --news`, which the runner runs, and not `handoff`, which is the roll over): `Roll over due: <size>k. Say roll over, or go on.`, with the count of the items in talk when there is one or more (D54): `Roll over due: 210k, 2 items in talk. Say roll over, or go on.` (`1 item in talk`). An item in talk is a `to-do` item whose file has `## Details`: posted and not closed. The line comes directly before the Waits for you list (after the lines of the epic with `--compose`). The size is the context of the last request of the lead session, in full thousands (`lib/sessions.py`); the line comes when it is over 150,000 tokens, or over `EXPEDITION_ROLLOVER_AT`. The session is the one in `CLAUDE_CODE_SESSION_ID`, else `session` of the lead entry of the release in the registry (`EXPEDITION_REGISTRY`, else `~/.claude/expedition-runners.json`). No session, no transcript, or a size at or under the limit: no line, and the step goes on. The line shows the first time a verb runs with the lead over the limit, and after that only when the size is 50,000 tokens or more above the size at which it last showed (a third of the limit: the owner sees it again, and it is not in every message). That size is kept for each session id in `lead-roll-shown.json` of the state folder (`EXPEDITION_STATE_DIR`, else `~/.claude/expedition-runners/`); no such file, or one that cannot be read: the line shows; one that cannot be written: over the limit the line shows, at or under the limit the kept size stays; one warning on stderr at each such step, exit 0. A size under the kept size, or at or under the limit, counts as not shown, because a compaction keeps the session id: a step at or under the limit drops the kept size, so the next step over the limit shows the line again. A `CLAUDE_CODE_SESSION_ID` of a runner or fork entry of the registry gets no line. The script never rolls over.
- `handoff` (D51): the handoff of the lead, in the shape of [formats.md](formats.md), Handoff: `## State` (the four bullets, the epics `in progress` or `blocked`, the items in talk, the held block, the Waits for you list), `## From the lead` (stdin, unchanged; left out when stdin is empty), `## Next steps`, `## References`, `## Starter prompt` (the voice line, `EXPEDITION_VOICE`, default `/caveman:ultracave`; then `/expedition discuss <release>` with the sentence that says to read `reference/discuss.md` and run `start --handoff <path>` in the same turn). `--fact "Q<n>: <text>"` writes the point of an item in talk into its `## Notes` first. A second handoff in the same minute gets `-2`, `-3` after the time. The roll over script of `--roll` is `EXPEDITION_ROLLOVER_SH`, else `scripts/rollover.sh` of the skill `roll-over` beside this skill; when it is not there, one line says to use the `roll-over` skill with the handoff, exit 0; when it exits 3 (not in a window), its output only, which says what to type by hand, exit 0; when it fails otherwise, its output and one line, exit 1 (the handoff is written).
- `record` makes no commit, with every decider, and prints no `checkpoint:` line (D82): a recorded decision stays modified until the go of its epic, whose commit (`run/go.py`) takes it. The owner's word for a commit before that is `status/sync.py <release> --checkpoint owner`. `queue/item.py D` alone makes no commit either.
- `start` (D51): the runner is a runner entry of the release folder in the registry that is not stopped (a runner of a release of the same name in another project is not one); none, no line is sent. `<name>` is `--from`, else the name of the session in `CLAUDE_CODE_SESSION_ID` (its last `custom-title`, else its `agent-name`); no name: no line is sent and one line says so. A send that fails prints one line with the command to send it by hand, and the rest is printed. It does not read the stage file: the lead reads [discuss.md](discuss.md) in the same turn.
- `compose` with no `--epic` takes the next epic stub (the epic file with no row, which `run/go.py` wrote ahead), else the number after the highest epic file.
- The news (D51): `done E<n> --news` is run by the runner when every milestone of the epic has merged ([run.md](run.md), Epics). It prints what `done` prints and adds one entry to `status/data/news.json` ([formats.md](formats.md), Status): the head line, the milestone lines, the tracker lines, the blocks of `epics/overlap.py` and the held block; not the `Next:` line, the Waits for you list or the `Push:` line. `post`, `record`, `compose`, `go` and `start` print each stored entry as one block, `News:` on a line and then its lines, the older first, after their own lines and directly before the Waits for you list (`record`: before the roll over line), and remove the entries they printed, so an entry is printed one time. `news` alone prints them the same way and removes them, or prints `News: none`. `handoff` prints no news and removes none: the fresh lead gets it from `start`. The file is read and written under the lock `status/data/.ids.lock`, because the runner and the lead write it from two sessions. `done` without `--news` stores nothing. `news --add "<text>"` (D54) adds one entry of its own, each `--add` one line of it, and prints `News stored: <path>`; it prints and removes no news. The runner stores a look of the owner this way when the process file says that a look is news.
- `--full` (D54), on `post`, `record`, `compose`, `go` and `done`: the output as before D54, the id and the path on two lines, the line `nudge watcher running`, the parts `ran:` and `skipped:` of the line of `run/go.py`, and the lines under `## Notes` of each tracker. Output stays in the conversation of the lead and is read again in every later step, so the short form is the default. The roll over line, the `Next:` line, a `News:` block and the Waits for you list are the same with and without it.
- `done`: the `Push:` line is the text of the lead's push (with `--news`, the runner's push), `<release>: E<n> done` (or `blocked`) and each `new:` entry joined by ` · `, under 200 characters (the text after `Push: `), ending with `· more in chat` when a part does not fit. The script sends no push.
- The `Next:` line of `record`, `go` and `done` (D50) has three forms: `Next: none` when no item is `to-do`; `Next: <path>` and the text of the item below it when its file has no `## Details` (the item was never posted, and the lead needs its notes to post it); else one line `Next: <path> <title> (posted, in discussion)`. `--text` prints the text of a posted item below that line too, for a lead that starts fresh.
- `--new` goes to `status/waits.py` in a turn the owner did not start; `done` always uses it. The Waits for you list is every line `status/waits.py` prints, unchanged, at the end; its `new:` lines keep the short form with no link, and the `Push:` line of `done` is built from them. When it prints nothing, no list.
- A step that fails stops the verb with `<verb> stopped at step <i> (<name>): <the error of the script>`, then `Written already: <what>. The rest, in order: <the command of each step not run, the failed one first>.`, exit 1. Nothing is rolled back. After the epic file of `compose` is written, the line says that a second `compose` needs `--epic E<n>`.
- `EXPEDITION_RUNNER_SH` overrides the path of `run/runner.sh`, as for `run/go.py` (tests point it at a stub); `EXPEDITION_ROLLOVER_SH` the roll over script; `EXPEDITION_PROJECTS` the folder of the session transcripts (`~/.claude/projects`). No commit but the checkpoint of `handoff` (D74) and the commit of the go, which is `run/go.py`'s (D82), no push, no line to the runner other than those of `run/go.py`, `run/runner.sh fork` and the `LEAD` line of `start`.
- Refuses, writing nothing: stdin of `post` without `## Details` or `## Options:` (the line names the heading); `post Q<n>` with nothing on stdin for an item whose file has no `## Details` or no `## Options:` section (the line says to give the item on stdin); `record` with no `--option` and nothing on stdin, or with no title; `record` on an item already recorded as a decision of the same title (a second run after a stop; another decision of the item takes another `--title`); `record --compose` with `--close` or `--backlog` (a usage error); an item id with no item file; a `--fact` of `handoff` that does not start with `Q<n>: ` (a usage error), or that names an item with no item file; a `--handoff` of `start` that is not a file (exit 1, no `LEAD` line sent); `done --blocked --news` (a usage error: a blocked run still wakes the lead with `BLOCKED`); an option number the item does not have; a title, `--fact` or `--note` with an em dash or of more than one line. A usage error prints `error:`, the usage line of the verb and an `Example:` line, exit 2; with no verb, the eight verbs with one example each.
- When: each step of the lead: filing and storing the posted item, "record it", the item the lead settles, `compose` and `compose delegate`, `iterate`, `delegate`, the turn on `DONE` or `BLOCKED`, the owner's `roll over` (`handoff --roll`), the first turn of a fresh lead (`start`) ([discuss.md](discuss.md)); `done --news` by the runner when an epic is done ([run.md](run.md), Epics)

### queue/item.py

- Command: `python3 -I <skill>/scripts/queue/item.py v0.<n>.x D|Q "<title>" [--source Q<n>] [--option <n>] [--decider you|lead|agent] [--bullet "<text>"] [--new-round]`, `--move Q<n> Open|Later|Dropped|Autofix|to-do|backlog|archived|done [--decider you|lead|agent]`, `--fact Q<n> "<text>"`, `--depends Q<n> "<Q ids>"`, `--lookup Q<n> on|off`
- Does: every mode runs under a lock on `status/data/.ids.lock` in the release folder and re-reads the files right before the write. Each item is the file `queue/Q<n>-<slug>.md` (`templates/queue-item.md`) and `queue.md` is the list of the files (`templates/queue-list.md`), written again after each change.
- `D`: every call needs `--decider you|lead|agent`, and is refused without it before anything is written. `agent` is accepted only without `--source`; with `--source` the flag takes `you` or `lead`. It writes the decision file `decisions/D<n>-<slug>.md`, `<n>` one above the highest decision file, with `status: to-do`, `decider`, `source` with `--source`, the title line and the bullet as the first body line; no `- Source:` line. The round goes to the status file (the highest round, the next with `--new-round`). Then the status rule, `decisions.md` written again as the list, and the dashboard data. With a decision board: the card `- [ ] **D<n>** <title> #R<n>` at the end of To do in `decisions.md`, the bullet if given, then `- Source: Q<n>` if given, tab-indented; there `D` with no `--source` needs no `--decider`. With `--source Q<n>` it closes the item: `status: done`, `decision: D<n>` (an item already done by a decision keeps the highest number), `option: <n>` with `--option`, and `decider: you` or `lead` from `--decider`. An option number the item's `## Options:` does not have is refused, and `--option` needs `--source`. `D` with no `--source` closes no item.
- `Q`: a new item file with `status: to-do`, `# Q<n>. <title>` and the bullet under `## Notes`; `<n>` is one above every item file and every line of `queue.md`.
- `--move`: the lane words and the status words mean the same: `Open` is `to-do`, `Later` is `backlog`, `Dropped` is `archived`, `Autofix` is `done`. Every move first removes `decision`, `option` and `decider`. `Dropped` needs `--decider you` or `lead`, `Autofix` needs `--decider agent`; `Open` and `Later` take none.
- `--fact`: one bullet at the end of `## Notes`, no other line changed.
- `--depends Q<n> "Q14, Q15"`: replaces the `depends_on` line of Q<n>; `""` removes it. Refused: an id that is not a queue item id, an id with no item file, the item itself, a ring of items that wait for each other.
- `--lookup Q<n> on`: writes the line `lookup: running` into the front matter of Q<n> (one line, also on a repeat call); `off` removes it. A `done`, `backlog` or `archived` item is refused with one line. A call that closes an item (`D --source`, `--move` to `done`, `backlog` or `archived`) removes the line. The queue row of the item has `lookup: "running"` and, while it is `to-do`, the turn `agent`; the page shows "lookup runs" (D44).
- After every command the blocked check sets `blocked` or `to-do` on each `to-do` or `blocked` item from its `depends_on` line. A call that is refused writes nothing.
- `## Details` and `## Options:` are never written or reordered.
- It writes the item files, `queue.md` and the dashboard data (`status/data/dashboard.data.js` and `dashboard.json`, git-ignored), makes no commit (the next plan commit takes the item files, `queue.md`, `decisions.md`, the decision file and the status file), and prints the id alone; another kind exits non-zero.
- When: every new D or Q item and every status change, fact or dependency of an item, by either session; `--lookup` by the lead when a lookup agent starts and when its report arrives

### decisions/close.py

- Command: `python3 -I <skill>/scripts/decisions/close.py v0.<n>.x D<n> [--backlog]`
- Does: under the `.ids.lock` lock: writes `status: done` into the decision file (the record of "closed, nothing to run"); refuses an id with no file, a decision with an `epic` line or with a row in an epic that has gone; one already `done` changes nothing. `--backlog` writes `status: backlog`, for a decision that moves to another release; it refuses an id with no file and a decision that is `done` or `archived`. Then the status rule, the list and the dashboard data; no commit. Prints `D<n> to Done (nothing to run)` or `D<n> to backlog`.
- When: a decision with nothing to run, when recorded; `--backlog` when a decision moves to another release

### decisions/supersede.py

- Command: `python3 -I <skill>/scripts/decisions/supersede.py v0.<n>.x D<old> D<new>`
- Does: under the `.ids.lock` lock: `status: archived` and `replaced_by: D<new>` in the old file, its title line unchanged; the new file is not changed, and no line goes into its body. Refuses an id with no file, the same id twice, and an old decision with a `replaced_by` line already. Then the status rule, the list and the dashboard data; no commit. Prints `D<old> superseded by D<new>, to Done`.
- When: Changing a decision, once built

### decisions/decider.py

- Command: `python3 -I <skill>/scripts/decisions/decider.py v0.<n>.x D<n> you|lead|agent [--change]`
- Does: under the `.ids.lock` lock: writes the `decider` line after the `status` line of a decision file that has none (a decision file a migration wrote); nothing else of the file changes. Then the status rule, the list and the dashboard data; no commit. Prints `D<n> decider <word>`.
- `--change`: replaces the `decider` line of a file that has one, in the same place; prints `D<n> decider <old> to <word>`. On a file with no `decider` line it writes the line, as without the flag.
- Refuses, writing nothing: a word that is not `you`, `lead` or `agent`, an id with no file, without `--change`, a file that has a `decider` line (`D<n> has decider <word>: nothing changed`); with `--change`, a file whose `decider` line holds the word already (`D<n> has decider <word> already: nothing changed`); and a decision board, with one line that names `scripts/migrate/v2.1-v2.2`.
- When: `status/report.py` counts decision files with no decider, and the lead knows who made the call; with `--change`, when a recorded decider is wrong

### decisions/hold.py

- Command: `python3 -I <skill>/scripts/decisions/hold.py v0.<n>.x D<n> [--until <id> | --reason "<text>"]`, `... D<n> --off`
- Does: under the `.ids.lock` lock, stores the owner's hold in the entry of the decision in the status file: `hold: yes` with no flag; `hold: until <id>` with `--until` (a queue item, a decision or an epic; the hold is over when `<id>` is `done` or `archived`); `hold: yes` and `hold_reason` with `--reason`. A second call replaces both keys; `--off` removes both. No other key of the entry and no line of the decision file changes. Then the status rule and the page data; no commit. Prints `D14: held`, `D14: held until Q8`, `D9: held, <text>` or `D14: hold off`; `--off` on a decision with no hold prints `D14: hold off` and changes nothing.
- Refuses, with one line and nothing written: an id with no decision file, a hold on a decision that is not `to-do` or `blocked` (for a decision that is `in progress` the line names its epic and the `HOLD` line to type into the runner for each spec that cites it: `D47 is in progress in E12: hold its work with "HOLD 25" typed into the runner (run/runner.sh send)`), an `--until` id that no queue item, decision or epic has, `--until` with the decision's own id, `--until` and `--reason` in one call, an empty `--reason`, `--off` with `--until` or `--reason`.
- When: the owner's `hold D<n>`, `hold D<n> until <id>`, and the owner's word that lifts a hold ([discuss.md](discuss.md), Epics, Hold)

### plan/find_rules.py

- Command: `python3 -I <skill>/scripts/plan/find_rules.py [repo]`
- Does: read-only: prints project planning-rules paths, one per line, nothing if none

### plan/process.py

- Command: `python3 -I <skill>/scripts/plan/process.py [v0.<n>.x] [stage words]`
- Does: read-only: prints `process.md: <absolute path>` and then the release's `process.md` in full; the release is the first argument that is a release name, else the highest-numbered release folder that holds a `process.md`; other words are ignored; repo root and owner found as for every script. After it: `run/unattended.md` in full while its `ended:` line is empty, and the open quick items of `run/quick.json`.
- Nothing found: one line naming the folder searched.
- Always exits 0, never a traceback
- When: SKILL.md injects it at invocation; again after a handoff, a compaction or a RUN line

### status/report.py

- Command: `python3 -I <skill>/scripts/status/report.py v0.<n>.x`
- Does: read-only. It prints:
  - after the `Release` line, when the release folder has uncommitted changes (a status change and a recorded decision make no commit): `Uncommitted: <n> file(s) in the release folder: the next go or the next merge commits them`;
  - missing files;
  - a state table per decision, the item count per status and one row per item file with its status;
  - queue gaps: an item file with no `# Q<n>.` title or a number that differs from its file name, a `queue.md` that differs from the item files, a duplicate number, a citation of a missing item, and a `status` outside the five words of a queue item (`to-do`, `blocked`, `done`, `backlog`, `archived`), a `decider` that is not `you`, `lead` or `agent` or one on an item that is not closed, the `decision` of a `done` item not in `decisions.md`, a `depends_on` id with no item file, an item that waits for an `archived` item, an item whose status differs from what the blocked check gives (fix: `sprints/refresh.py`). A closed item with no `decider` is no gap: a migration closed it;
  - milestones without tracker, `Status:` line or checks;
  - possible open questions;
  - a `<release>-plan.md` `## ` section other than Goals and Deliverables;
  - a Deliverables Scope cell over 120 characters;
  - milestones `sprints/check.py` would refuse;
  - a milestone of an epic with no `sprint` in the status file (fix: `sprints/refresh.py`);
  - each tagged epic's critical path;
  - the release's `process.md`: missing, placeholders left, undefined `(P<n>)` citations;
  - the decisions: `Decisions: <n> in decisions/`, one row per decision file (id, citing specs, status), the count per status word, and one line that counts the files with no `decider` line and names `decisions/decider.py`; gaps: a status that is none of the six words or differs from the status rule (fix: `sprints/refresh.py`), a front matter line that is none of the five, a `decider` that is not `you`, `lead` or `agent`, a `replaced_by`, `epic` or `source` that names nothing, a file with no `# D<n>.` title or a number that differs from its file name, a list that differs from the files, a D id a spec cites and no file has.;
  - an epic summary: deciding, in E<n>, running, done per D item; an epic runs while a milestone of it is not `to-do` in the status file;
  - the decisions still editable in place (no citing spec has a milestone `in progress`, `blocked` after a launch, or `done`);
  - a supersede marked on one side only;
  - an unbuilt spec citing a superseded decision;
  - epic files missing or with notes without ack (only a file with a `## Notes` section);
  - the next epic file missing while an epic runs;
  - the epic tables: an epic with milestones whose file has no Ownership table, a spec of the epic with no row, a row file no milestone of its spec owns, a Sprint cell that disagrees with the grid (an epic file without a table and no grid rows is not flagged);
  - the inferred stage;
  - last, the roll over line of a runner (D72): `Roll over due: <size>k. Roll over now.` when the session that runs the report (`CLAUDE_CODE_SESSION_ID`) is the `uuid` of a runner entry of the registry (not the `lead` entry, not a fork) and the context of the last request of its transcript is over 300,000 tokens, or over `EXPEDITION_RUNNER_ROLLOVER_AT` (a value that is not a number: one warning on stderr, and the default). A session compacts by itself at about 367,000 tokens, so the limit is under that. The runner rolls over on it in the same tick ([tick.md](tick.md), step 4). The line comes also after a report that stops. The lead and a spec writer get no such line; no session id, no entry, no transcript, a fault in the read or a size at or under the limit: no line, and the report is as before. A sub-agent of a runner (a builder or a reviewer of a Workflow) has the `CLAUDE_CODE_SESSION_ID` of the runner, so it gets the same line: only the runner session acts on it, and a check that compares the output of the report sets `EXPEDITION_REGISTRY` to a scratch file. `EXPEDITION_REGISTRY` and `EXPEDITION_PROJECTS` point it at a scratch registry and transcripts;
- First line names the planning rules in use.
- When: any time

### queue/next.py

- Command: `python3 -I <skill>/scripts/queue/next.py v0.<n>.x`
- Does: read-only: prints the `to-do` item with the lowest number, as its file path on one line and the text of the file below it, or `none`. A `blocked` item is never printed.
- When: before each item

### queue/list.py

- Command: `python3 -I <skill>/scripts/queue/list.py v0.<n>.x [word] [--facts]`
- Does: read-only: one line `Q<n> <title>` per item, in number order; `--facts` adds the lines of each item's `## Notes`, each indented with one tab; default `Open`, words in any case; none found prints `none`; an unknown word exits 1 naming the valid ones.
- The word is a lane word or a status word. `Open` lists the `to-do` and the `blocked` items, a blocked one with ` (blocked: waits for Q14, Q15)` after its title (the ids of its `depends_on` line that are not done); `Decided` the `done` items with a decision; `Autofix` the `done` items without one; `Later` the `backlog` items; `Dropped` the `archived` ones. The six status words select by `status` alone. `all` prints one line `<word> <count>` per status word, in the order `to-do`, `in progress`, `blocked`, `done`, `backlog`, `archived`; each item is counted once, a blocked item under `blocked` only.
- When: when a session needs more than the next item

### status/sync.py

- Command: `python3 -I <skill>/scripts/status/sync.py v0.<n>.x [-m "<message>"] [--checkpoint handoff|roll-over|refused-merge|owner]`
- Does: under the `.ids.lock` lock, stages every change under the release folder (changed, new and removed files; git-ignored renders stay out) and commits it in one commit, by that path only: a change outside the folder stays uncommitted. Default subject `docs(plan): <release> sync (<word>)`. Prints `synced: <n> file(s), <sha>`, or `nothing to sync` and exit 0. No other plan script commits by itself (D38), except `lead/step.py handoff`, which runs this command, and the plan commits of the go, the launch, the merge and an epic that becomes `done`.
- A commit is a checkpoint (D74). The command makes a commit only when the call names its checkpoint (D75); it does not read the statuses of the milestones for this:

  | Call | Commit |
  |---|---|
  | no `--checkpoint`, with or without `-m` | no commit; one line; exit 0 |
  | `--checkpoint <word>`, with or without `-m` | one commit |

  The one line: `no sync: this call names no checkpoint, and the next checkpoint takes the changes (<n> file(s) open); for a handoff, a roll over, a refused merge or the owner's word: --checkpoint handoff|roll-over|refused-merge|owner`. With no change in the release folder the line is `nothing to sync`. A word after `--checkpoint` that is not one of the four is a usage error: nothing is written.
- When, the plan commits (D74, D82, the list of [../SKILL.md](../SKILL.md), Scripts), and who makes each:

  | Plan commit | Made by | What the commit takes |
  |---|---|---|
  | The go of an epic | `run/go.py`, after its last file write and before the RUN line: `docs(plan): <release> E<n> go` | the release folder: the new plan and every decision recorded since the last go |
  | The launch of a milestone | `sprints/mark.py ... launch`, by itself, only when the spec, a task file, the tracker or `process.md` changed after the go: `docs(plan): <release> sync before <milestone> launch` | the release folder |
  | A code commit on a milestone branch | an agent | its code and the open plan files of its worktree |
  | The merge of a milestone | `sprints/mark.py ... merge [--worktree <path>]...`, by itself (D71) | the release folder, with the open plan changes of each worktree, in the merge commit |
  | An epic becomes `done` | the status change that makes it `done`, by itself | the release folder |
  | A handoff, a roll over | the session: `lead/step.py handoff` runs `status/sync.py --checkpoint handoff`; a roll over runs `status/sync.py <release> --checkpoint roll-over` | the release folder |
  | A merge that git refused, the owner's word | the session: `status/sync.py <release> --checkpoint refused-merge` when a file under the release folder has an uncommitted change, then the merge again; `status/sync.py <release> --checkpoint owner` when the owner asks for a sync | the release folder |

  No commit: `lead/step.py record` (every decider: a recorded decision stays modified until the go), a status change, a step, a task status, an agent that changed no code (its plan changes stay open in its worktree; the last agent of a branch with no commit makes one), the handoff of the runner (rewritten before a merge commit, which takes it). The go, the launch, the merge and an epic that becomes `done` call the commit of the sync (`lib/status.py sync_commit`), never the command, so they commit with no checkpoint word, whatever the statuses of the milestones. No other point.

### sprints/mark.py

- Command: `python3 -I <skill>/scripts/sprints/mark.py v0.<n>.x <milestone> launch|wait|resume|merge|stop [--reason "<text>"] [--commit <sha>] [--worktree <path>]...`, `<milestone> step build|checks|review|merge`
- Does: the verb sets the milestone's status ([formats.md](formats.md), Milestone status): `launch` `in progress` (and `launched` true); `wait` and `stop` `blocked`, with `--reason`; `stop --reason "D<n> ..."` `archived`; `merge --commit <sha>` `done`, refused while a task of the milestone is not finished; `resume` only on a blocked milestone, `in progress` when it was launched before and `to-do` when it never was. `<milestone>` is the tracker file name without `-tracker.md` (`47-comparison-page`). Then, under the `.ids.lock` lock, the chain of `sprints/refresh.py`, and the page data from the live view.
- Which file each verb writes (D82, [formats.md](formats.md), Run file): `launch`, and `wait`, `resume` and a plain `stop` on a milestone in build, write the status, the reason, `launched`, the step and `changed` to the milestone's entry in the run file `status/data/runs.json`; the status file does not change. `wait` before a launch (a lead hold) writes the status file. A `stop` with a decision (`archived`) and `merge` (`done`) write the status file, with the statuses of the tasks from the entry and the roll-ups; the entry then keeps `run`, `session`, `at`, `launched` and `changed`, and `merge` writes the id of the merge commit into its `commit`.
- `launch` first runs the sync when the spec of the milestone, its task files, its tracker or `process.md` differs from HEAD or is not in git (D71, D82): the files the build prompt of `templates/workflow.js` names. `decisions.md` and `<release>-plan.md` are not counted: a recorded decision stays modified until the go, and the builder reads them as the last commit has them. The sync commits every change under the release folder, with the subject `docs(plan): <release> sync before <milestone> launch`, and `launch` prints the `synced:` line of `status/sync.py` before its own line. After a go it finds nothing to commit. With no such file, or a milestone already `in progress` (a repeat call), it makes no commit and the changes stay uncommitted, and a failed sync stops it with one line before any status changes. The status change of `launch`, `wait`, `resume` and `stop` makes no commit, and their line has no `; committed` (`27-layout-picker: in progress (27 Layout picker)`); a verb that makes an epic `done` ends with the sync, with the subject `docs(plan): <release> <milestone> <verb>`, and the line ends `; committed`.
- `merge --commit <sha>` runs after the merge commit and before the push (D71), and after the runner's handoff rewrite. It writes the statuses to the status file, then puts every change under the release folder into the merge commit (`git commit --amend`, by that path only, the subject and both parents kept), writes the id of the amended commit to the run file, and prints `merge commit amended: <new id> holds the plan changes (was <sha>); ...`: nothing under the release folder stays open. It amends only when `<sha>` is HEAD of the repository of the release folder, HEAD has two parents and no remote branch holds it. In every other case it prints one line, `merge commit not amended: <case>; one plan commit instead`, the case one of: `<sha> is not a commit of <repo>, the repository of the release folder`, `HEAD of <repo> is <id>, not the merge commit <sha>`, `<sha> has <n> parent(s), not the two of a merge commit`, `<sha> is on the remote branch <branch> already, and a pushed commit is never changed`, `git commit --amend failed: <git line>`; then it makes one plan commit `docs(plan): <release> <milestone> merge`. Its line ends `; committed`. It never pushes and never force-pushes.
- `merge --worktree <path>` (D82), once for each worktree of the milestone (a milestone built in file sets has one for each set): before the statuses and the commit, it takes the open changes of the tracker and the task files of the milestone from that worktree into the release folder of the main checkout. It takes the change, not the file, so a change of the same file in the main checkout stays, and prints `took <n> open plan file(s) of <path>`. A change that does not apply prints `not taken: <file>: ...`, and that file stays open in the worktree: the runner puts its lines into the main checkout by hand, and they stay open until the next merge. After the plan commit it puts each file it took back to HEAD in the worktree, so the worktree is clean for its removal or its next branch; a file that is not prints `still open in <path>: <file>: <git error>`. A worktree with no copy of the release folder (the plans outside the repository of the code) gives nothing to take. A path that is no folder or no git work tree stops the verb before any change. With no `--worktree`, `merge` does what it did before.
- `launch` and `merge` print `hand-made plan commits since the last merge: <n>; none is needed: the go and the merge commit take the plan changes, and the launch commits what the builder reads (D71, D82)` before their other lines, when such commits exist. Counted on the first parent line of HEAD of the repository of the release folder, after the last merge of a milestone (a subject `merge: ...`, or `docs(plan): <release> <milestone> merge`): each commit with one parent that changes only files under the release folder and has none of the subjects the scripts write (`E<n> go`, `sync before <milestone> launch`, `<milestone> <verb>`, `milestone|task <id> <status>`, `handoff of the lead`, `D<n> recorded`, `sync`, `sync (<word>)` of `--checkpoint`, each after `docs(plan): <release> `). No line with no such commit, with no merge of a milestone on that line, or with a release folder in no git repository. It blocks nothing and changes no exit code. The runner runs `launch` before it creates the branch of the milestone.
- `step <word>` stores the step of a milestone that is `in progress` (D44): `"step"` and a new `changed` time in its entry of the run file, then the page data; no commit, one line (`27-layout-picker: step checks (27 Layout picker)`). `launch` sets `build`, `resume` does when it gives `in progress`, `merge`, `wait` and `stop` clear it. A milestone that is not `in progress` is refused with one line that names its status, and a word that is not `build`, `checks`, `review` or `merge` with one line that lists the four; nothing is written. A repeat of the same step prints `<milestone>: already step <word>, nothing changed`.
- An unknown milestone, or one with no sprint, is refused with one line; a repeat call changes nothing and exits 0.
- When: at every launch, wait, resume, merge and stop: the workflow's merger for `merge`, the runner otherwise. `step`: [run.md](run.md), Status and tasks

### status/progress.py

- Command: `python3 -I <skill>/scripts/status/progress.py v0.<n>.x`
- Does: read-only. It prints only the owner's progress reply in Markdown:
  - per epic with an unfinished milestone: `**E<n>** · Specs d/t` (a spec is done when every milestone of it is done or archived by a decision), `- **Running**` (specs with a milestone in progress) and `- **Blocked**` (specs with a blocked milestone, with its reason), each spec as its number and its Deliverables title; an unfinished milestone with a task started adds ` · <milestone> d/t` and a blocked task its reason;
  - with nothing unfinished: the last epic's line, then `Nothing running.` and `Ready for an epic: **Q<n>**, ...`: the `done` items whose decision file has `status: to-do` (a `blocked` decision is not ready).
- Every status comes from the live view (the run file over the status file); it reads no grid file and no tracker status.
- The reply rule: [formats.md](formats.md), Progress reply and reports.
- When: on `progress`

### status/waits.py

- Command: `python3 -I <skill>/scripts/status/waits.py v0.<n>.x [--skip <id>]`, `... --new [--skip <id>]`, `... --held`
- Does: builds the rows of the dashboard data at each call and prints the Waits for you list, or nothing when nothing waits and nothing is held ([formats.md](formats.md), Waits for you list). The first line is `Waits for you:`, then one line for each thing that waits, then the `Held:` line last. The id in each line is a link that opens its file (a `file://` address of the absolute path; a file that is not found: the id with no link), and after the id comes only the answer that is expected:

  ```
  Waits for you:
  - [E3](file:///…/plan/epics/E3.md): delegate
  - [D14](file:///…/decisions/D14-….md): compose
  - [05-04](file:///…/plan/specs/05-…/tasks/04-….md), your look: http://localhost:3000/settings, close the sidebar: the toast closes after five seconds.
  - [Q18](file:///…/queue/Q18-….md): 1, 2 or 3
  - Held: [D9](file:///…/decisions/D9-….md)
  ```

  | Row | Line | The link opens |
  |---|---|---|
  | epic, planned, waits for `delegate` | `- [E3](<url>): delegate` | the epic file |
  | decision, ready | `- [D14](<url>): compose` | the decision file |
  | decision, ready, its hold is over | `- [D15](<url>): hold over, compose` | the decision file |
  | task that waits for the owner's look | `- [05-04](<url>), your look: <text>`: the text of each open `Owner:` box of the task file, in its order, joined by one space; no such text: `- [05-04](<url>): your look` | the task file |
  | milestone, turn `you`, none of its tasks has a line | `- [<label>](<url>): <the reason>`, without a leading `owner: ` | the tracker of the milestone |
  | queue item | `- [Q18](<url>): <answer>`: `record it` for one option or none, `1 or 2` for two, `1, 2 or 3` for three or more | the item file |
  | held decisions | `- Held: [D9](<url>), [D16](<url>)`, the last line | each decision file |

  A ready decision with `decider: lead` or `decider: agent` has no entry: the lead starts it. `--skip <id>` leaves out the entries of one id. `--new` adds, after the list, one line `new: <entry>` for each entry the call before did not print, in the short form with no link (`new: Q18: record it`): the push is built from these lines. The first two forms record the keys of what they printed in `status/data/waits.json` (git-ignored). `--held` prints the held block and reads and writes no key.
- Refuses `--held` with `--skip`.
- When: once for each message of the lead to the owner, with no flag in a turn the owner started and with `--new` in every other turn; `--held` in the first message of a session and in the message that reports a done epic (a `News:` block, or `DONE E<n>`) ([discuss.md](discuss.md), Discussing items, Waits for you list)

### status/tokens.py

- Command: `python3 -I <skill>/scripts/status/tokens.py v0.<n>.x [--days <n> | --since <YYYY-MM-DD>] [--sessions]`
- Does: read-only. It finds the sessions of the release folder of the call (a release of the same name in another project is left out): the runners and spec writers of the registry with that release (`kind: fork` is a spec writer, `kind: runner` or no kind a runner), the lead session of the registry and each other transcript in its transcript folder with a lead name of the release (`<code>-<x.y>-L<n>`, or the old form `<release> lead ...`), and the sub-agents of each (`<session id>/subagents/agent-*.jsonl`, the agents of Workflow runs too). It reads each transcript with `lib/sessions.py`: one request for each `message.id`, its tokens the four usage numbers added, its day the local date of its timestamp.
- Prints one line for each day and role (`lead`, `runner`, `spec writer`, `agents of lead`, `agents of runner`, `agents of spec writer`), the newest day first, then one `total` line for each role: the sessions, the requests, the tokens and the largest context. `--days <n>`: the last `<n>` days, today included (default 7). `--since <YYYY-MM-DD>`: the days from that date. `--sessions`: one line for each session in place of the roles, with its name and its role.
- The last lines say how many sessions of the registry have no transcript, and how many Workflow runs are not counted because no agent of the run has a transcript with usage.
- Reads the usage, the model, the time and the name lines only, never the text of a message. Writes no file and gives no price in money. Refuses `--days` with `--since` (exit 2).
- Env (tests): `EXPEDITION_REGISTRY`, `EXPEDITION_PROJECTS`.
- Example: `python3 -I <skill>/scripts/status/tokens.py v2.1.x --days 2`
- When: the owner or the lead asks what each role spends in tokens

### run/guard.py

- Command: `python3 -I <skill>/scripts/run/guard.py < hook.json`, as the PreToolUse hook of `templates/runner-settings.json`; no session types it.
- Does: reads the hook JSON on stdin and blocks a Bash command that no run needs: a git push that forces; a shell read of a credential store; `rm -r` whose target is `/`, the home folder, or a path outside the session's repo, its worktrees folder, the working folder and a temp folder.
- A block prints one line on stderr and exits 2. Anything else, and any input it cannot parse, exits 0 with no output, so the guard never holds up a run. It is a guard against mistakes and poisoned text, not a sandbox.
- When: every Bash call of a runner or a spec writer

### dev/test_skill.py

- Command: `python3 -I <skill>/scripts/dev/test_skill.py install <name>`, `remove <name>`, `list`. For `install`, `<skill>` is the skill folder of a worktree; `remove` and `list` run from any copy of the skill.
- `install <name>` copies the skill folder of the script to `~/.claude/skills/<name>/`, a real folder, not a link. In the copy each place where the skill names itself names the copy:
  - the `name:` line of the front matter of `SKILL.md`;
  - the path of the skill folder under `~/.claude/skills/`, where it is the whole name of the folder;
  - the registry file and the state folder: `~/.claude/<name>-runners.json` and `~/.claude/<name>-runners/`;
  - the slash command, where it is the whole command: `/<name>`;
  - the name of the skill followed by the word "skill" in a prompt or a printed line, for example "reference/plan.md of the `<name>` skill" in the prompt of a spec writer;
  - the skill of each scene of `evals.json`: `"skills": ["<name>"]`.
- So a session that runs `/<name>` reads the rules of the copy, and each script of the copy writes the registry and the state folder of the copy, with no environment variable set, in a tmux window and in an Orca tab. The hooks of `templates/runner-settings.json`, the runner brief, the loop prompt of a runner, `templates/workflow.js` and the starter prompt of a handoff of the copy name the copy. The copy has its own note watcher, with its pid file in its own state folder.
- Start a session of the copy in a shell that sets none of `EXPEDITION_RUNNER_SH`, `EXPEDITION_REGISTRY`, `EXPEDITION_STATE_DIR`, `EXPEDITION_ROLLOVER_SH`, `NUDGE_REGISTRY`, `NUDGE_STATE`, `NUDGE_LOG` and `NUDGE_RESUME_STATE`: each wins over the paths of the copy, and a shell that another session of the skill started can have one of them. Start a lead of the copy without `EXPEDITION_RUNNER` too: a shell with it set makes the session a runner. A tmux server for the copy starts with them unset too, because its windows get its variables. `install` prints one `warning:` line that names each path variable its own shell sets, and one more when it sets `EXPEDITION_RUNNER`.
- Not changed in the copy: `CHANGELOG.md`, `scripts/migrate/` and `example/`, the names of the `EXPEDITION_` variables and the default session names. The copy has no `roll-over` skill of its own: it uses the one of this machine.
- `install` writes the copy into a new folder and searches it for each name that it changes; a line still found is printed with its file, and `install` exits 1 and installs nothing. Then the copy replaces the files of a copy of that name; the registry and the state folder of the copy stay. The file `.test-copy` of the copy holds the worktree, the skill folder in it, its commit, whether it had uncommitted changes, and the time.
- `remove <name>` stops the note watcher of the copy, then deletes the folder of the copy, its registry and its state folder.
- `list` prints one line for each copy: its name, the folder and the commit it was made from (`+uncommitted` when it had uncommitted changes), the time, and the count of its runner and spec writer entries that are not stopped.
- Refuses, exit 1, with one line that says why and what to do, and writes nothing: the name of the skill itself, of its old Orca name or `roll-over`; a name that is not lowercase letters, digits and hyphens (no dot: version 2.3 is `v2-3`); a folder `~/.claude/skills/<name>` that is a link or that has no `.test-copy`; `install` run from a copy; `remove` while an entry of the registry of the copy has a live window, or while the windows of its tool cannot be read (the `orca` command does not answer).
- Never writes a file of the skill it is run from, nor the live skill, its registry or its state folder.
- Example: `python3 -I <skill>/scripts/dev/test_skill.py install expedition-v2-3`, then `/expedition-v2-3 discuss <release>` in a new `claude` session.
- When: before a branch of the skill goes live, to test it beside the live skill

### dev/test_run.py

- Command: `python3 -I ~/.claude/skills/<name>/scripts/dev/test_run.py <name> tmux`, and the same with `orca`; `--keep` keeps what the run made. `<name>` is a test copy that `dev/test_skill.py install` made; install it again after each change of the skill, because the run uses the files of the copy.
- It makes a new git repository `zzt` in the folder `expedition-test-run/` of the temporary folder of the user, the same path for each run (a run deletes the folder of the run before it), and runs one small release `v9.9.x` in it with real `claude` sessions on `opus`, started with `--dangerously-skip-permissions`. It takes the place of the owner: it types the owner's words into the lead. It reaches each window only through the steps of `run/transport/` of the copy.
- `tmux` runs on a tmux server of its own, which it starts with every `EXPEDITION_*`, `NUDGE_*` and `ORCA_*` variable unset and ends at the end. `orca` opens its tabs in the Orca workspace of the caller and closes them at the end. `claude` asks once whether it trusts the folder of the project, and keeps the yes for that path: the `tmux` part answers it; in an Orca tab the `orca` command sends no key into that question, so the person answers it in the tab of the lead, or runs the `tmux` part first. The lead starts through a launcher that unsets every `EXPEDITION_*` and `NUDGE_*` variable, so no variable of a session of the live skill reaches a session of the run.
- The thirteen steps, each with a time limit (a constant at the top of the script), and one line `step <n> <what>: pass|fail|skip (<seconds> s)` as each ends:
  1. project: the repository with `hello.txt`, the release from `plan/new_release.py` of the copy and a process file; `status/report.py` exits 0.
  2. lead: a window with `claude`, `/<name> discuss v9.9.x` typed; the registry of the copy has the lead entry of that window, named `zzt-9.9-L`, or the next number (`zzt-9.9-L2`) when an earlier run left a lead entry; that name differs from the name of the entry of the earlier run.
  3. item: a remark typed (a second line `second` in `hello.txt`), then `iterate` once the lead posted the item; an item file and a decision file with `decider: you`.
  4. spec writer: the fork entry `zzt-9.9-E1` has a live window of the tool of the run; the voice line is its first typed line.
  5. specs and go: a spec folder with a task file, the Ownership table in `plan/epics/E1.md`; the fork entry is stopped and its window is closed.
  6. runner: the runner entry `zzt-9.9-R` has a live window, and `RUN E1` is in its transcript.
  7. build and merge: every milestone of E1 is `done` in the status file; `master` has a merge commit; `hello.txt` on `master` has the line `second`.
  8. news: `status/data/news.json` held an entry whose first line starts `E1: done`.
  9. quick item: a small remark typed, with no other word; `run/quick.json` has it `ready` with a commit on `master`, and no new item file, decision file or spec folder; then `perfect` typed: `approved`, with one new decision file.
  10. unattended: `unattended` typed with two small changes; `run/unattended.md` is ended, both changes are on `master`, and each quick item is `approved` with no word of the owner.
  11. note watcher: the pid file of the copy names a live `nudge-watch.sh` of the copy; its log has no error line from the run.
  12. apart: the registry and the state folder of the live skill hold no entry and no file of a session of the run, and the pid of its note watcher is the same; no process of the run ran a script of the live skill, and no transcript of a session of the run names a file of it.
  13. end: `run/runner.sh stop` of the copy for each runner and spec writer of the run; each window of the run closed; the tmux server ended. Not with `--keep`.
- A failed step ends the steps 3 to 10, which print `skip`; the steps 11 to 13 always run. It prints what the step waited for, the last 40 lines of the screen of each window of the run, and the path of the temporary folder, which stays. The last line is `test run <tool>: passed`, exit 0, or `test run <tool>: failed at step <n>`, exit 1. With `--keep` one more line gives the commands that end what was kept.
- Refuses, exit 2, with one line that says what to do, and opens no window: a name with no `.test-copy` in `~/.claude/skills/<name>`; `tmux` with no `tmux` command; `orca` from a shell that is not in a terminal of the Orca app, or with no `orca` command; a registry of the copy with an entry of `v9.9.x` that is not stopped (a run kept with `--keep`).
- Never types into, reads, renames or closes a window that the run did not open, and never writes the registry or the state folder of the live skill. It writes the registry of the copy only through the scripts of the copy: the lead entry of an earlier run stays. A fault that a run finds is not fixed by the script: the failed step is the result.
- A fresh install (D79): `--skill <project>/.claude/skills/expedition --home <folder> tmux` runs the same steps on the skill folder that `npx skills add` made in a git project, in that project. Every session and every script of the run gets `HOME=<folder>` and `CLAUDE_CONFIG_DIR=<folder>/.claude`, so the registry, the state folder, the transcripts and the config of the run are under `<folder>/.claude`, and no session sees a skill under `~/.claude/skills/`. The caller puts a login in the environment of the script (`CLAUDE_CODE_OAUTH_TOKEN`): a new config folder has none. Step 3 types the words of the README: `A` in place of `iterate`, then `compose delegate`; step 8 then types `progress`, and the reply of the lead names `E1`. Step 9 takes the watcher by the path of the link or of its target. Step 10 also fails on a transcript that names `~/.claude/skills/expedition/`. The run keeps the project and the folder. tmux only. Refuses, exit 2: one of the two options alone, a skill folder with no `SKILL.md`, a home folder that does not exist, a project that is not a git repository or has `v9.9.x` already.
- Example: `python3 -I ~/.claude/skills/expedition-v2-3/scripts/dev/test_run.py expedition-v2-3 tmux`
- When: after `dev/test_skill.py install`, before a branch of the skill goes live, one time for each tool
