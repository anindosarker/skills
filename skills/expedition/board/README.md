# Dashboard page

The dashboard page of a release: one page that opens from disk (`file://`), no framework, no build step. The expedition skill keeps this README; it is not copied into releases.

A release gets the page as `status/index.html` and the files of `src/` as `status/src/` (`scripts/sprints/swimlanes.py`, `scripts/plan/new_release.py`). Its data is in `status/data/`. Script paths in this README are relative to the skill folder; the paths of release files are relative to the release folder.

## Files

```
board/
  dashboard.html   top bar, board and panel mount points, the <link> and <script> tags
  README.md        this page reference
  src/style.css    all styles
  src/core.js      data loading and the 2 s reload, state and saved settings, filters, search, sort, keys, side panel, render
  src/parts.js     shared parts: icon sprite, id chips and pills, shared board (move, resize, hide columns, View menu, keys),
                   shared foldable list sections, swimlanes (Epics and Milestones), sprint folding
  src/views.js     the six views built from the parts: Dashboard, Epics and Milestones (swimlanes), Tasks, Sprints, Queue,
                   with the Queue and Dashboard side panels
```

## Id chips

`kc` of `src/parts.js` draws every id chip, and the Dashboard view's chip (`dKind`, `src/views.js`) uses the same text function, `chipText`. A milestone chip starts with `M` (`M13.1`) and a task chip with `T` (`T13-01`), in all six views and in the side panel (D27). Queue, decision and epic chips carry their letter in the id (`Q8`, `D4`, `E5`); sprint and spec chips get no letter. Only the chip text changes: ids, data, file names, commands and the sort keys stay without the letter. The search finds a milestone or a task with and without its letter: `13-01` and `T13-01`, `13.1` and `M13.1`.

A release that already has the page gets the new `status/src/` files from `python3 -I scripts/sprints/refresh.py <release>` (or `scripts/sprints/swimlanes.py <release>`): both call `install_dashboard` of `scripts/sprints/swimlanes.py`, which copies each file of `src/` that differs.

## Keys

One handler (`core.js`) and one cursor per view (`parts.js`, `navStep`). The cursor is kept when the view changes.

- An open menu owns the keys: arrows, Enter and Esc act in the menu only. The cursor behind it does not move.
- Lists (Dashboard, Sprints, Queue): `j` / `k` or the down / up arrows move row by row and skip folded sections. With no cursor, `j` goes to the first row and `k` to the last. `h` / `l` do nothing.
- Boards (Dashboard, Tasks, Sprints, Queue): `j` / `k` move in a column, `h` / `l` move between columns in the shown order. With no cursor, the first key goes to the first card of the first column.
- `Enter` opens the side panel on the cursor item; with no cursor it does nothing. `Esc` closes the panel, the next `Esc` clears the cursor. `/` focuses the search box. `1` to `6` change the view.
- A clicked card or row becomes the cursor. The mark shows from the next redraw.
- The swimlanes (Epics, Milestones) have no cursor.

Scripts are classic `<script src>` files that share one global scope, loaded in the order core, parts, views; `core.js` starts the page on `DOMContentLoaded`, after all three ran.

## Data

`dashboard.html` has six views, picked from the view menu (keys 1 to 6); the first is Dashboard. Dashboard shows one card per item of every kind, in every status, in six columns: a board, or a list grouped the same way (list / board toggle). Nothing is left out by a rule: the filter menu (Status, Kind, Turn, each multi-select) is the only way to hide cards, and by default every card shows. The title shows "N need you" (items with `turn: you`).

`data/dashboard.json` and `data/dashboard.data.js` are generated output of `scripts/lib/dashboard.py`: never edit them by hand. `turn` and `ready` are computed at build time from the sources (rules below), never set by hand. An agent can read `dashboard.json` to find the items with `turn: "you"`. All data files are in `data/` (`DATA_DIR = "data/"` in `src/core.js`): Dashboard and Queue read `dashboard.data.js` (sets `window.DASHBOARD_DATA`), the other views read `status.data.js`; without `dashboard.data.js` the two views show an empty state. Every view reads `live.data.js` (sets `window.LIVE_DATA`) for who works on an epic (Live work, below); without it no session counts as live and the page shows no error. `dashboard.json` is the same data, indented, without `roots`. The release badge at the top left and the tab show the short name of the release, `shortName` (`Exp-2.1`, D81): the start of its session names, from `short_name` of `scripts/run/name.py`. The tab says `<shortName> Dashboard` in the Dashboard view and `<shortName> Task Board` in the other views. The Dashboard view takes `shortName` of the dashboard data, the other views that of `status.data.js`, which has the same value. Data without `shortName` (written before it existed) shows `release` in its place.

```
{
  release: "v2.1.x",
  shortName: "Exp-2.1",                                                 the short name of the release (D81), the start of its session names
  updated: "2026-11-28 07:00",                                          local time, YYYY-MM-DD HH:MM: the time of this write
  roots:   { plan: "/abs/plan/folder", status: "/abs/status/root" },   only in dashboard.data.js
  sources: { ... },                                                     for people, not shown
  rows: [{ kind, id, label, title, status, turn, ready, command, hold, depends_on, decider, decision, lookup, reason, progress, milestones, step, root, file, notes, details, options, option_list }]
}
```

The skill's Python scripts write both files from this section, in the step that writes `status.data.js`. The Queue view reads its rows (`kind: queue`) from the same file. Every item of every kind is one row. The one exception: an epic with no spec and no row in the Ownership table of its file gives no row, because the go writes such a file for the next epic and it is not work yet. The builder maps no status word: it copies the stored one. The writer is `scripts/lib/dashboard.py`; `scripts/lib/status.py` writes `status.data.js`. `scripts/sprints/refresh.py` writes both again after a hand edit.

A decision row copies the `status` line and the `decider` line of its decision file `decisions/D<n>-<slug>.md`; a file with no `decider` line gives `decider: ""` (a decision file written by a migration has none until `scripts/decisions/decider.py` sets it). The rows are in the order of the numbers, and `sources` names the folder `decisions/`.

Fields of every row. A text field with no value is `""`; `ready` is always `true` or `false`; `progress` and `milestones` are present on epics only, `step` on epics and milestones only, `decision`, `lookup`, `notes`, `options` and `option_list` on queue rows only, `hold` on decision rows only.

| Field | Stored or worked out | Meaning |
|---|---|---|
| `kind` | | `queue`, `decision`, `epic`, `milestone` or `task`; the id chip has the kind's color |
| `id` | stored | unique key: `Q8`, `D4`, `E32`, the milestone id, the task id |
| `label` | worked out | the text of the id chip without a letter: the id; a milestone's ref (`93.3`); a task's `<spec>-<number>`. The page puts the letter of the kind on a milestone chip and a task chip (`M93.3`, `T93-01`, D27); the data keeps `label` without it |
| `title` | stored | the item's title |
| `status` | stored | the column: `to-do`, `in progress`, `blocked`, `done`, `backlog`, `archived` (Status, below); cards have no status pill |
| `turn` | worked out | whose move: `you` (person icon, marker color), `lead` (compass, muted), `agent` (bot, muted); `""` on an item that is `done`, `archived` or `backlog`, and on a held decision; the rules: Turn, below |
| `ready` | worked out | `true` only for a decision that is `to-do`, has no `epic` line, has no row in the Ownership table of an epic file, and has no hold or a hold that is over. The rule is `is_ready` of `scripts/lib/decisions.py`, the same rule as the `Ready:` and `Lead starts:` lists of `scripts/epics/overlap.py`. A ready decision of the owner (`decider: you`, or no `decider` line) waits for the owner's go, and the side panel shows "Ready: waits for your go (compose D<n>)"; a ready decision with `decider: lead` or `decider: agent` is started by the lead (D47), and the side panel shows "Ready: the lead starts it" |
| `command` | worked out | `compose` when `ready` and the owner made the decision, else `""` |
| `hold` | stored | decisions only: the owner's hold, `yes` or `until <id>` (a queue item, a decision or an epic), from `decisions.D<n>.hold` of `data/status.json` (`scripts/decisions/hold.py`); `""` when there is none. A hold `until <id>` is over when `<id>` is `done` or `archived`. The page does not show it |
| `depends_on` | stored | queue items: the ids the item waits for, as written (`Q14, Q15`); shown in the side panel |
| `decider` | stored or worked out | `you`, `lead` or `agent`: who made the call (Decider, below). Shown as "decided by ..." on a closed queue card and on a decision card, and in the side panel of every kind |
| `decision` | stored | queue rows only: the id of the decision made from the item (`D8`), else `""`; a chip in the Queue view |
| `lookup` | stored | queue rows only: `running` while the item file has the line `lookup: running` (`scripts/queue/item.py <release> --lookup Q<n> on`), else `""`. The page shows "lookup runs" on the row, the card and the side panel |
| `reason` | stored or worked out | a `blocked` item's reason, the muted line on the card (Reason, below); on a decision that is not `blocked`, the id of its epic (`E<n>`) |
| `progress` | worked out | epics only: `{ done, total }`, the epic's tasks; `done` counts `done` and `archived`. Shown as "8/16 done" |
| `milestones` | worked out | epics only: `{ total, started, done }`, the epic's milestones, those launched (`launched` of the run file `data/runs.json`; a `done` milestone counts as launched) and those `done`. Shown as "1 of 2 started, 0 done" on an epic in progress (Live work, below) |
| `step` | stored | epics and milestones: an epic's `step` is worked out from its specs; a milestone's comes from its entry in the run file `data/runs.json` ([../reference/formats.md](../reference/formats.md), Status and Run file). An epic: `specs`, `run starts` or `build`; a milestone: `build`, `checks`, `review` or `merge` while it is `in progress` (`scripts/sprints/mark.py <release> <milestone> step <word>`); `""` in no step. Shown as "step: build" (Live work, below) |
| `root`, `file` | worked out | key into `roots` (`plan` or `status`) and the path relative to it, for the VS Code / Browser buttons; `file: ""` for no file |
| `notes` | stored | queue rows only: the text under `## Notes` of the item file, as it is |
| `details` | stored | optional Markdown for the side panel; on a queue row the text under `## Details` of the item file |
| `options` | stored | queue rows only: the text under `## Options:` of the item file, as it is, numbers and nested bullets kept |
| `option_list` | stored | queue rows only: the same options as option cards, `[{ number, title, recommended, picked, body }]`, one per top-level `<n>.` line of `## Options:`. `title` without the `Recommended:` prefix; `recommended` is `true` when the line had it; `picked` is `true` on the option whose number is the `option` line of the item file; `body` the indented lines below, as Markdown. `[]` when the section has no option |

The side panel of a queue card, in the Queue view and in the Dashboard view, shows `notes`, `details` and the options in that order. Notes and Details are Markdown under their own heading. The options are the option cards of `option_list` under the heading Options (n): each card shows its number, its title, the tag recommended and, on the picked option, the mark picked; the other cards are faded when one is picked. When `option_list` is `[]` and `options` is not `""`, the panel shows `options` as Markdown under the heading Options. A part with no text gets no heading. The panel of every other kind shows `details` only.

Status: one list for every kind. The stored word is copied.

| Kind | `to-do` | `in progress` | `blocked` | `done` | `backlog` | `archived` |
|---|---|---|---|---|---|---|
| queue | waits to be discussed; also during the discussion and a lookup | not used | a `depends_on` id is not `done` | a decision was made from it, or it was fixed without one | parked | will not be done |
| decision | decided, in no epic | in an epic, its work not all merged | shares a file with a running epic | its work merged, or closed with nothing to run | moved to another release | replaced by a later decision |
| epic | its file has no row in the Ownership table (the stub of the next epic) | from `compose` (or from the lead's start, D47): specs are being written, delegated and no builder has started, a builder works | specs are ready, it waits for the owner's `delegate` | everything inside is done | not used | stopped by a decision |
| milestone, task | nothing inside is in work | something inside is in work, or part is done | nothing is in work and something is blocked; also a task that waits for the owner's look | merged, or everything inside is done | not used | stopped by a decision |

Rules that are worked out, in this order:

1. Queue item, `blocked`: an item that is `to-do` and has a `depends_on` id that is not `done` is `blocked`, with `reason: "Waits for <the ids that are not done>"`. An id that is not in the queue counts as not done. When every id is `done` the item is `to-do` again. The script `scripts/queue/item.py --depends` stores this status; the builder only copies it and writes the reason.
2. Epic, `blocked` (a planned epic): its file `plan/epics/E<n>.md` has an Ownership table with at least one row, every row has a value in the Spec column ("the specs are ready"), the front matter has no `starts:` value (the owner has not said `delegate`) and no line `go: given` (the go given in advance, on `compose delegate`). Then `status: blocked`. The status file stores this status with the reason `waits for delegate`, and the row copies that reason. Before that, while a row has no Spec cell, and with `go: given`, the epic is `in progress` with the step `specs`; the whole rule is in [../reference/formats.md](../reference/formats.md), Status.
3. Decision, `blocked`: stored in the `status` line of the decision file by the status rule of `scripts/lib/decisions.py`, which every refresh runs. `reason` is "Waits for E<n>, same file" (`blocked_reason` of `scripts/lib/decisions.py`), the words `scripts/epics/overlap.py` prints for it and the `Blocked:` block of the `Epic ready` message.

Turn. An item that is `done`, `archived` or `backlog` has `turn: ""`. For every other item, the first rule that fits:

| Kind | Condition | `turn` |
|---|---|---|
| queue | `to-do`, its item file has the line `lookup: running` | `agent` |
| queue | `to-do`, its item file has an `## Options:` section | `you` |
| queue | `to-do`, no `## Options:` section, or no item file | `lead` |
| queue | `blocked` | `lead` |
| decision | `ready: true`, decider `you` or no `decider` line (`command: compose`) | `you` |
| decision | `ready: true`, decider `lead` or `agent` (`command: ""`) | `lead` |
| decision | `to-do` or `blocked`, with a hold that is not over | `""`: the owner chose to wait, so it is not in "N need you" |
| decision | `to-do`, not ready and not held (an epic file names it and the owner has not said `delegate`) | `lead` |
| decision | `in progress`, or `blocked` and not held | `agent` |
| epic | `blocked` (planned, rule 2) | `you` |
| epic | `to-do` or `in progress` | `agent` |
| milestone | `blocked`, the reason is "waits for the owner's look" or starts with `owner:` | `you` |
| milestone | `blocked`, the reason starts with `lead:` | `lead` |
| milestone | every other case | `agent` |
| task | `blocked`, and `ownerCheck` is set or the reason is "waits for the owner's look" | `you` |
| task | every other case | `agent` |

The title's "N need you" counts the rows with `turn: you`.

In discussion. A queue row that is `to-do` with `turn: you` (its item file has `## Options:`) is the item open in chat: the lead stores each post of it in the item file ([../reference/discuss.md](../reference/discuss.md), Item format, Storing). The page shows the tag "in discussion" on its row and its card in the Queue view and in the Dashboard view, and in its side panel. The tag is a sign, not a status word: no filter and no sort reads it, and the row counts in "N need you" as before.

Live work (D44). The page shows what runs now:

- An epic that is `in progress` has a second line on its card and its row in the Dashboard view, on its lane label in the Epics and Milestones views, and in its side panel: `step: <step>`, then `<started> of <total> started, <done> done`, then who works on it. On the card it replaces "<done>/<total> done"; the side panel keeps the task count. An epic in any other status shows no such line.
- Who works on it, from `live.data.js`:

  | Step of the epic | The line | "no one works on it" when |
  |---|---|---|
  | `specs` | `spec writer works`, when a fork session with this epic is live | no such session is live |
  | `run starts` | `runner works`, when a runner of the release is live | no runner is live |
  | `build` | `<n> builders work` (`1 builder works`), n the milestones of the epic that are `in progress`, when a runner of the release is live | no runner is live |
  | `build`, no milestone of the epic `in progress` | `runner works`, when a runner of the release is live (it is between two milestones) | no runner is live |

- A `live.data.js` that is missing, or whose `written` time is older than three of its periods, counts as no live session: the watcher runs while a window is live, so an old file means that none is.
- "no one works on it" is shown in the color of `blocked`. It is a sign on an epic that is `in progress`, not a status word: no filter, no sort and no count reads it.
- A milestone that is `in progress` shows `step: <step>` on its card or row in the Dashboard, Sprints, Milestones and Epics views, and in its side panel; any other milestone shows no step.
- The side panel of an epic and of a milestone shows "Last change", the `changed` time of the live view: of the run file `data/runs.json` while the milestone builds, else of `data/status.json`. No card and no row shows a time.

`live.data.js` is one line, written by the note watcher (`scripts/run/nudge-watch.sh`) every `NUDGE_LIVE_EVERY` seconds (default 10) through a temporary file and a rename, and once more with every session not live when the watcher ends:

```
window.LIVE_DATA = {"written": "2026-11-30 20:11:39", "period": 10, "sessions": [
  {"name": "Exp-2.1-R", "kind": "runner", "epic": "", "live": true},
  {"name": "Exp-2.1-E11", "kind": "fork", "epic": "E11", "live": false}]};
```

One session per registry entry of the release that is not stopped. `live` is true when its window exists and its pane runs a program that is not a shell; `epic` is the `E<n>` at the end of a fork's name, or before its `-<k>`: the names `<release> specs E<n>`, `<code>-<release>-E<n>` and `<code>-<release>-E<n>-<k>` all count; `""` for a runner. The page loads the file with the other data files every 2 seconds and draws again only when what it shows changes (the `kind`, `epic` and `live` of a session) or when the file turns old; a new `written` time alone draws nothing.

The label. The label "updated ..." in the header shows when the page data was last written: the newer of `updated` of `status.data.js` (the last write of `data/status.json`; a change of the run file alone does not move it) and `updated` of `dashboard.data.js` (the time of each write of the page data). Its tooltip shows the same time. Without `dashboard.data.js` the label shows `updated` of `status.data.js`.

Decider:

| Kind | `decider` |
|---|---|
| queue | stored; written when the item is closed (`done` or `archived`); `""` on every other item. `agent` means it was fixed without a decision |
| decision | stored: the `decider` line of its decision file, `you` (the owner said "record it"), `lead` (the lead settled it alone), `agent` (a run agent recorded a deviation); `""` when the file has no such line. A queue item that names the decision is not read for it |
| epic | `you` |
| milestone | stored in the status file by `scripts/lib/status.py`: the decider of the decision of its tasks, the first task that has one; `agent` when none has one |
| task | stored in the status file by `scripts/lib/status.py`: the decider of the decision its module cites; `""` when the module cites none or the decision has no decider |

Reason: a queue item's comes from rule 1, an epic's from rule 2, a decision's from rule 3; a milestone's and a task's blocked reason is stored. No other item has a reason, except the epic id on a decision that is not `blocked`.

Item files: a queue item's file is `<plan>/queue/Q<n>-*.md` (`root: plan`); a decision's is its decision file `decisions/D<n>-<slug>.md` (`root: plan`); an epic's is `plan/epics/E<n>.md` and a task's is its task file (`root: status`); a milestone has none.
