# Example release

`v1.0.x/owner/` is one small release as it sits under `.ai/plans/`: every kind of file a release has, with content that agrees from file to file. Read it before writing a file of that kind. The shape of each file alone is in [../templates/](../templates/); the parts a file may add are under Optional parts, below.

- `process.md`: the project facts of this release, with its `updated` time.
- `v1.0.x-plan.md`: the release plan.
- `decisions.md` and `decisions/`: the five decisions of the release, `D57`, `D58`, `D60`, `D61` and `D62`, one file each in `decisions/`, and `decisions.md` as their list that the scripts write. Four (`D57`, `D58`, `D61` and `D62`) have `epic: E11`, and the round of each is in `status/data/status.json`. `D60` is `archived`, with `replaced_by: D61` (`decisions/supersede.py`), and is in no epic. Each file has its `decider` line.
- `queue.md` and `queue/`: the queue items. `queue.md` is the list that the scripts write, one line per item file. Each item file `queue/Q<n>-<slug>.md` holds its status, its `## Notes` and, when it is closed, its `decider`. `Q41`, `Q42`, `Q48` and `Q49` are `done`, each with the decision it gave and the one who made the call (`you` or `lead`); `Q42` and `Q49` also have `## Details` and `## Options:` and the picked `option`; `Q41` and `Q48` show an item without them. `Q50` is `to-do`, with `lookup: running` while a lookup runs for it, and `Q51` is `blocked` with `depends_on: Q50`, which `queue/item.py --depends` set.
- `plan/epics/E11.md`: the epic that holds the four decisions and spec 27. Its front matter has `starts` and `go: given`, and no `status` line: the status file holds the status of an epic, a spec and a task; the `## Ownership` table is the one list of its decisions and specs.
- `plan/specs/27-sidebar/`: the spec (four modules, six task pointers, four milestones) and its six task files in `tasks/`. The spec has no front matter; a task file has `type` only.
- `run/trackers/`: one tracker per milestone; the blocked one has its reason under `## Attention`.
- `status/data/status.json`: the store of every status, with the sprint of each milestone and its `launched` value. The grid is no file: `scripts/sprints/grid.py v1.0.x` prints it from the status file and writes nothing.
- A milestone is `done` only by its merge, which stores the merge commit. With every task done and no merge yet it stays `in progress`; it is `blocked` when no task is in work and one is blocked. A spec is counted from its milestones and its tasks together, an epic from its specs. `status.json` holds no machine path: `root` is only in the git-ignored `status.data.js`.

The model of a free body of a decision file is [v1.0.x/owner/decisions/D58-the-sidebar-has-a-collapse-shortcut.md](v1.0.x/owner/decisions/D58-the-sidebar-has-a-collapse-shortcut.md): a small table, then bullets, and a key as a nested bullet. Read it before the first decision file is written, then the list [v1.0.x/owner/decisions.md](v1.0.x/owner/decisions.md). The empty shapes are `templates/decision.md` and `templates/decisions-list.md`.

The scripts read this folder as a valid release: copy `v1.0.x/` under `.ai/plans/` of a scratch git repository to try a command on it.

## Optional parts

A template shows only the parts that every file of its kind has. A part that many files do not have is optional: it is not in the template, and is added by hand when it is used. Each optional part, when it is used, and the example file that shows it:

- Task file, the quote `> ...`: the owner's own words, copied when the task comes from an owner remark; an agent never writes it. [v1.0.x/owner/plan/specs/27-sidebar/tasks/03-shortcut.md](v1.0.x/owner/plan/specs/27-sidebar/tasks/03-shortcut.md).
- Task file, `## Instructions`: when the order matters, a guess must be checked first, or a bug must be reproduced. [v1.0.x/owner/plan/specs/27-sidebar/tasks/06-menu-keeps-blur.md](v1.0.x/owner/plan/specs/27-sidebar/tasks/06-menu-keeps-blur.md).
- Task file, a `Browser:` Verification line: a check the builder makes in a browser. [v1.0.x/owner/plan/specs/27-sidebar/tasks/01-settings-pages-in-sidebar.md](v1.0.x/owner/plan/specs/27-sidebar/tasks/01-settings-pages-in-sidebar.md).
- Task file, an `Owner:` Verification line: a check the owner makes; the builder does not open a browser for it. [v1.0.x/owner/plan/specs/27-sidebar/tasks/03-shortcut.md](v1.0.x/owner/plan/specs/27-sidebar/tasks/03-shortcut.md).
- Spec, the sections `1.3 Current structure`, `1.4 Target structure`, `1.5 Flow` and `1.7 Dependencies and env`: when the spec changes files that exist, moves files, has parts that work together, or needs a package, a service or an environment value. [v1.0.x/owner/plan/specs/27-sidebar/27-sidebar.md](v1.0.x/owner/plan/specs/27-sidebar/27-sidebar.md).
- Item file, the front matter lines `decision`, `option` and `decider`: a done item that a decision closed, with the picked option when options were given; `decider` also on an archived item. [v1.0.x/owner/queue/Q42-the-sidebar-has-no-shortcut-to-open-and-close-it.md](v1.0.x/owner/queue/Q42-the-sidebar-has-no-shortcut-to-open-and-close-it.md).
- Item file, the front matter line `depends_on`: an item that waits for other items (`queue/item.py --depends`). [v1.0.x/owner/queue/Q51-remember-the-sidebar-width-for-each-user.md](v1.0.x/owner/queue/Q51-remember-the-sidebar-width-for-each-user.md).
- Item file, the front matter line `lookup: running`: an item whose lookup agent runs (`queue/item.py --lookup Q<n> on`, removed by `off`); the page shows "lookup runs". [v1.0.x/owner/queue/Q50-the-sidebar-width-resets-after-a-reload.md](v1.0.x/owner/queue/Q50-the-sidebar-width-resets-after-a-reload.md).
- Decision file, the front matter lines `source` and `epic`: the item the decision came from, and the epic it joined. [v1.0.x/owner/decisions/D58-the-sidebar-has-a-collapse-shortcut.md](v1.0.x/owner/decisions/D58-the-sidebar-has-a-collapse-shortcut.md).
- Decision file, the front matter line `replaced_by`: an archived decision that a later decision replaced (`decisions/supersede.py`). [v1.0.x/owner/decisions/D60-the-layout-picker-is-a-grid-of-thumbnails.md](v1.0.x/owner/decisions/D60-the-layout-picker-is-a-grid-of-thumbnails.md).
- Epic file, the front matter line `go: given`: the go given in advance, on the owner's `compose delegate` (`epics/new.py --go`); the epic never waits for `delegate`. [v1.0.x/owner/plan/epics/E11.md](v1.0.x/owner/plan/epics/E11.md).
- Epic file, `## Notes`: only what the specs cannot hold, such as a rule change since the last epic, or a skip or a hold during the run. [v1.0.x/owner/plan/epics/E11.md](v1.0.x/owner/plan/epics/E11.md).
- Tracker, `## Attention`: an item the lead or the owner must see; the reason of a blocked or archived task. [v1.0.x/owner/run/trackers/27-sidebar-menus-keep-their-blur-tracker.md](v1.0.x/owner/run/trackers/27-sidebar-menus-keep-their-blur-tracker.md).
- Tracker, `## Notes`: only what a later task, a resume or the owner would otherwise find out again. [v1.0.x/owner/run/trackers/27-collapse-shortcut-tracker.md](v1.0.x/owner/run/trackers/27-collapse-shortcut-tracker.md).
- Epic message, the `**Blocked:**` block and the line C of the `Say:` block: an Epic ready message when a decision waits for another epic. [epic-messages.md](epic-messages.md), Epic ready, with a blocked decision.
