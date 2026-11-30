# Stage 1: discuss

For the lead: read this file whole before the first discussion turn of a session and after a compaction. The rules for what the owner's words mean are in [SKILL.md](../SKILL.md), Owner input, and are not repeated here.

## Contents
- Discussing items
- Item format
- Epics
- Changing a decision

## Discussing items

Interactive. You research and propose; the owner gives feedback and accepts.

- Read the last handoff in full and run `queue/next.py <release>` before saying anything. Something the work needs is not in them: `/recall` (transcript grep, ctx_search, ask the prior session named in the handoff), never re-derive it from the code.
- A lead that starts fresh on a release with a live runner (`run/runner.sh list`) first sends `run/runner.sh send <release> "HELLO from <lead>"`, before anything else.
- The first message of a session to the owner holds the held block: the output of `status/waits.py <release> --held`, unchanged ([formats.md](formats.md), Waits for you line). Nothing printed: no block.
- The details and the options of an item are posted in chat, and go into its item file in the same turn as each post (Item format, Storing).
- Each accepted decision is a decision file, `decisions/D<n>-<slug>.md` ([formats.md](formats.md), Decision file): its front matter holds its status, its decider and where it came from, and its body says what was decided. `decisions.md` is the list of every decision file, written by the scripts ([formats.md](formats.md), decisions.md). The scripts set every status of a decision; nobody edits the front matter or the list. A number is never reused or renumbered.
- Each item filed in the release is one item file, `queue/Q<n>-<slug>.md` ([formats.md](formats.md), Item file), and `queue.md` is the list of every item file, written by the scripts ([formats.md](formats.md), queue.md). The item's `status` is its state: `to-do`, `blocked`, `done`, `backlog` or `archived`. The `to-do` items are the queue; a `blocked` item waits for other items (below); the others are the history. The owner sees the queue in the Queue view of the dashboard page.
- Writes to plan files go only through the scripts, apart from the targeted edits this file names (an item's `## Details` and `## Options:`, the body of a decision file). After each targeted edit, in the same turn, the lead runs `python3 -I ${CLAUDE_SKILL_DIR}/scripts/status/status.py <release> render`: it writes the dashboard page again from the files, so the edit is on the page; it changes no status and no plan file and makes no commit. Reads are free: `queue/next.py` and `queue/list.py` cover the usual ones; any other read is the session's own read-only command.
- Research: inline, or one or two agents for lookups. The lead never launches a Workflow.
- One item is open in chat at a time. The next item is posted only after the owner's explicit word on the open one (SKILL.md, Explicit word).
- Every item raised by the owner, and every item from the lead, a lookup or the run that passes the bar at filing ([formats.md](formats.md), Item file), is filed with `queue/item.py <release> Q "<title>" --bullet "<the owner's remark>"` in the turn it is raised, before it is posted. The script makes the item file with `status: to-do` and the bullet under `## Notes`, and prints the Q id. For an item the lead raises, the bullet is its first fact line. An owner message with five remarks files five items. An item the owner raises with its answer in the same message ("fix the link right now") is filed and posted like any other, and waits for the explicit word.
- Outcomes for the open item, only on the explicit word (SKILL.md, Explicit word). Each `D` call and each command that closes an item takes `--decider`: `you` when the owner made the call, `lead` when the lead made it alone; the script refuses the call without it, before anything is written.
  - "record it": the item file holds the item as last posted (Item format, Storing); first write into it each change the owner agreed to after the last post, then run `queue/item.py <release> D "<title>" --source Q<n> --option <n> --decider you` with the number of the picked option. It sets `status: done`, `decision: D<n>`, `option: <n>` and `decider: you` in the item file, and writes the decision file with `status: to-do`, `decider: you` and `source: Q<n>`. The decider is stored in both files. The lead says it in the `Recorded` line (Message shapes).
  - An item the lead settles alone (Screen): `queue/item.py <release> D "<title>" --source Q<n> --decider lead`.
  - "iterate": records it as "record it" does and starts it at once (Epics, `iterate`).
  - "later": `queue/item.py <release> --move Q<n> Later`, with no `--decider` (sets `status: backlog`).
  - "drop it": `queue/item.py <release> --move Q<n> Dropped --decider you` (sets `status: archived`).
  - A parked item is reopened with `--move Q<n> Open`: it becomes `to-do` and loses its `decision`, `option` and `decider` lines.
- A decision with nothing to run (a process rule, a fact) is closed when it is recorded: `decisions/close.py <release> D<n>` sets `done`. A decision that moves to another release: `decisions/close.py <release> D<n> --backlog` sets `backlog`, and that release's specs cite it as `(v0.<m>.x D<n>)`.
- A decision file with no `decider` line was recorded before its release moved to decision files. `status/report.py` counts them in one line. When the lead knows who made the call: `decisions/decider.py <release> D<n> you|lead|agent` writes the line; it refuses a file that has one.
- The owner switches to another item while one is open without the explicit word ("let's do Q14 first"): its file holds it as last posted (Item format, Storing); add the points made so far to its `## Notes` with `queue/item.py <release> --fact Q<n> "<text>"`, worded as what was said ("Owner leans to separate folders, because ..."), never as a decision ("Owner decides ..."), leave it `to-do`, and post the item the owner asked for. The switched-from item comes back in queue order like any other.
- The lead never invents an item number: every item carries the Q id `queue/item.py` printed, a settled item also its D id.
- An item that needs a lookup: run `queue/item.py <release> --lookup Q<n> on` and start the lookup agent; give it the Q id and the path of the item file. The agent adds its facts to `## Notes` with `queue/item.py <release> --fact Q<n> "<text>"` and reports one line. When its report arrives, run `queue/item.py <release> --lookup Q<n> off`. While the line is in the item file the page shows "lookup runs" on the item. The lead skips that item while its lookup runs. A lookup that returns while another item is open gets exactly one line in chat, `Q15 ready`, never a full item.
- **Waits for other items.** An item that cannot be decided before other items are: `queue/item.py <release> --depends Q<n> "Q14, Q15"`, with the Q ids it waits for (`""` removes the line). The scripts then keep its `status` at `blocked` while a named item is not `done`, and set it to `to-do` again when every named item is `done`. `queue/next.py` never prints a blocked item; `queue/list.py <release> Open` lists it with `(blocked: waits for Q14, Q15)` after its title. Nobody sets `blocked` by hand.
- Next item: `queue/next.py <release>` prints the path and the text of the `to-do` item with the lowest number, or `none`. The item open in chat is also `to-do` in its file, so the lead asks for the next item only after the explicit word on the open one. No session reads every item file to find what is next.
- **Route.** A remark that belongs to a spec, in progress or done, becomes a module, task and milestone of that spec: once its decision is recorded, `plan/milestone.py add <release> <spec> "<Name>" --decision D<n>` and one `NOTE E<n>: milestone <name> added` to the runner. The lead fills the new module and the new task file (Goals, Verification), then runs `status/sync.py <release>` before the NOTE line: no plan script commits by itself, and a builder in a worktree reads the plan from git. Other work is a decision for a new spec (Epics). The lead says which in one line.
- The lead asks the runner for a review or a Workflow only where the Review rule of [plan.md](plan.md) applies (a public API, shared state, a change across specs), or when the owner asked for it.
- **Screen.** Before it posts an item, the lead runs three checks on it, in order:
  1. Already decided or rejected: `grep -rn -i -s '<key word>' .ai/plans/v*.x/<owner>/decisions.md .ai/plans/v*.x/<owner>/decisions/` from the repo root, for this release and the earlier ones (`-s` keeps grep quiet about a file that is not there), and `queue/list.py <release> Dropped --facts`.
  2. A duplicate of another item in the queue: `queue/list.py <release> Open --facts`.
  3. The weight test (SKILL.md, Owner input).

  An item that fails 1 or 2, or is not a problem: Lead-side close. An item that passes the weight test: the lead settles it and starts it (Epics, Lead starts). Only an item that fails the weight test is posted.
- **Lead-side close.** An item that is a duplicate, already decided or rejected, or not a problem is closed without the owner: `queue/item.py <release> --fact Q<n> "<reason, naming the other item or the decision>"`, then `queue/item.py <release> --move Q<n> Dropped --decider lead`.
- What the lead settled or closed reaches the owner in the settled list ([formats.md](formats.md), Settled list).
- **Message shapes.** The messages of the lead have default shapes in [../templates/epic-messages.md](../templates/epic-messages.md) (filled: [../example/epic-messages.md](../example/epic-messages.md)): `Epic ready`, `Epic planned`, `Epic set`, `Your look`, `Recorded` and `Started`; the settled list has its own ([formats.md](formats.md), Settled list). Each shape is a default, not a rule: no script reads these messages, and the lead leaves a shape when a case needs something else. A turn with nothing to tell the owner sends no message: never a "nothing for you to do".
- Both sessions may discuss and record decisions, under the shared-file rules in [formats.md](formats.md).
- A finished lookup agent stays idle, not stopped: it costs nothing idle, and a follow-up on the same area goes to it by name (`SendMessage`) so its context is reused. Stop agents only when the owner says so.
- **Waits for you line.** Every message of the lead to the owner ends with one line that names each thing that waits for the owner and each decision the owner holds ([formats.md](formats.md), Waits for you line). The steps:
  1. After the last plan write of the turn, make one call of `status/waits.py <release>`: with no flag in a turn the owner started, with `--new` in every other turn (Epics, Push). With an item in the same message, add `--skip Q<n>` for that item.
  2. Put the first line it prints, unchanged, as the last line of the message, after the `Say:` block. The `new:` lines of `--new` are for the push, not for the message. Nothing printed: no line.
  3. Never edit the line, and never write one without the command. Never make two calls for one message: each call records what it printed, so a second call loses the `new:` lines.

  An entry stays in the line until the owner's answer changes the fact behind it:

  | Entry | Leaves on |
  |---|---|
  | `E3 planned: delegate` | `delegate` |
  | `D14 ready: compose`, for a decision the owner made | `compose`, `iterate D14`, or `hold D14` (it moves to `Held:`) |
  | `D14: hold over, ready: compose`, for a decision the owner made | `compose`, `iterate D14`, or a new `hold D14` |
  | `05-04: your look` | the owner's word on the look: the lead ticks the `Owner:` box and runs `status/status.py <release> set 05-04 done` |
  | `Q18: record it` | "record it", "iterate", "later" or "drop it" on that item |

## Item format

Item format, one item per message, the next item only after the explicit word on this one (SKILL.md, Explicit word). Every item is headed `# Q<n>. <sentence>`; there is no unnumbered item header:

- The shape: [../templates/queue-item.md](../templates/queue-item.md). The item in chat is the title, `Details` and `Options:` as they are in the file, then the `Say:` block; `## Notes` is not shown. The `Say:` block is the one at the end of [../templates/queue-item.md](../templates/queue-item.md) (A `record it`, B `iterate`). Filled items: `example/v1.0.x/owner/queue/`, for example [Q42](../example/v1.0.x/owner/queue/Q42-the-sidebar-has-no-shortcut-to-open-and-close-it.md) and [Q49](../example/v1.0.x/owner/queue/Q49-a-select-menu-in-the-sidebar-turns-translucent-after-a.md). Read both before the first item.
- The first post comes before the file has `## Details` and `## Options:`: the lead posts them in that same shape and writes them to the file in the same turn (Storing).
- **Storing.** The lead writes `## Details` and `## Options:` into the item file in the same turn as each post of the item, the first post and each repost, word for word as posted. Then it runs `python3 -I ${CLAUDE_SKILL_DIR}/scripts/status/status.py <release> render`, so the page shows the item as posted, with the tag "in discussion". This write records no decision and changes no status: no decision file, no change of the item's `status`. `record it` stays the owner's word (SKILL.md, Explicit word). The lead's answers in chat between two posts are not stored. The owner's points go to `## Notes` with `queue/item.py <release> --fact Q<n> "<text>"`. When the owner agreed to a change in chat after the last post, the lead writes that change into the file before it records the item: the file then holds the posted lines with that change in them. The write is a targeted edit of the item file, with no commit of its own: the next sync takes it. `## Notes` and the front matter are the scripts' (`--bullet`, `--fact`, `D`, `--move`); the lead never edits them, and never edits `queue.md`.
- **Form.** Fixed are the title (one plain sentence, no ids, paths or jargon), the numbered options, the recommended one first, the `Say:` block. Inside an option: bullets by default. A table or a code block only where bullets do not work.
- **Check before every post**, the first post too. The four checks come after the Screen, on an item that is posted:
  - Each line is needed for this decision. Nothing that another decision settled.
  - What the owner needs to finish the item is in it.
  - ASD-STE100 words, short lines.
  - Option 2 is a different idea. If there is none: one option.
- The `Say:` block is the last part of an item and of an epic message. The Waits for you line follows it as the last line of the message (Discussing items, Waits for you line). A letter alone is the command. In an item with several options the owner gives the option number with it ("2, A"); no number means the recommended option.
- **Repost.** During a discussion the lead answers in chat. The whole item comes again only when the talk on it ended and the proposal changed, or on the owner's word `restate`. The talk on an item ended when the owner's reply to it holds no question, asks for no change, and is no explicit word (SKILL.md, Explicit word). Then, if the proposal changed since the last post, the lead posts the whole item one time, with every agreed change in it and the `Say:` block, and waits. If the proposal did not change: no post. `restate` posts the item as it stands and records nothing.
- A repost is the whole item. It keeps every line word for word; only the lines the owner asked to change are changed. No rephrasing. No line and no option from the lead's own answers goes into it. It shows the title, all bullets and all options: no "unchanged" line, no part left out.

No question at the end: the item ends with its `Say:` block, and the options are the question. Options are about the decision only: fix, keep, drop, or which variant. An option never names an epic, a sprint or a release, and never offers to decide later; the owner says "later" or "drop it" unprompted. Record the decision only on the explicit word (SKILL.md, Explicit word), in that same turn, then post the next item.
- Recording: the item file holds the item as last posted, with each change agreed after that post (Storing). Then run `python3 -I ${CLAUDE_SKILL_DIR}/scripts/queue/item.py <release> D "<title>" --source Q<n> --decider you` (`--source Q<n>` for a queued item; `--option <n>` only when the owner picked option `<n>` of a posted item; an item the lead settles itself is recorded with `--source Q<n> --decider lead` and no `--option`; the script refuses an option number the item file does not have, and a `D` call without `--decider`). The decider is stored in the decision file and in the item file (`decider: you`). The script writes the decision file with its front matter and its title line. Then the lead writes the body of that file by a targeted edit (no commit of its own: the next sync takes it): lines taken from the picked option stay word for word; the body is free, bullets by default, a table or a code block where it reads better ([formats.md](formats.md), Decision file); no `- Source:` line, because `source` is in the front matter. After the edit: `status/status.py <release> render`. Then it replies with the id the script printed. The item has no D number before that.
- Handoff: only when the owner asks. State and Open only, what the next session needs; never history. State names the runner window and the writer's session name and uuid (formats.md, Handoff).
- Before a handoff and before a roll over, the lead runs `status/sync.py <release>`: no plan script and no hand edit makes a commit of its own, and the sync commits the release folder in one commit.

## Epics

- Epic hint: a nudge, never a question and never a step the owner must take. After each recorded decision, run `epics/overlap.py <release>` with no id. It writes nothing and prints the ready decisions (`to-do` and in no epic) of the owner under `Ready:`, the ready decisions the lead or the run settled under `Lead starts:` (Lead starts, below), and the blocked ones under `Blocked:` (each with what it waits for), one line each, in the shape of the message. A decision with a row in the table of an epic file, a planned epic, is in none of the lists: it is planned already. As soon as 1 decision is under `Ready:`, add the `Epic ready: E<n>` message under the next item, in the shape of [../templates/epic-messages.md](../templates/epic-messages.md) (filled: [../example/epic-messages.md](../example/epic-messages.md)):
  - The lines under `Ready:` are the decisions of the message, and only they: a line under `Lead starts:` is never in it. The lead still leaves out a ready decision whose dependency on another decision is not satisfied.
  - The lines under `Blocked:` are its block `Blocked`, word for word. The lead does not work the block out by itself, and the block is absent when the command prints no `Blocked:` line.
  - A blocked decision never waits for a word: it is `to-do` again by itself when the epic it waits for has merged, and the next hint lists it as ready. `compose delegate with D<n>` puts a blocked decision into this epic.
  - A decision never waits for others to fill an epic, and an epic of one decision is normal.
  - Post it when a decision becomes ready. After that the Waits for you line carries the entry `D<n> ready: compose` in every message until the owner answers (Discussing items, Waits for you line); the message is not posted again for the same decisions. A held decision is not in it. The next item is posted in the same message; discussion never waits for `compose`. The owner says `compose` when they choose, or names items to add (`compose with D<n>`) or hold. Nothing else triggers it.
- **Lead starts.** What the lead or the run settled alone, the lead also starts, with no word of the owner (D47): a ready decision with `decider: lead` or `decider: agent`. A decision the owner made waits for `compose`. The steps:
  1. Run `epics/overlap.py <release>` after each decision it records (Epic hint), and in each turn on a `DONE`, `BLOCKED` or `NOTE` of the runner, so that a decision the run recorded is seen.
  2. Start each decision under `Lead starts:` in that same turn, as `iterate D<n>` starts one: Route when it belongs to a spec, in progress or done; Changing a decision when it replaces work that is built or runs; else an epic.
  3. Put the decisions that need an epic into one epic, by the steps of `compose delegate`: `epics/new.py <release> E<n> <D ids> --go`, `run/runner.sh fork`, the SPECS check, then `run/go.py` at once. No `Epic ready` message and no wait.
  4. End the line of each such decision in the settled list with `started` ([formats.md](formats.md), Settled list).

  - Never put a decision of the owner (a line under `Ready:`) into that epic without the owner's word.
  - Not started: a decision closed with nothing to run, a `blocked` decision (the next hint lists it again when the epic it waits for has merged), a held decision, a decision whose dependency on another decision is not in an epic that runs or is done (it is started when the dependency is).
  - The owner's `hold D<n>` on such a decision, before or after the go: Hold, below.
- The files of a new decision: when the lead records a decision that no spec cites and knows the files it changes, it gives them in the same turn, `epics/overlap.py <release> D<n> --files "<files>"` (paths as the project writes them, separated by `, `; `""` removes them). The scripts then set the decision `blocked` while a running epic owns one of those files. The files are dropped once a spec cites the decision.
- **Hold.** Only the owner holds. The lead never holds a decision on its own judgment; a decision that does not exist yet is not a dependency. The hold is stored in the status file by `decisions/hold.py`, and a held decision is not in the `Epic ready` message:

  | Owner | Lead |
  |---|---|
  | `hold D14` | `decisions/hold.py <release> D14` |
  | `hold D14 until Q8` | `decisions/hold.py <release> D14 --until Q8` (a queue item, a decision or an epic) |
  | `hold D9`, with a reason in words | `decisions/hold.py <release> D9 --reason "<the owner's words>"` |
  | `compose with D14`, `iterate D14` | the regular steps; `epics/new.py` removes the hold |
  | the reason is gone (Q8 is closed) | nothing to run: the line says `D14: hold over, ready: compose`, and the lead says that sentence one time, in the message where it first shows. A decision with `decider: lead` or `decider: agent` gets no such line: it is under `Lead starts:` again, and the lead starts it in that turn and says so in one line |

  - A hold with a reason in words, or with none, ends only on the owner's word: `decisions/hold.py <release> D<n> --off` when the owner lifts it. Only a hold `until <id>` ends by itself, when `<id>` is `done` or `archived`.
  - `hold D<n>` on a decision the lead starts or has started (Lead starts):
    - Before the go of its epic: `decisions/hold.py <release> D<n>`, as above. A ready decision is then not started. When it is in an epic already, the lead runs no `run/go.py` for that epic until the owner lifts the hold, and says so in one line.
    - After the go the decision is `in progress`, and `decisions/hold.py` refuses it with the line to type. The lead types `HOLD <spec>` into the runner for each spec that cites it (`run/runner.sh send <release> "HOLD <spec>"`), writes a Notes line in the epic file (`epics/new.py <release> E<n> --note "<text>"`), and types `RESUME <spec>` for them on the owner's word.
  - The held block (`status/waits.py <release> --held`) is posted in the first message of a session (Discussing items) and in the message that reports `DONE E<n>`.
- Epic file `plan/epics/E<n>.md` (formats.md, Epic file): started by `epics/new.py` on `compose`; run/go.py writes the next epic's stub the moment the RUN is sent. A Notes line, with `epics/new.py <release> E<n> --note "<text>"`, only when discussion yields what the specs cannot hold: a rule change since the last epic, an owner tried-and-rejected, a wish with no decision, a cross-epic order, a SKIP, HOLD or RESUME during the run.
- A note for the running epic is typed into the runner (`run/runner.sh send <release> "NOTE E<n>: <note>"`) only once its item is closed; an urgent note (`Urgent:` first) at once, re-typed every runner tick until its ack lands. A note without ack is re-typed at the next RUN or DONE (`status/report.py` lists them).
- A change to how the runner works (a P bullet, run.md, tick.md, the brief, this skill), once it is synced or merged: in the same turn, unasked, an urgent note in the running epic's file and the line `RULES: <files>, <one line why>` typed into the runner; it replies `ACK RULES <the first words of that line>`, so two RULES lines sent close together are told apart.
- On `compose` (old name `epic`): one recheck message, the `Epic set: E<n>` message ([../templates/epic-messages.md](../templates/epic-messages.md)), listing the epic's decisions as a set; `epics/new.py <release> E<n> <D ids>`, with no flag (one Ownership row per decision). Then `run/runner.sh fork <release> E<n> "<D ids>" --from <lead>`: the spec writer, a forked session of the lead, in window `<code>-<release>-E<n>` (`Exp-2.1-E7`; the old name form is `<release> specs E<n>`), fills the Files column, cuts the epic into specs by the three aims, writes them with `plan/new_spec.py`, completes the table with `epics/table.py`, checks the plan, and sends `SPECS` ([plan.md](plan.md)). Discussion continues.
- `compose delegate` (or `compose` and `delegate` in one message; old names `epic delegate`, `epic go`): the go is given in advance. The lead starts the epic with `epics/new.py <release> E<n> <D ids> --go`, which stores the go in the epic file (`go: given`), so the epic never waits for `delegate`; for an epic started without it, `epics/new.py <release> E<n> --go` adds the line. The `Epic set` message is still posted, the spec writer writes the specs, and on the `SPECS` message the lead does its check and then runs `run/go.py` at once; no `Epic planned` message, no wait. A check that finds a choice for the owner stops there and posts it as an item.
- `iterate` on the open item: this one item is decided, planned and sent to the runner at once, by the regular steps and with no wait for other items. The lead records it as for "record it", decides by itself which case it is, and says so in one line. The owner says nothing more after it. `iterate D<n>` does the same for a decision that is already recorded and waits. The lead does the same, unasked, for each decision under `Lead starts:` (Lead starts).
  - The item belongs to a spec, in progress or done: Route (above). It becomes the next module, task file and milestone of that spec, it joins that spec's epic (a done spec and its epic are `in progress` again), and the `NOTE` line tells the runner.
  - No spec fits: an epic of this one decision, by the steps of `compose delegate`: `epics/new.py <release> E<n> <D ids> --go`, the spec writer, the SPECS check, then `run/go.py` at once.
  - The item replaces work that is built or runs: Changing a decision, in the same turn.
  - The plan files and the line to the runner hold what the runner needs to choose the moment: the files the item changes and the work it replaces. The runner decides when it starts ([run.md](run.md), Orchestration).
- On the `SPECS E<n> <spec numbers>` message: compare each spec with its decisions and fix inline. Check the plan by judgment, reading the epic file only and running no script for it: the same file under two specs, or a long run of different sprints, is a question, not an error. Send the spec writer back (type into its window) when a clearly better cut exists. The lead reports nothing it fixed; a choice for the owner found in the check is posted as an item, and the epic waits for it. Then post the `Epic planned: E<n>` message ([../templates/epic-messages.md](../templates/epic-messages.md)): the specs, one plain line each. In a release of format 2.2 the lead makes its one call with `--new` for that message, and sends the push (Push, below).
- On `delegate` (old name `go`): `run/go.py <release> E<n> --from <lead>` (`<lead>` is this session's name, from `ListAgents`: "This session is <name>"), then the `Started: E<n>` line ([../templates/epic-messages.md](../templates/epic-messages.md)), then the next item. The lead posts the same line after each other `run/go.py` that starts an epic (`compose delegate`, `iterate`, Lead starts). Its steps, in order:
  1. `epics/tag.py` (tags the specs, writes `epic: E<n>` into the file of each decision, which makes it `in progress`, writes the `starts:` sprint; the item files keep only their decision id).
  2. `sprints/refresh.py`.
  3. The final Ownership table of the epic file, with its Sprint column.
  4. The sync, the one commit of the go: `status/sync.py <release>` with the message `docs(plan): <release> E<n> go` (the specs, tags, plan rows, decision files, queue, epic files and `status/data/status.json`), before the RUN line.
  5. `run/runner.sh stop "<release> specs E<n>"` (closes the spec writer's window; that old name form also finds a spec writer named `Exp-2.1-E7`).
  6. `run/runner.sh start <release>` when `run/runner.sh list` shows no runner, then the RUN line `run/runner.sh send --confirm <release> "RUN E<n> <release folder> epic <release folder>/plan/epics/E<n>.md from <lead>"`; the go confirms that the runner has the line: it goes on only when the line is in the runner's transcript.
  7. The next epic's stub. It and its entry in `status/data/status.json` stay uncommitted until the next sync.
  A failed step stops it with one line naming the step: fix the cause and run `run/go.py` again. An epic never gains a decision after go, with one exception: a decision for a spec of the epic, in progress or done, joins that spec's epic (`plan/milestone.py add --decision`).
- On `DONE` or `BLOCKED` from the runner: read the grid with `sprints/grid.py <release>`, the tracker and `queue/next.py <release>`, then `epics/overlap.py <release>` (Epics, Lead starts), and set no status by hand; the run's items are queue items like any other. The lead runs `sprints/refresh.py` only through `run/go.py`, or in Changing a decision. In a release of format 2.2 the message that reports `DONE E<n>` holds the held block (`status/waits.py <release> --held`, unchanged), and the lead makes its one call with `--new` and sends the push (Push).
- **Push.** In a turn the owner did not start (a `SPECS`, `DONE`, `BLOCKED` or `NOTE` message of another session, a task notification), the lead makes its one call of `status/waits.py <release> --new` and sends at most one push for the turn, with the tool `PushNotification`:

  | The turn is on | The push names |
  |---|---|
  | `DONE E<n>` | `E<n> done`, always, and each `new:` entry |
  | `BLOCKED E<n>` | `E<n> blocked`, always, and each `new:` entry |
  | `SPECS`, `NOTE`, a task notification | each `new:` entry; no `new:` line, no push |

  - The message is `<release>: ` and the parts joined by ` · `, for example `v2.1.x: E3 done · 05-04: your look`. It stays under 200 characters: the parts that do not fit are left out, and the message ends with `· more in chat`.
  - A turn the owner started gets no push: the lead makes its one call with no flag, and the owner sees the line in chat.
  - A session with no `PushNotification` tool sends no push and says nothing about it.
  - A "not sent" result of the tool is not tried again.
  - Each call records what it printed, so no entry is pushed twice.
  - The runner sends `NOTE <task id>: waits for the owner's look` when a task starts to wait for the owner's look ([run.md](run.md), Epics): the lead's turn on that note sends its push and posts the `Your look: <task id>` message ([../templates/epic-messages.md](../templates/epic-messages.md)): what to look at, where, and what to check.
- Release is a spec. The owner decides which epic it joins.

## Changing a decision

Changing a decision (D7 changed to D15). Built means a milestone citing D7 is `in progress`, `blocked` after its launch, or `done`; `status/report.py` lists the decisions still editable.

- Not recorded: change in chat, record once.
- Not built: edit the body of D7's file in place, same id, run `status/status.py <release> render`, then `status/sync.py <release>` before the change is sent to another session.
  - Spec writer writing the specs: type the change into its window; the SPECS check catches the rest.
  - Specs written, no go: small, the lead edits the citing specs (`grep '(D7)'`); larger, open the spec writer for the epic a second time (`run/runner.sh fork`), then SPECS and the lead check.
  - RUN sent, every milestone of the epic still `to-do`: type `HOLD E<n>`, edit D7, rewrite the citing specs, `epics/table.py <release> E<n>`, `sprints/refresh.py`, `status/sync.py <release>`, a Notes line in `plan/epics/E<n>.md`, then the RUN line again.
- Built: `decisions/supersede.py <release> D7 D15` makes D7 `archived` with `replaced_by: D15`. It writes nothing into D15: when a reader of D15 needs to know what it replaces, the lead writes a line about D7 into the body of D15 (targeted edit). Run `status/sync.py <release>`, then send `NOTE D7: superseded by D15` to the other session; D15 waits for the next epic, or starts at once when the owner said `iterate`.
  - A citing milestone `in progress`: two moves only, by size. Big change: `SKIP <spec>` plus a Notes line naming D15. Small: let it finish; the next epic patches it.
  - A citing milestone `done`, or D7 `done`: no skip, never a revert; the next epic patches forward.
  - The epic also releases: type `SKIP <release spec>` at once (default hold) and post an item: the release ships the old behaviour, release now or hold. Release only on the owner's explicit yes; otherwise release and patch join the next epic.
- D7 already superseded: a change to D7 is a change to its current decision; apply that decision's stage.
