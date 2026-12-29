# File formats

## Contents
- Shared rule
- Shared files
- queue.md
- Item file
- Settled list
- Progress reply and reports
- Waits for you list
- decisions.md
- Decision file
- Epic file
- The grid
- Milestone status
- Tracker
- Status
- Run file
- process.md
- Handoff

## Shared rule

Every item has an ID: the `# Q<n>.` title of an item file, the `# D<n>.` title of a decision file, a heading elsewhere. Its first bullet is required and self-explanatory: a reader understands the item from it alone. A decision file is the one exception: its body is free, and no bullet is required (Decision file). Everything after it is open-ended, but in bullets. Templates: [../templates/](../templates/).

## Shared files

The decisions (`decisions.md` and the decision files in `decisions/`), the queue (`queue.md` and the item files in `queue/`) and the epic files are written by both sessions, lead and runner.

- The front matter of a decision file and the list `decisions.md` are written by the scripts only: `queue/item.py` (a new file), `epics/tag.py` through `run/go.py` (`epic`), the status rule in every status chain (`sprints/refresh.py`, `sprints/mark.py`, `status/status.py`, `plan/milestone.py`) and every call that writes a decision, `decisions/close.py` (`done` or `backlog`), `decisions/supersede.py` (`archived`, `replaced_by`) and `decisions/decider.py` (`decider`). A session writes only the body of a decision file.
- Re-read the file right before every write, make a targeted edit, write it at once. No held edits. No write gets a commit of its own: the next plan commit (a go, a merge) takes the release folder ([../SKILL.md](../SKILL.md), Scripts).
- The next D or Q number is read from the file at write time, never from memory.
- Ids come only from `python3 -I <skill>/scripts/queue/item.py <release> D|Q "<title>"`, never typed. It locks, writes the decision file or the item file and prints the id, with no commit; the session then writes the body of the decision file.
- No id is mentioned in chat or a tracker before it is allocated: refer to the item by its title.
- An id never changes after allocation.
- A duplicate filed twice keeps both ids. The later item gets the fact `Same as Q<n>.` and is closed with `queue/item.py <release> --move Q<n> Dropped --decider lead` (`status: archived`).
- Fallback rule: a session that finds its own id taken renumbers its own item only, never the other's. With `queue/item.py` this no longer happens.
- Agents on milestone branches never edit `decisions.md` or a decision file.

## queue.md

One file per release, in the release folder root, template [../templates/queue-list.md](../templates/queue-list.md), filled in [../example/v1.0.x/owner/queue.md](../example/v1.0.x/owner/queue.md): the list of every item filed in the release, one line per item file. Every owner remark that is not a quick item, and every other item that passes the bar at filing (Item file), is filed in the turn it is raised.

```md
# Queue, <release>

- [Q1](queue/Q1-<slug>.md): <title>
- [Q2](queue/Q2-<slug>.md): <title>
```

- One line per item file, in the order of the numbers, linked to the file. No status, no decision, no tag: those are in the item file.
- The scripts write the whole file again after each change of an item (`queue/item.py`, `plan/milestone.py`). Nobody edits it by hand; `status/report.py` flags a `queue.md` out of step with the item files.
- The owner sees the queue in the Queue view of the dashboard page (Status).

## Item file

`queue/Q<n>-<slug>.md`, one per item, in the folder `queue/` of the release folder, template [../templates/queue-item.md](../templates/queue-item.md). A filled one, shown below: [../example/v1.0.x/owner/queue/Q49-a-select-menu-in-the-sidebar-turns-translucent-after-a.md](../example/v1.0.x/owner/queue/Q49-a-select-menu-in-the-sidebar-turns-translucent-after-a.md).

```md
---
status: done
decision: D62
option: 1
decider: you
---
# Q49. A sidebar menu keeps its blur while it scrolls, so that its text stays easy to read

## Notes

- `styles/menu.css:1447`: the blur is inside the scroll container.

## Details

- Open the layout menu in the sidebar and scroll down in it. After a short scroll, the menu loses its blur, and the page behind it shows through its text.
- The likely cause is in the app's own styles: the blur is set on the part of the menu that scrolls, not on the menu itself.

## Options:

1. Recommended: fix the blur in the app's own styles
   - A translucent menu opened from the sidebar keeps its blur while its content scrolls.
   - `components/ui/` stays unchanged.
2. Fix the blur in `components/ui/`
   - The change is in `components/ui/`, not in the app's own styles. Every menu built on `components/ui/` changes too, also the menus that have no fault.
```

| Part | Written by | Notes |
|---|---|---|
| front matter `status` | scripts only | `to-do`, `blocked`, `done`, `backlog` or `archived` |
| front matter `decision` | scripts only | `D<n>`; present on an item that a decision closed, absent on every other item |
| front matter `option` | scripts only | the number of the picked option; absent when none was given |
| front matter `decider` | scripts only | `you`, `lead` or `agent`: who closed the item; present on a `done` or `archived` item only |
| front matter `depends_on` | scripts only | the item ids this item waits for, `Q14, Q15`; absent when there are none |
| front matter `lookup` | scripts only | optional: `running` while the lead's lookup agent runs for the item (`queue/item.py <release> --lookup Q<n> on`, removed by `off` and by a call that closes the item); absent at all other times |
| `# Q<n>. <title>` | script at filing | one plain sentence naming the problem or idea; the number is never reused |
| `## Notes` | script (`--bullet`, `--fact`) | the owner's remark and the first findings, raw, one bullet each; nested bullets allowed; not shown in chat |
| `## Details` | the lead, with `lead/step.py <release> post` | the facts the decision needs; absent until the lead writes the item out |
| `## Options:` | the lead, with `lead/step.py <release> post` | numbered, `Recommended:` on the first; inside an option bullets by default, a table or a code block only where bullets do not work; absent until the lead writes the item out |

- Five of the six status words are the item's state; a queue item is never `in progress`:

  | `status` | Meaning | `decider` |
  |---|---|---|
  | `to-do` | Waiting to be discussed: the queue | none |
  | `blocked` | Waits for the items of its `depends_on` line that are not `done`; set by the scripts only | none |
  | `done` with a `decision` line | Decided; `decision` names the decision | `you`, or `lead` when the lead settled it alone |
  | `done` with no `decision` line | Fixed by the run without a decision | `agent` |
  | `backlog` | Parked; reopened by moving it back to `to-do` | none |
  | `archived` | Will not be done | `you`, or `lead` for a Lead-side close |

- The status changes only through the scripts, and a call that closes an item names its decider, or it is refused before anything is written:
  - `queue/item.py <release> D "<title>" --source Q<n> [--option <n>] --decider you|lead` sets `done`, `decision`, `option` and `decider` (it refuses an option number the item does not have).
  - `queue/item.py <release> --move Q<n> <word>` takes the lane words `Open`, `Later`, `Dropped`, `Autofix` or the status words `to-do`, `backlog`, `archived`, `done`, which mean the same in that order. `Dropped` needs `--decider you` or `--decider lead`; `Autofix` needs `--decider agent`; `Open` and `Later` take no decider. Every move first removes `decision`, `option` and `decider`.
  - `plan/milestone.py add --cites` sets `done` and `decider: agent` on each item it cites and removes its `decision` and `option` lines. The fix is traced through its module heading and its tracker's first line, for example `(Q9)`.
  - `queue/item.py <release> --depends Q<n> "Q14, Q15"` writes the `depends_on` line (`""` removes it). It refuses an id with no item file, the item itself and a ring of items that wait for each other. After every write of an item, of `queue.md` and of the page data the blocked check runs: a `to-do` or `blocked` item becomes `blocked` while a named item is not `done`, and `to-do` when every named item is `done`. After a hand edit of an item file, `sprints/refresh.py <release>` runs the check.
- A closed item always has a `decider`, with one case that has none: an item that was decided or dropped before its release was migrated to format 2.2. The migration writes `decider: agent` on an `autofix` item only, because the older files do not say whether the owner or the lead made the other calls. `status/report.py` does not flag that case.
- The decision file is the record. A `done` item holds its decision id only: the status and the epic of that decision are read from its decision file, and nothing is synced into the item file. `status/report.py` flags a `done` item whose decision has no decision file.
- `<slug>` is made from the title at filing, as a task file's slug is, and never changes after. A new file has the front matter, the title and `## Notes`.
- **Bar at filing.** An item's first `## Notes` bullet says what goes wrong for a user of the library or a reader of the docs if the item is ignored. A raiser (the lead, a lookup, the runner, a builder, a verifier) that cannot say it files no item: it writes the point in its tracker's `## Notes`, or leaves it out when it has no tracker. A raiser files an item only for what needs the owner's choice: a fault with one right answer gets no item and no decision, and goes to a milestone ([discuss.md](discuss.md), Screen). The owner's remarks are exempt: every one is filed.
- `## Notes` bullets are facts and remarks as found: path:line, measurement, lookup result, what the owner said. A lookup agent adds its facts to the item it was given with `queue/item.py <release> --fact Q<n> "<text>"`.
- `## Details` and `## Options:` are the item. Chat shows it whole on the first post and on `restate`, and as a diff of the lead's edit after a change. The lead writes the two sections on the first post and edits only the changed lines after that ([discuss.md](discuss.md), Item format, Storing).
- Citations elsewhere: `(Q3)` in specs and trackers; a decision file that came from an item has the line `source: Q3`; a fix's tracker cites `(Q3, Q4)` on its first line.
- The run reports; it does not solve. Do not research solutions for a run item.
- Not a queue item: a point that fails the bar at filing, spec text that lags shipped code, a tracker gap, a process lesson, a fault or a tooling fact with one right answer. Those go to the tracker Notes, a milestone, a decision (only when a rule of the skill or a behavior that a session or the owner depends on changes) or the spec file directly (`process.md` holds project facts only); the owner sees choices only.

## Settled list

What the lead settled or closed without the owner (SKILL.md, Weight test; discuss.md, Screen and Lead-side close): a bold head, then one bullet per item with its id first, what it is in words anyone gets, and what was done. A fix with no item and no decision (discuss.md, Screen) gets one bullet with the name of its milestone first and no D id. No paths or commit ids. The bullet of a decision the lead started ends with `started` ([discuss.md](discuss.md), Epics, Lead starts). It is a default shape, as the messages of [../templates/epic-messages.md](../templates/epic-messages.md) are.

```Markdown
**Settled without you**
- D133 Filter chips keep their order after a reset: kept as built.
- Q118 Select all with pinned rows drops virtualization: fix sent to the runner.
- D134 The column menu closes on Escape: decided, started.
- Q120 Same as Q84: dropped.
- Milestone Export label: the export button showed a typo, fix sent to the runner.

Name one to reopen it.
```

- Posted before the first real item of a round, and with every report of run items that settled something. Each item is listed once.
- One bullet per item, never a grouped sentence ("seven kept as built (D133 to D139)").
- The owner naming a line reopens it as a normal item: an `archived` item goes back with `queue/item.py <release> --move Q<n> Open`; a settled decision is discussed as a re-decided decision (discuss.md, Changing a decision).

## Progress reply and reports

- On `progress` (or "status") the session, lead or runner, runs `status/progress.py <release>`. No warning and nothing the session knows to be wrong: it replies with the output unchanged and nothing else. Otherwise it checks, corrects the source (`status/status.py` or `sprints/mark.py`), runs the script again and replies with that output. Only when no file field can hold the truth does it correct the block text itself, in the same format. The owner sees one block, no added line, apart from the Waits for you list under it (Waits for you list). When the block says a milestone waits on the lead, the lead does that work in the same turn, after the block. Example output:

  ```
  **E12** · Specs 6/12
  - **Running**
    - 44 Range filter editor
  - **Blocked**
    - 47 Comparison page: the table names a feature tablecn dropped; keep or remove the row.
  ```

  `Running` lists each spec with a milestone running, including a spec that is being retried or fixed. `Blocked` lists only work that has stopped, with the run's own reason and who it waits on (`waits on the owner: ...` or `waits on the lead: ...`).
- Reporting on epic work (after a regroup, an added fix, a note to the runner, a release check): the default report is that same progress block, followed by the settled list (Settled list, above) when run items were settled. Add a plain sentence only when the block cannot show what was done or what the owner has to do. No commit id, sprint number, file path or script leftover; a leftover is fixed, or filed as a queue item when it needs a decision. A reply to a skill-update prompt keeps the form that prompt asks for.

## Waits for you list

The last lines of every message of the lead to the owner: `status/waits.py <release>` prints the list from the rows of the dashboard data, built at each call, so it is never older than the files. The list of a message is the one the last plan command of the turn printed: each verb of `lead/step.py` ends its output with it. A turn that ran no plan command repeats the list of the turn before, unchanged, and makes no call. The first turn of a session gets the list and the held block in the call that reads the queue; a turn another session started makes its one call with `--new`, alone or through a verb. The lead copies every line of the list, unchanged. When the lead calls it and when it pushes: [discuss.md](discuss.md), Discussing items, Waits for you list, and Epics, Push.

```
Waits for you:
- [E3](file:///…/plan/epics/E3.md): delegate
- [D14](file:///…/decisions/D14-….md): compose
- [D15](file:///…/decisions/D15-….md): hold over, compose
- [05-04](file:///…/plan/specs/05-…/tasks/04-….md), your look: http://localhost:3000/settings, close the sidebar: the toast closes after five seconds.
- [05-toast-timer](file:///…/run/trackers/05-toast-timer-tracker.md): <the reason>
- [Q18](file:///…/queue/Q18-….md): 1, 2 or 3
- [Q19](file:///…/queue/Q19-….md): record it
- K3, your look: The export icon is too big (http://localhost:3000/reports)
- Held: [D9](file:///…/decisions/D9-….md), [D16](file:///…/decisions/D16-….md)
```

- The first line is `Waits for you:`, then one line per row that waits: epics, decisions, tasks, milestones, queue items, quick items, and inside a kind in the order of the numbers. The `Held:` line is the last.
- The id of each line is a link that opens its file: `<url>` is the absolute path of the file as a `file://` address, so a space in a path is `%20`. A row whose file is not found gets its id with no link. After the id comes only the answer that is expected; no title is in the list.

  | Row | Line | The link opens |
  |---|---|---|
  | epic, `blocked`, turn `you` (planned, waits for `delegate`) | `- [E3](<url>): delegate` | the epic file |
  | decision of the owner, ready, no hold | `- [D14](<url>): compose` | the decision file |
  | decision of the owner, ready, a hold that is over | `- [D15](<url>): hold over, compose` | the decision file |
  | task, turn `you` (waits for the owner's look) | `- [05-04](<url>), your look: <text>` | the task file |
  | milestone, turn `you`, and none of its tasks has a line | `- [<label>](<url>): <the reason>`, without a leading `owner: ` | the tracker of the milestone |
  | queue item, turn `you` (its options are written, it waits for the owner's word) | `- [Q18](<url>): <answer>` | the item file |
  | quick item the owner asked for, `ready` | `- K3, your look: <the change> (<where>)` | no link: it has no file |
  | quick item, stopped with `--bigger` | `- K3 is bigger than it looked, <why>: move it, or keep it quick` | no link |
  | held decisions | `- Held: [D9](<url>), [D16](<url>)`, the last line | each decision file |

- The answer of a queue item comes from the numbered options under `## Options:` of its item file: one option, or none, `record it`; two options `1 or 2`; three or more, the numbers joined by `, ` and the last one by ` or `, for example `1, 2 or 3`.
- The text of a look line is the text of each open `Owner:` box of the task file (`- [ ] Owner: <text>`), without the word `Owner:`, in the order of the file, joined by one space. A task with no such text gets `- [05-04](<url>): your look`. How to write that text: [plan.md](plan.md), Modules, tasks, milestones, the `Owner:` box.
- Each line also has a short form, with no link: `E3 planned: delegate`, `D14 ready: compose`, `D14: hold over, ready: compose`, `05-04: your look`, `<label>: <the reason>`, `Q18: record it`. The `new:` lines of `--new` and the push use it, and the keys are made from it.

- Ready: the decision is `to-do`, has no `epic` line and no row in the table of an epic file, and has no hold or a hold that is over ([../board/README.md](../board/README.md), the field `ready`).
- A ready decision has an entry only when the owner made it (`decider: you`, or a file with no `decider` line). A ready decision with `decider: lead` or `decider: agent` has none: the lead starts it ([discuss.md](discuss.md), Epics, Lead starts).
- The `Held:` line names each decision with a hold that is not over, in the order of the numbers. Absent when no decision is held. A held decision has no line of its own.
- No entry and nothing held: the command prints nothing, and the message has no list.
- `--skip Q19` leaves out the entries of that id: the item the same message posts.
- `--new` prints the list, then one line `new: <entry>`, in the short form, for each entry that was not in the list of the call before. A held decision is never a `new:` line. The keys of what each call printed are in `status/data/waits.json` (git-ignored); an entry that leaves the list loses its key, so a thing that waits a second time is new again.
- A hold is the entry of the decision in the status file (Status): `hold` is `yes`, or `until <id>` (a queue item, a decision or an epic), and `hold_reason` holds the owner's reason in words, with `hold: yes` only. A hold `until <id>` is over when `<id>` is `done` or `archived`; every other hold ends only on the owner's word. `decisions/hold.py` writes both keys; `epics/new.py` removes them from each decision it takes into an epic, and the refresh chain removes them from a decision that is no longer `to-do` or `blocked`.

The held block, `status/waits.py <release> --held`: one line per held decision, its id, its title, and after a colon `until <id>` or the reason in words when there is one. A hold that is over is not in it. Nothing held: nothing printed.

```
Held:
- D9 Decision: six status words and decider: first the trial of the page
- D14 The skill's own scripts build the dashboard data: until Q8
- D21 The report names the migration folder
```

## decisions.md

The list of the decisions of the release, template [../templates/decisions-list.md](../templates/decisions-list.md): the title `# Decisions, <release>`, then one line per decision file, in the order of the numbers, linked to the file. The scripts write it again after each change of a decision; nobody edits it by hand. It holds no status, decider or epic: those are in the decision files. A filled list: [../example/v1.0.x/owner/decisions.md](../example/v1.0.x/owner/decisions.md).

```md
# Decisions, v0.9.x

- [D9](decisions/D9-process-file-audited.md): Process file audited
- [D96](decisions/D96-a-click-in-a-date-filter-box-starts-typing-at-its-first-part.md): A click in a date filter box starts typing at its first part
```

## Decision file

`decisions/D<n>-<slug>.md`, one accepted decision, template [../templates/decision.md](../templates/decision.md). Read the approved example before the first decision file is written: [../example/v1.0.x/owner/decisions/D58-the-sidebar-has-a-collapse-shortcut.md](../example/v1.0.x/owner/decisions/D58-the-sidebar-has-a-collapse-shortcut.md). More examples: [../example/v1.0.x/owner/decisions.md](../example/v1.0.x/owner/decisions.md).

```md
---
status: to-do
decider: you
source: Q80
---
# D96. A click in a date filter box starts typing at its first part

- Native date inputs put the caret on the segment under the click, so typed digits fill only the year.
- The click puts the caret on the first part.
```

The front matter, in this order, each line only when it has a value:

| Line | Value | Written by |
|---|---|---|
| `status` | one of the six status words, below | the scripts only |
| `decider` | `you`, `lead` or `agent`: who made the call | `queue/item.py D --decider`; `decisions/decider.py` for a file that has none |
| `source` | `Q<n>`, the queue item it came from | `queue/item.py D --source` |
| `epic` | `E<n>`, the epic it runs in | `epics/tag.py`, through `run/go.py` on `delegate` |
| `replaced_by` | `D<n>`, the decision that replaces it; on an `archived` decision only | `decisions/supersede.py` |

Then the title line `# D<n>. <title>`, one plain sentence, written by `queue/item.py`. `<slug>` is made from the first title, as a queue item file's slug is, and the file is never renamed. A number is never reused; the next is one above the highest decision file.

The rules of the file:

- Fixed: the front matter and the title line. Only the scripts write the front matter.
- The body is free. Bullets are the default, one rule per bullet.
- No bullet is required: there is no fixed list of bullets and no fixed section.
- A table, a code block or other formatting where it reads better. All of that is optional.

How the scripts treat it:

- `queue/item.py <release> D "<title>" --decider you|lead|agent` writes the file with `status: to-do`, the front matter it has and the `--bullet` line as the first body line. `queue/item.py` reads no body and writes nothing into it after that line. The session that recorded the decision writes the body with `lead/step.py <release> record` (the bullets of the picked option, or the body on stdin), or by a targeted edit; the file stays modified until the go of its epic, whose commit takes it ([discuss.md](discuss.md), Item format, Recording). No `- Source:` line: `source` is in the front matter.
- The round of a decision is not in its file: it is `decisions.D<n>.round` in the status file. A new decision takes the highest round; `queue/item.py <release> D "<title>" --new-round` starts the next one.
- The six status words of a decision:

  | `status` | Meaning | Set by |
  |---|---|---|
  | `to-do` | Decided, in no epic | `queue/item.py D`, then the status rule |
  | `in progress` | In an epic, its work not all merged | the status rule, from the `epic` line |
  | `blocked` | In no epic, and it shares a file with a running epic | the status rule |
  | `done` | Its work merged, or closed with nothing to run | the status rule; `decisions/close.py <release> D<n>` |
  | `backlog` | Moved to another release | `decisions/close.py <release> D<n> --backlog` |
  | `archived` | Replaced by a later decision | `decisions/supersede.py <release> D<old> D<new>`, with `replaced_by` |

- Nobody sets a status by hand: `backlog` and `archived` come from a command, the others from the status rule (`lib/decisions.py`), which runs after every command that writes a decision and in every status chain (`sprints/refresh.py`, `sprints/mark.py`, `status/status.py`). A decision with rows in the Ownership table of an epic that has gone is `done` when every milestone that holds a task of a module citing it is `done` or `archived`, else `in progress`.
- `blocked`: the files of a decision are the files owned by the milestones of the specs that cite it; when no spec cites it, the files the lead gave with `epics/overlap.py <release> D<n> --files "<files>"`. A decision with no `epic` line and no row in the table of any epic file, one of whose files a running epic owns, is `blocked` with the reason `Waits for E11, same file`. It is `to-do` again by itself when that epic has merged. The owner may still put it into an epic (`compose delegate with D<n>`).
- One case of a file with no `decider` line: a decision recorded before its release moved to decision files. Every reader shows it with no decider, `status/report.py` counts such files in one line, and `decisions/decider.py <release> D<n> you|lead|agent` writes the line once.
- Built: a milestone citing the decision is `in progress`, `blocked` after its launch, or `done`. Before that, a change is an edit of its body, same id; from then on, a supersede ([discuss.md](discuss.md), Changing a decision). `decisions/supersede.py` writes nothing into the new decision: `replaced_by` of the old file holds the link.
- A decision that moves to another release is `backlog`; that release's specs cite it as `(v0.4.x D9)`.
- Specs cite a decision as `(D7)`.

## Epic file

`plan/epics/E<n>.md`, one per epic, started by `epics/new.py`, template [../templates/epic.md](../templates/epic.md); lifecycle in [discuss.md](discuss.md), Epics, reading and ack in [run.md](run.md), Epics. The front matter holds `starts`, and the optional line `go: given`; it has no status line: the status file holds the status of the epic (D82). The Ownership table is the one copy of the epic's decisions and specs.

```md
---
starts: S17
---
# E12

## Ownership

| Decision | Files | Spec | Milestone | Sprint |
|---|---|---|---|---|
| D88 One debounce hook | useDebouncedFilter.ts | 39 | Filter debounce hook | S17 |
| D90 Home hero wording | page.tsx | 49 | Home hero wording | S17 |
| D82 Multi-select opens on click | ST_FilterTextField.tsx | 41 | Filter editor fixes | S17 |
| D83 Escape closes the editor | ST_FilterTextField.tsx | 41 | Filter editor fixes | S17 |
| D81 Date filters compare dates | filterFns.ts | 40 | Date filter compare | S18 |
| D86 Range editors show both inputs | ST_FilterRangeFields.tsx | 42 | Range filter editor | S18 |

## Notes

- process.md P3, P4 changed since E11: re-read before the first launch. [ack 14:05]
- SKIP 41: D82 superseded by D95, rebuilt next epic.
```

- The Decision cells (`D<n> <decision title>`): `epics/new.py`, on `compose`. One row per decision until the specs exist; a rerun adds only the missing rows. The decisions of the epic are the D ids of the Decision column.
- Files: the spec writer, before it writes specs: the files the decision changes, paths as the project writes them, several separated by `, `.
- Spec, Milestone and Sprint: `epics/table.py <release> E<n>`, from the specs. One row per decision and spec of the epic citing it (`(D82)`); a spec of the epic citing none of its decisions gets a row with an empty Decision cell. Milestone is the spec's milestone name, several joined by `; `. Sprint is that milestone's sprint, a range `S17 to S19` when the spec's milestones span several. Before go the sprints are provisional (the current sprint as the epic's start); go writes the real ones, and every later `sprints/refresh.py` run keeps the Sprint column of an unfinished epic in step with the status file. Rows are ordered by sprint, then spec number, then decision number. The specs of the epic are the Spec column and the specs with its `- Epic: E<n>` line.
- `go: given`, optional: the go given in advance, on the owner's `compose delegate`. `epics/new.py <release> E<n> <D ids> --go` writes it after `starts`. The status rule (Status) reads it while the epic has no `starts` value: with it, the epic is never `blocked` with the reason `waits for delegate`. With a `starts` value nothing reads it; it stays in the file.
- `starts`: `run/go.py` (through `epics/tag.py`), on go. `starts: S<n>` is the epic's start sprint, written once and never changed: no milestone of the epic sits in an earlier sprint. An epic that has not gone has the line with no value.
- The table shows the plan; it does not pass or fail it. `epics/table.py` lists the Files paths that do not exist yet (a new file and a typo look the same); `status/report.py` does not. `status/report.py` flags a row file no milestone of its spec owns and a Sprint cell that disagrees with the status file. The go fails when a decision of the table is cited by no spec of the epic.
- `## Notes` exists only when something the specs cannot hold must be said: a rule changed since the last epic, owner context such as a tried-and-rejected option, a cross-epic order, the lead's moves during the run (SKIP, HOLD). Written with `epics/new.py <release> E<n> --note "<text>"`, which creates the section. Nothing restates a decision, a spec or a tracker.
- An urgent note starts with `Urgent:`; a RULES line is one.
- ` [ack HH:MM]` is appended by the runner when it has read the note; a note without it is unread.

## The grid

The grid is a view of the status file: `sprints/grid.py <release>` prints it on stdout and writes nothing. No file holds it. Columns are the sprints `S1`, `S2`, ... that `lib/ownership.py` computes and the status file stores. Rows are the milestones of specs that carry a `- Epic: E<n>` line (written under the title line by `epics/tag.py`); row text is the epic label, the spec number and the milestone name; rows sorted by epic, then spec number, then milestone order in the spec. Each milestone has one mark, in the column of its sprint:

```md
# v0.9.x sprints

Updated: 2026-11-28 12:10

| Milestone | S1 | S2 |
|---|---|---|
| E1 01 Row virtualizer | [x] |  |
| E1 02 Sticky footer | [ ] |  |
| E2 03 Resize handle |  | · |
| E2 04 Footer typo fix |  | [~] |

Marks: `·` to-do, `[ ]` in progress, `[~]` blocked, `[x]` done, `[!]` archived.
```

## Milestone status

A milestone has one of five statuses, stored in the status file (Status): `to-do`, `in progress`, `blocked`, `done`, `archived`. The grid mark, the page and the progress reply show the same status.

| Status | Grid mark | Meaning |
|---|---|---|
| `to-do` | `·` | nothing of it is in work |
| `in progress` | `[ ]` | work is happening |
| `blocked` | `[~]` | paused, with a reason: it resumes when the lead or the owner acts |
| `done` | `[x]` | merged |
| `archived` | `[!]` | ended without merge, stopped by a decision |

- `sprints/mark.py <release> <milestone> <verb>` sets it: `launch` `in progress`, `wait --reason` `blocked` (from `to-do` only for a lead hold), `merge --commit <sha>` `done`, `stop --reason` `blocked`, `stop --reason "D<n> ..."` `archived`. `launch` on a `blocked` milestone resumes it. The reason stays in the run file (in the status file for a milestone that is not launched) and in the tracker's `## Attention`.
- From the launch to the merge the status, the reason and the step of a milestone are in the run file, and the status file keeps the status it had before the launch (Run file). `launched` in the milestone's entry of the run file is `true` from its first `launch`, and stays `true`; a `done` milestone counts as launched also with no entry.
- `resume` ends a hold: on a `blocked` milestone it sets `in progress` when `launched` is `true` and `to-do` when it is not.
- A `blocked` milestone counts as started and unfinished, like `in progress`: it keeps its sprint and its epic is not finished. A `blocked` milestone never launched is placed again like a `to-do` one and does not make its spec built. Only `done` meets a dependency, so the dependents of a blocked milestone are not launched and not stopped.

## Tracker

One per milestone: `run/trackers/NN-<slug>-tracker.md` for a milestone of spec NN (the first milestone may use the spec's slug, a later one the slug of its name). A milestone added later (`plan/milestone.py add`) follows the spec it belongs to: `NN-<name slug>-tracker.md`. Template [../templates/tracker.md](../templates/tracker.md).

```md
# 01: examples per edition, tracker

Status: done (3361e3e8)
Branch `v0.6/examples-per-edition`, worktree 07
Checks:
- Check: lint, `pnpm lint`: pass
- Check: check:bases, `pnpm check:bases`: pass

- Task 1 layout: done (c3bcf345)
- Task 2 edition copies: done (8286e7a2, wf_abc123)

## Attention

- Staging for the queue, one bullet per item, self-explanatory first line.

## Notes

- Only what a later task, a resume or the owner would otherwise rediscover.
```

- Required: the header lines. The tracker holds no status and no task list (Status). While the milestone runs, its run id is in `status/data/runs.json`, written at launch by `run/runs.py` (git-ignored, in the main checkout, the newest id wins), not in the tracker.
- A fix's tracker cites its queue items on its first line, for example `# 41: Range field blur (Q3, Q4), tracker`.
- `Checks:` is followed by one bullet per check: `- Check: <name>, `<command>`: <pass | fail>`. The line names no commit id: the commit that holds the line is the commit the check ran on, because an agent puts its tracker lines into its code commit (D74). A line that is open in the worktree, in no commit yet, counts as run on the HEAD of the branch: an agent that changed no code leaves its lines open, and the merge commit takes them (D82). The integration milestone's suite run on the staging branch gets its own bullet.
- `## Attention` and `## Notes` are optional. Empty is the normal case. Do not spend tokens on notes.
- Never: review-round narration, check output, commit lists.
- Writers: `plan/milestone.py add` creates the milestone's tracker, `run/trackers/NN-<name slug>-tracker.md`, for every milestone, the first of a spec included; `plan/new_spec.py` creates no tracker. In the run, the builder fills it, the fixer and the verifier update it. One worktree per milestone, so no conflicts.
- The runner writes handoffs. Both sessions write the decisions and the queue (Shared files).

### Older trackers: a Check line with a commit id

- A Check line of an older tracker, `- Check: [name], `[command]` at [commit]: [pass | fail]`, stays valid: no script reads the commit id of a Check line (`status/report.py` and `lib/ownership.py` read the word `Checks:` only).

## Status

- Every epic, spec, milestone and task has one of five of the six status words: `to-do`, `in progress`, `blocked`, `done`, `archived`. `backlog` is for a queue item only. `blocked` and `archived` carry a short reason; its full text is in the milestone's tracker under `## Attention`.
- `status/data/status.json` is the store of the statuses that last, for every epic, spec, milestone and task, and git follows it. It is committed with the plan commits of [../SKILL.md](../SKILL.md), Scripts (D74, D71, D82): no plan script commits by itself (a status change too writes the files and makes no commit). The go commits the release folder; `sprints/mark.py ... launch` commits it only when the spec, a task file, the tracker or `process.md` changed after the go; `sprints/mark.py ... merge` puts the changes into the merge commit (one plan commit when it cannot amend); an epic that becomes `done` ends with a commit; a handoff, a roll over, a merge that git refused and the owner's word take `status/sync.py <release> --checkpoint handoff|roll-over|refused-merge|owner`. The release folder can have uncommitted changes between two plan commits.
- During a build the status file does not change (D82): from the launch of a milestone to its merge, its live state and that of its tasks are in the run file (Run file). The merge writes `done` and the statuses of the tasks to the status file, so the merge commit holds them, and nothing under the release folder is open after it. A `stop` with a decision (`archived`) writes them too; a plain `stop --reason "<text>"` leaves the milestone `blocked`, still in build, in the run file.

  | Value | Status file (in git) | Run file (git-ignored) |
  |---|---|---|
  | Milestone status `to-do`, `done`, `archived`, and `blocked` of a milestone that is not launched | yes | no |
  | Milestone status `in progress` and `blocked` from the launch to the merge, with its reason | no | yes |
  | `launched`, the `step` of a milestone, the id of the merge commit (`commit`) | no | yes |
  | `changed` of a milestone or a task | the time of the last stored change | the time of the last change in the build |
  | Status, reason and changed of a task of a milestone in build | no | yes |
  | Status of a task of a milestone that is not in build | yes | no |
  | The roll-ups of a spec, an epic and a sprint | worked out from the stored statuses | none: the live view works them out |
  | `run`, `session`, `at` | no | yes |

- Two views: the stored view is the status file as it is, read only by the code that writes it. The live view is the status file with the run file put over its milestones and tasks, and the roll-ups worked out again: every reader gets it (the page, `status/progress.py`, `status/report.py`, `status/waits.py`, `sprints/grid.py`, `run/check.py`, `status/status.py get` and `list`). With no run file, the live view is the stored view. Both files are written under the one lock `status/data/.ids.lock`.
- Writers: `status/status.py <release> set <id> "<status>" [--reason "<text>"]` for a task or a milestone, and `sprints/mark.py` for a milestone by the run's verbs (Milestone status). Nobody edits a status by hand.
- Stored: the status, reason, changed time and sprint of a milestone; the status, reason and changed time of a task; the changed time of an epic (kept while its status and its step stay; its status and its `step` are worked out on every build). Counted on every write: a sprint from its milestones, a spec from its milestones and its tasks together (a spec with no milestone is `to-do`), an epic from its specs. `done` when everything inside is done or archived (`archived` when all of it is archived), `in progress` when something inside is in work or part of it is done, `blocked` when nothing is in work and something is blocked, `to-do` otherwise. `archived` is closed, never started: archived and to-do items together are `to-do`.
- The status of an epic is worked out on every build and never set (`status/status.py` refuses it). An epic is `in progress` from `compose` (or from the lead's start, D47) until it is `done`, except while its specs are ready and it waits for the owner's `delegate`; it is never `to-do` again once its table has a row. Its step says where it is: `specs`, `run starts` or `build` (`""` in no step).

  | The epic file says | Counted from its specs | Status | Reason | Step |
  |---|---|---|---|---|
  | no row in the Ownership table (the stub of the next epic) | | `to-do` | | |
  | no `starts` value; a row has no Spec cell (the specs are being written) | | `in progress` | | `specs` |
  | no `starts` value; every row has a Spec cell; no `go` line | | `blocked` | `waits for delegate` | |
  | no `starts` value; every row has a Spec cell; `go: given` (Epic file) | | `in progress` | | `specs` |
  | a `starts` value (the go ran) | `to-do` | `in progress` | | `run starts` |
  | a `starts` value | `in progress` | `in progress` | | `build` |
  | a `starts` value | `blocked` | `blocked` | of its first blocked milestone, else task | |
  | a `starts` value | `done` or `archived` | as counted | | |

  `epics/table.py` and `epics/new.py` run the status chain after their write, so the epic shows `blocked` as soon as its table is complete, unless the go was given in advance.
- A task change rolls up into its milestone the same way, with one difference: a milestone becomes `done` only by its merge, `sprints/mark.py <release> <milestone> merge --commit <sha>` (a commit hash, 7 to 40 hex characters). The merge is refused while a task of the milestone is `to-do`, `in progress` or blocked for another reason than the owner's look; a milestone whose tasks are all done stays `in progress` until then.
- A task whose only open Verification boxes are `Owner:` lines is `blocked` with the reason "waits for the owner's look": `status/status.py <release> set <task> done` stores that by itself, and the page data marks the task `ownerCheck`. Its milestone may merge; its spec then stays `blocked`, not `done`, and still takes new work. The owner reports the look to the lead, who ticks the box and sets the task done. With any other open box, done is refused.
- `decider`, worked out on every build of the status file, never stored in a plan file: `you` for an epic; for a task, the decider of the decision its module cites; for a spec, the decider of the first decision a module of it cites; for a milestone, the decider of the decision of its first task that has one, `agent` when none has one. The decider of a decision is the `decider` line of its decision file; a file with no `decider` line gives `""`, and so does a task or a spec that cites no decision. A release with a decision board takes the `decider` line of the queue item whose `decision` line names the decision.
- Copies, written on every change and never read back as the truth: the page data, from the live view. No spec, task or epic file has a status line (D82); a file that still has one from an older release is read as before, and the scripts ignore the line. The grid is printed from the live view (The grid).
- Ids: a task is `<spec>-<number>` (`27-03`), a milestone its tracker file name without `-tracker.md` (`27-collapse-shortcut`), a spec its number, an epic `E11`. `status/status.py <release> list --status blocked` lists what waits. A stored status is never thrown away: when a milestone or task with a status is renamed or removed, or a spec loses its Deliverables link, every script stops and names the entries until the spec is restored or each entry is removed with `status/status.py <release> drop <id>`. A set that changes nothing writes nothing.
- The file is also the data of the dashboard page: `release`, `format` (the skill version whose form the release has, written by `plan/new_release.py` and by a migration), `updated`, `statuses` (the six words, in the order above), `sprints`, `epics`, `specs`, `milestones`, `tasks`. An epic entry holds `reason`, `step`, `changed` (the time its status or its step last changed; a build that changes neither keeps it) and `decider`; a milestone entry holds `number` (its position in its spec), `section` (`2.2.<number>`) and `ref` (`<spec>.<number>`, for example `27.1`) after its name, and `sprint` and `decider`; `launched`, `step` and `commit` are in the run file. A filled file: [../example/v1.0.x/owner/status/data/status.json](../example/v1.0.x/owner/status/data/status.json).
- `decisions`: one entry per decision, `D<n>`, with `round` (Decision file), `files` (the files the lead gave with `epics/overlap.py <release> D<n> --files`, kept while no spec cites the decision), and `hold` and `hold_reason` while the owner holds it (Waits for you list).
- The page is the dashboard page, `status/index.html`, a copy of `board/dashboard.html`, with its scripts in `status/src/` (copies of `board/src/`). It has six views: Dashboard, Queue, Epics, Milestones, Tasks and Sprints. Its data, all in `status/data/`, git-ignored and written by the scripts from the live view:
  - `status.data.js` (`window.STATUS_DATA`): the status file with the run file put over it (each milestone with its `launched`, `step` and `commit`), plus `shortName` after `release`, and `root`, the release folder on this machine, after `updated`; read by Epics, Milestones, Tasks and Sprints, and reloaded every 2 seconds while the tab is visible. A machine path is never committed.
  - `dashboard.data.js` (`window.DASHBOARD_DATA`): one row for every queue item, decision, epic, milestone and task, with `release`, `shortName`, `updated`, `roots`, `sources` and `rows`; read by Dashboard and Queue. A decision row takes its status and its decider from its decision file; a `blocked` decision has the reason `Waits for E11, same file`.
  - `dashboard.json`: the same rows, indented, without `roots`: the file an agent reads.
  - `shortName` (D81): the short name of the release, the start of its session names (`Exp-2.1` for the release `v2.1.x` of the project folder `Expedition`), from `short_name` of `scripts/run/name.py`. The page shows it in its tab and at its top left, and shows `release` when the data has no `shortName`. It is not stored in `status.json`.
  - `live.data.js` (`window.LIVE_DATA`): the live sessions of the release, written by the note watcher (`run/nudge-watch.sh`) every `NUDGE_LIVE_EVERY` seconds while a window of the release is live, not by the commands below; the page reads it for "who works on it" ([../board/README.md](../board/README.md), Live work).

  The three files are written together, by every command that changes a status or an item (`status/status.py`, `sprints/mark.py`, `queue/item.py`, `sprints/refresh.py` and the other commands of the status chain).
- `status/data/news.json` (D51): the reports of done epics that wait for the lead, `{"entries": [{"time", "epic", "lines"}]}`. `lead/step.py <release> done E<n> --news` (the runner) adds one entry; the next verb of the lead prints it as a `News:` block and removes it ([scripts.md](scripts.md), lead/step.py). A local file like `waits.json`: the line `status/data/*` of `.gitignore` covers it, so no checkpoint commits it, and the page does not read it.
- The tracker of a milestone has no `Status:` line and no task list: branch and Checks ([../templates/tracker.md](../templates/tracker.md)), then `## Attention` and `## Notes` when there is something to write ([../example/README.md](../example/README.md), Optional parts).
- The process file has `updated:` in its front matter, the time its facts were last checked or changed. No other file has a timestamp.

## Run file

`status/data/runs.json`, in the release folder of the status file (the main checkout's copy), git-ignored by the line `status/data/*` of `.gitignore`. It holds what a build writes (D82): the run id of each milestone and its live state from its launch to its merge. One entry per milestone, with the milestone id as its key:

```json
{
  "27-collapse-shortcut": {
    "run": "wf_5e2b91c4-7a1",
    "session": "<session id>",
    "at": "2026-11-27T08:50:12",
    "launched": true,
    "status": "in progress",
    "reason": "",
    "step": "checks",
    "changed": "2026-11-27 08:55",
    "commit": "",
    "tasks": {"27-03": {"status": "in progress", "reason": "", "changed": "2026-11-27 08:55"}}
  }
}
```

- `run`, `session`, `at`: the Workflow run id, the session that launched it and the time, written by `run/runs.py <release> set`, which keeps every other value of the entry; the newest id wins.
- `launched`: `true` from the first `launch`. `status` and `reason`: the status of the milestone from the launch to the merge (`in progress` or `blocked`). `step`: `build`, `checks`, `review` or `merge` while it is `in progress`, `""` otherwise (`sprints/mark.py ... step`, D44). `changed`: the time of the last change in the build, in the form of `changed` of the status file. `tasks`: the status, reason and changed time of each task of the milestone that changed in the build (`status/status.py <release> set <task>`).
- `commit`: the id of the merge commit, written by `sprints/mark.py ... merge` after the amend.
- After the merge the entry keeps `run`, `session`, `at`, `launched`, `changed` and `commit`, and has no `status`, no `step` and no `tasks`: the status file holds them now. A `stop` with a decision (`archived`) ends the entry the same way, with no `commit`.
- The run file is on the machine of the run only: a clone of the repository has none, and its page shows a done milestone with no commit id and no step.
- Writers: `sprints/mark.py`, `status/status.py set` and `run/runs.py set`, under the lock `status/data/.ids.lock`. Nobody edits it by hand. A missing or unreadable file reads as empty. A filled file: [../example/v1.0.x/owner/status/data/runs.json](../example/v1.0.x/owner/status/data/runs.json).

## process.md

One rule per topic, two to five bullets, each a full sentence with the explicit fact; a code block only when the exact command matters; a header line that maps renumbered rules. Example (v0.8.x after D88):

```markdown
# Process, v0.8.x

Project facts only. The process itself is the expedition skill; commands are in `package.json`; code rules in `docs/code-of-conduct/`; what a milestone must run is in its spec.

## P1 Branches

- `claude/review`: the integration branch. Every worktree starts from it (branch `v<major>.<minor>/<slug>` created from `origin/claude/review`), and every finished milestone merges back into it.
- `dev`: the staging branch. Fast-forwarded from `claude/review` once, after the last feature sprint has merged; never pushed to otherwise.
- `master`: the release branch. Changes only by merging the release PR from `dev`; no other source branch, no direct push.

## P3 Merge

- A milestone merges into `claude/review` the moment its recorded checks pass: `merge: <milestone> (<spec>)`, then the branch is deleted local and remote. No PR, no CI wait; the next milestone starts at once.
- A small fix (a constant, a copy change, a one-file docs fix) skips the verifier and is merged from the main session.
- `act pull_request` runs `pr.yml` locally on Linux: any agent may use it when it helps; never required, never forbidden.
```

Not in this file: commands (`package.json`), code rules (coding standards), orchestration, models, attention and triage rules (this skill), anything one decision already says (cite it).

## Handoff

A runner writes its handoff with the `write-handoff` skill. The lead's handoff is written by `lead/step.py <release> handoff` (The handoff of the lead, below).

- Attended stages (discuss, plan, triage): never written on your own. Only when the owner asks.
- Unattended run: one file per run, `run/handoffs/handoff-<run start YYYY-MM-DD-HHMM>.md`. The runner writes it before each merge commit, so that this commit takes it (D82): right before `sprints/mark.py <release> <milestone> merge`, or right before it starts a Workflow that merges a milestone; the first time with `write-handoff`, after that in place. It writes none after a merge. The rewrite at the end of a run stays open until the next go or merge.
- Every expedition handoff starts its State section with these four bullets:

  ```
  - Stage: <the Stage line of status/report.py, e.g. discuss, run (S2)>
  - Next: `/expedition <stage> <release>`, <where to start, e.g. Q1 or spec 04.1>
  - Runner: window `<runner name>` (`<window>`), uuid `<uuid>`; registry `~/.claude/expedition-runners.json`; with no runner: `- Runner: none; registry ~/.claude/expedition-runners.json`
  - Writer: session `<name>` `<uuid from $CLAUDE_CODE_SESSION_ID>`, so the next session can ask it or grep its transcript (`/recall`).
  ```

- No release line: the folder gives the release.
- A handoff that a new lead session starts from ends with `## Starter prompt`: two lines, each typed as its own prompt, the voice line and then the stage command with one sentence that says to read the stage file and to run the start command in the same turn. `lead/step.py handoff` writes them:

  ```
  /caveman:ultracave
  /expedition discuss <release> Read reference/discuss.md, then run lead/step.py <release> start --handoff <handoff path> in the same turn.
  ```

  The `roll-over` skill types each line as its own message; a person pastes them one at a time.
- The handoff of the lead (D51): `lead/step.py <release> handoff [--roll] [--fact "Q<n>: <text>"]...` writes it from the files, with the lead's block on stdin ([scripts.md](scripts.md), lead/step.py). The sections, in this order:
  - `## State`: the four bullets above, then the epics that are `in progress` or `blocked`, the items in talk (posted and `to-do`), the held block and the Waits for you list.
  - `## From the lead`: the block on stdin, unchanged: what only the lead knows, such as a talk that is in no item file, a lean of the owner, a gotcha, an idle agent. With nothing on stdin the section is left out.
  - `## Next steps`: the start command, then the item in talk or the next item.
  - `## References`: the release folder and the item files in talk.
  - `## Starter prompt`: the two lines above.

  The points of each item in talk go into its `## Notes` first, with one `--fact "Q<n>: <text>"` each, so they are in the item file before the conversation is cleared. The handoff of a roll over: [run.md](run.md), Roll over.
