#!/usr/bin/env python3
"""The grid of a release, built from the ownership facts (lib/ownership.py compute, in memory):
milestones (rows) and sprints (columns). Library, no CLI. No grid file is written or read (spec
04, D13): the grid text is built from the live view (lib/status.py load) and returned
(sprints/grid.py prints it), and the status file holds each milestone's sprint (lib/status.py).

Columns are the ownership arithmetic: the longest chain ending at a milestone plus one, never
before its epic's "Starts: S<n>" line in plan/epics/E<n>.md. The text holds "# <release> sprints",
an "Updated:" line, the grid "| Milestone | S1 | ... |" and the legend of the marks: a milestone's
mark in its own column, blank elsewhere. Marks are "·", "[ ]", "[~]", "[x]" or "[!]"
(reference/formats.md, Milestone status), from the status of each milestone (lib/status.py MARKS).
A row read from the status file (stored_rows) keeps every cell as it is once it is finished
("[x]" or "[!]"). Every other row is placed again; a running or waiting row carries its "[ ]" or
"[~]" to its new column. A row whose milestone no longer exists is dropped, unless it carries a
run mark: then it is kept with a warning.

Rows: every milestone of a spec that carries a "- Epic: E<n>" line (epics/tag.py). An epic's
milestones start at its start sprint (the current sprint at its go), a milestone added after go
at its own "- Starts: S<n>" line (plan/milestone.py); dependent ones open the next column. Row text
is the epic label, the spec number and the milestone name, "E1 01 Filtering"; rows sorted by
epic, spec number, then milestone order in the spec.

write_grid() builds the grid text only (sprints/grid.py). refresh() is the chain every grid change
runs, in this order: the placement, stored in the status file by lib/status.py sync; the Sprint
column of the "## Ownership" table of every unfinished epic that has gone (a Starts value, not
every decision in Done), touching only that column (lib/ownership.py sync_sprint_columns),
finished epics' files left alone; then the status rule on every decision file (lib/decisions.py
sync_files), so a merge reaches the decisions. sprints/refresh.py, sprints/mark.py, run/go.py
(through sprints/refresh.py) and plan/milestone.py use refresh(); the page data
(sprints/swimlanes.py) follows it. resume_mark() is the cell a resume of sprints/mark.py sets.
"""
import datetime
import importlib.util
import sys
from pathlib import Path


def _common():
    name = "expedition_lib_common"
    if name not in sys.modules:
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / "common.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


C = _common()
RUN_MARKS = ("[ ]", "[~]", "[x]", "[!]")
FINISHED = ("[x]", "[!]")
PLANNED = "·"


def marked(cells):
    return any(c in RUN_MARKS for c in cells)


def finished(cells):
    return any(c in FINISHED for c in cells)


def mark_of(cells):
    """The run mark a row carries, "·" when it has none."""
    return next((c for c in cells if c in RUN_MARKS), PLANNED)


def build(release, milestones, col, existing, num_key, label, marks):
    """Return (text, warnings) for the grid. label maps a milestone name to its epic number;
    marks is {status word: mark}, for the legend line."""
    n_old, rows_old = existing
    label = label or {}
    old = dict(rows_old)
    warnings = []
    names = [m["name"] for m in milestones]
    spec = {m["name"]: m["spec"] for m in milestones}
    order = {m["name"]: i for i, m in enumerate(milestones)}
    place = {}
    for name in names:
        cells = old.get(name)
        if cells is not None and finished(cells):
            place[name] = list(cells)
        else:
            place[name] = (col[name], mark_of(cells or []))
    kept = []
    for name, cells in rows_old:
        if name not in col and marked(cells):
            kept.append(name)
            place[name] = list(cells)
            warnings.append(f"row '{name}' is no milestone or in no epic but carries a mark: kept")
    width = max([n_old] + [v[0] for v in place.values() if isinstance(v, tuple)] + [1])

    def cells_of(name):
        v = place[name]
        if isinstance(v, tuple):
            return [v[1] if i + 1 == v[0] else "" for i in range(width)]
        return (v + [""] * width)[:width]

    old_order = {name: i for i, (name, _) in enumerate(rows_old)}
    rows = sorted(names + kept, key=lambda n: (
        label.get(n) or 10 ** 6, num_key(spec.get(n)), order.get(n, len(order) + old_order.get(n, 0))))
    now = datetime.datetime.now()
    head = "| Milestone | " + " | ".join(f"S{i + 1}" for i in range(width)) + " |"
    sep = "|---|" + "---|" * width
    show = lambda name: f"E{label[name]} {spec[name]} {name}" if label.get(name) else name
    body = "".join(f"| {show(name)} | " + " | ".join(cells_of(name)) + " |\n" for name in rows)
    legend = ", ".join(f"`{m}` {w}" for w, m in marks.items())
    return f"# {release} sprints\n\nUpdated: {now:%Y-%m-%d %H:%M}\n\n{head}\n{sep}\n{body}\nMarks: {legend}.\n", warnings


def epic_rows(folder, own, milestones):
    """{milestone name: epic number} for every milestone whose spec carries an Epic line."""
    epics = own.spec_epics(folder)
    return {m["name"]: epics[m["spec"]][0] for m in milestones
            if m["spec"] in epics and epics[m["spec"]][0]}


def compute_or_die(own, folder):
    """The ownership facts; dies when the milestones do not schedule."""
    comp = own.compute(folder)
    if comp["errors"]:
        for e in comp["errors"]:
            print(f"error: {e}", file=sys.stderr)
        C.die("the milestones do not schedule: fix the specs (sprints/check.py names the error)")
    return comp


def write_grid(folder, release, quiet=False):
    """(the grid text, the ownership facts): the text built from the status file; no file is
    written or read."""
    own = C.load("lib/ownership")
    comp = compute_or_die(own, folder)
    milestones, col = comp["milestones"], comp["col"]
    st = C.load("lib/status")
    label = epic_rows(folder, own, milestones)
    milestones = [m for m in milestones if m["name"] in label]
    text, warnings = build(release, milestones, col, stored_rows(st, folder), C.num_key, label, st.MARKS)
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    return text, comp


def stored_rows(st, folder):
    """(column count, rows) of the grid as the live view gives it (lib/status.py entries: the run
    file over status.json, D82): each milestone's mark, from its status, in the column of its
    sprint."""
    rows = []
    for m in st.entries(folder)[0].values():
        if m.get("sprint"):
            c = int(m["sprint"][1:])
            rows.append((m["name"], [""] * (c - 1) + [st.MARKS[m["status"]]]))
    n = max([len(c) for _, c in rows] + [0])
    return n, [(name, c + [""] * (n - len(c))) for name, c in rows]


def sync_epics(folder, comp):
    """The Sprint column of every unfinished epic's table, from the grid (lib/ownership.py grid,
    from the status file); prints each file."""
    for p in C.load("lib/ownership").sync_sprint_columns(folder, comp):
        print(f"{p}: Sprint column synced with the grid")


def sync_decisions(folder, locked=False):
    """The status rule on every decision file and the list (lib/decisions.py sync_files): prints
    "decisions: D9 to in progress" and writes the dashboard data again when a file changed. Takes
    the .ids.lock lock unless the caller holds it (locked=True)."""
    dc = C.load("lib/decisions")
    moved = dc.sync_file(folder, None if locked else C.lock_file(folder))
    if moved:
        print(f"decisions: {dc.moved_text(moved)}")
        dc.write_data(folder)  # the status chain wrote the dashboard data before this step


def refresh(folder, release, quiet=False, locked=False):
    """The chain after a grid change: the placement, the epic files' Sprint column, the decision
    files. locked=True: the caller holds the .ids.lock lock. Returns the grid text. The status
    file is written before the Sprint column, because the placement is stored there and the
    column is read from there."""
    text, comp = write_grid(folder, release, quiet)
    C.load("lib/status").sync(folder, release)
    sync_epics(folder, comp)
    sync_decisions(folder, locked)
    return text


MARKS = {"launch": "[ ]", "wait": "[~]", "merge": "[x]", "stop": "[!]"}
ACTIONS = sorted(MARKS) + ["resume"]


def resume_mark(folder, key):
    """The cell a resume sets on the "[~]" cell of the milestone with tracker key key: "[ ]" when
    it was launched before (lib/ownership.py launched_keys: its "launched" value in the run file,
    D82), "·" when it never was."""
    keys = C.load("lib/ownership").launched_keys(folder)
    return "[ ]" if keys is None or key in keys else PLANNED
