#!/usr/bin/env python3
"""status/data/status.json: the only store of the status of every epic, spec, milestone and
task of a release, and the data of the status page. Library for status/status.py,
sprints/mark.py, lib/grid.py and the readers; no CLI. plan/new_release.py writes the first file.

Five words (STATUSES): "to-do", "in progress", "blocked", "done", "archived". A blocked or
archived item carries a short reason. The key "statuses" of the file is STORED, the five and
"backlog", the word of a decision moved to another release. Stored: the status, reason and
changed time of each milestone and each task. Counted on every write (rollup): the status of a
spec, an epic and a sprint, from the milestones inside. An epic is counted so only once it has
gone (a "starts:" value); before that it is in progress from the owner's compose (D44), and
blocked with the reason DELEGATE_REASON while every row of its Ownership table has a Spec cell
and its file has no "go: given" line (D43). epic_state has the whole rule. An epic entry also
has "step" (EPIC_STEPS or "") and "changed", the time its status or step last changed (a build
that changes neither keeps the stored time). This file is also the store of each milestone's
"sprint" (spec 04, D13: kept for a started milestone, placed again for the others by
lib/ownership.py compute, which reads the started columns from here); lib/ownership.py grid
reads the grid rows from here.

The run file (D82), status/data/runs.json, git-ignored with the rest of status/data, holds what a
build writes, one entry per milestone id (RUNS, read_runs, write_runs): "run", "session" and "at"
(run/runs.py set); "launched", true from the first sprints/mark.py launch on; while the milestone
is in build (from its launch to its merge or its archive; building) its "status", "reason",
"step" (MILESTONE_STEPS: "build" from the launch and from a resume, then the word of
sprints/mark.py step) and "changed", and in "tasks" the status, reason and changed time of each
task set during the build; "commit", the merge commit, from the merge on. During a build the
status file does not change: the merge (done) and a stop with a decision id (archived) move the
statuses of the milestone and its tasks from the entry to the status file, and the entry keeps
"run", "session", "at", "launched", "changed" and "commit".

Two views. The stored view (load_stored, entries_stored) is the status file as it is: only the
code that writes the status file reads it (build, save, set_decision, drop). The live view (load,
entries, old_state) is the stored view with the run file put over the milestones and the tasks,
and the roll-ups of spec, epic and sprint counted again with the same function (count): every
reader and the page data (write_page_data) get it. A reader of the milestones and tasks only
(entries, old_state, load with rollups False) skips the roll-ups, which read every epic file. In
the live view every milestone has "launched", "step" and "commit"; a done milestone is launched,
also with no entry. With no run file the live view is the stored view with those three keys. Both
files are in the one release folder lib/common.py find_folder gives, and both are written under
the one lock status/data/.ids.lock.
Every epic, spec, milestone and task entry also has "decider" (spec 05, D8), worked out on every
build (deciders) and stored in no plan file: an epic "you"; a task the decider of the decision its
module cites ("" when it cites none); a milestone the decider of the first of its tasks that has a
decision ("agent" when none has); a spec the decider of the first decision a module of it cites
("" when none cites one). The decider of a decision is the "decider" line of its file
(lib/decisions.py), "" when the file has none (decisions/decider.py sets it).
The key "decisions" holds one entry per decision, "D<n>": {"round": <n>} (spec 07, D16 keeps the
round out of the decision file): queue/item.py D writes it (set_decision), every build keeps it,
and a release with no such entry has no key. An entry also holds "files", the files the lead
gave for a decision no spec cites yet (epics/overlap.py --files, spec 07 module 1.6.2); every
build drops them by the rule of lib/decisions.py kept_entries. An entry also holds the hold of
the decision (spec 10, D17): "hold" ("yes" or "until <id>") and, with "yes", "hold_reason",
written by decisions/hold.py (set_decision); every build keeps them, in status.data.js too, until
the decision is no longer to-do or blocked (kept_entries), and epics/new.py removes them from
each decision it takes.
Everything else in the file is rebuilt from the specs on every write (build), in the shape of
the status board: release, format, updated, statuses, sprints, epics, specs, milestones, tasks.

Ids: a milestone is its tracker file name without "-tracker.md" ("27-collapse-shortcut"), a
task is "<spec>-<number>" ("27-03"), a spec its number, an epic "E11".

set_status changes one milestone or task, then runs the chain: the roll-up of a task into its
milestone, the JSON file or the run file (a milestone in build and its tasks), the grid
(lib/grid.py refresh, which ends in sync), the page data (status.data.js and the dashboard data,
lib/dashboard.py). The status file is the one store of
the statuses (D82): no spec, task or epic file has a "status:" line, and a file that still has
one is not read for it. Nobody writes a status by hand. A status change makes no commit (D22,
D38): status/sync.py commits the release folder.
- A task set to done with an open "Owner:" box in its Verification list becomes blocked with
  the reason OWNER_REASON; with any other open box the change is refused.
- A task change rolls up into its milestone while the milestone is not done or archived: in
  progress when a task is in work or some are finished, blocked when none is in work and one is
  blocked. A milestone becomes done only by its merge (sprints/mark.py merge, with the commit).
"""
import copy
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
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
FILE = "status/data/status.json"
RUNS = "status/data/runs.json"  # the run file (D82): what a build writes, git-ignored
SCRIPT = "status/data/status.data.js"
STATUSES = ("to-do", "in progress", "blocked", "done", "archived")
# The key "statuses" of the file: the five and "backlog", the word of a decision moved to another
# release (lib/decisions.py).
STORED = ("to-do", "in progress", "blocked", "done", "backlog", "archived")
WITH_REASON = ("blocked", "archived")
CLOSED = ("done", "archived")
MARKS = {"to-do": "·", "in progress": "[ ]", "blocked": "[~]", "done": "[x]", "archived": "[!]"}
OWNER_REASON = "waits for the owner's look"
DELEGATE_REASON = "waits for delegate"
# The step of an epic (D44): its specs are written, the go ran and no builder has started, a
# builder works. An epic in no step has "".
EPIC_STEPS = ("specs", "run starts", "build")
# The step of a milestone in progress (D44): a builder builds, runs the checks of its task files,
# the review runs, the merge runs. A milestone that is not in progress has "".
MILESTONE_STEPS = ("build", "checks", "review", "merge")
GO_KEY, GO_VALUE = "go", "given"  # the front matter line of a go given in advance (D43)
KINDS = ("sprints", "epics", "specs", "milestones", "tasks")
PENDING = "status/data/.pending"  # the list of a failed commit of an older script; the sync removes it
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")
BOX_RE = re.compile(r"^\s*-\s*\[( |x|X)\]\s*(.*)$")


def own():
    return C.load("lib/ownership")


def path(folder):
    return folder / FILE


def active(folder):
    """True for a release whose statuses are in status.json."""
    return path(folder).is_file()


def load(folder, rollups=True):
    """The live view (D82): the stored file with the run file put over it (live); None for a
    release without the status file. Every reader calls it. rollups False leaves the specs, epics
    and sprints as stored: for a reader of the milestones and tasks only, which then reads no epic
    file (live)."""
    data = load_stored(folder)
    # A fresh parse, so the run file goes over it in place: no copy (load runs once per milestone
    # in a build of the grid).
    return None if data is None else _live(folder, data, read_runs(folder), rollups)


def load_stored(folder):
    """The stored view: the status file as a dict; None for a release without it. A file that
    cannot be parsed ends the script with one line. Only the code that writes the status file
    reads it."""
    if not active(folder):
        return None
    try:
        data = json.loads(C.read(path(folder)))
    except ValueError as e:
        C.die(f"{path(folder)} is not valid JSON ({e}): look at \"git diff -- {path(folder)}\", "
              f"correct the line by hand, then run the call again; no status was changed")
    if not (isinstance(data, dict) and isinstance(data.get("milestones"), list) and isinstance(data.get("tasks"), list)):
        C.die(f"{path(folder)} has no milestone and task lists: look at \"git diff -- {path(folder)}\", "
              f"correct the line by hand, then run the call again; no status was changed")
    return data


def stored(data):
    """data as the file stores it: a copy with the key "statuses" STORED."""
    return dict(data, statuses=list(STORED))


def dump(data):
    """The text of status.json for data."""
    return json.dumps(stored(data), indent=2, ensure_ascii=False) + "\n"


def write_json(p, text):
    """Write text to p through a temporary file, so a reader never sees half a file."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)


def entries(folder):
    """({milestone id: entry}, {task id: entry}) of the live view (its roll-ups are not counted:
    load with rollups False)."""
    return _entries(load(folder, rollups=False))


def entries_stored(folder):
    """({milestone id: entry}, {task id: entry}) of the stored view."""
    return _entries(load_stored(folder))


def _entries(data):
    data = data or {}
    return ({m["id"]: m for m in data.get("milestones", [])}, {t["id"]: t for t in data.get("tasks", [])})


def read_runs(folder):
    """The run file as a dict, {milestone id: entry}; {} when it is missing or cannot be read
    (then the live view is the stored view)."""
    try:
        d = json.loads((folder / RUNS).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def write_runs(folder, runs):
    """Write the whole run file: a temporary file in the same folder, then a rename, so a reader
    never sees half a file. The caller holds the lock status/data/.ids.lock: a second lock of the
    same process on a new handle would wait for ever."""
    p = folder / RUNS
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix="runs.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(runs, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, p)


def run_entry(runs, key):
    """The entry of milestone key in the run file runs, a dict ({} when it has none)."""
    e = runs.get(key)
    return e if isinstance(e, dict) else {}


def entry_tasks(entry):
    """{task id: task entry} of the run file entry entry; {} when its "tasks" value is not a dict
    (an entry edited by hand), so that a reader never stops on it."""
    got = entry.get("tasks")
    return got if isinstance(got, dict) else {}


def building(entry):
    """True when the run file entry is of a milestone in build: it holds a status."""
    return entry.get("status") in STATUSES


def lost_runs(runs, have):
    """The ids of the run file entries of a milestone in build that no spec has (have)."""
    return [k for k, e in runs.items() if isinstance(e, dict) and building(e) and k not in have]


def live(folder, data, runs=None, rollups=True):
    """The live view of the stored data (D82): a copy with, for each milestone, its entry of the
    run file runs (read_runs when None) put over it. An entry in build gives the status, reason
    and changed time of the milestone and those of its tasks in "tasks"; every milestone gets
    "launched" (the entry's, true for a done milestone), "commit" (the entry's, for a done
    milestone) and "step" (the entry's, for a milestone in progress). The values of a release
    stored before D82 are read where the entry has none. When an entry is in build and rollups is
    true, the roll-ups of spec, epic and sprint are counted again (count, which reads every epic
    file); with rollups false they stay as stored. An entry of an id no milestone has is
    left out here (build counts one in build as lost). None for None."""
    if data is None:
        return None
    return _live(folder, copy.deepcopy(data), read_runs(folder) if runs is None else runs, rollups)


def _live(folder, out, runs, rollups):
    """live on out in place (load gives a fresh parse, live a copy)."""
    tasks = {t["id"]: t for t in out.get("tasks", [])}
    moved = False
    for m in out.get("milestones", []):
        e = run_entry(runs, m["id"])
        if building(e):
            moved = True
            m.update(status=e["status"], reason=e.get("reason", ""), changed=e.get("changed") or m.get("changed", ""))
            for tid, te in entry_tasks(e).items():
                t = tasks.get(tid)
                if t is not None and isinstance(te, dict) and te.get("status") in STATUSES:
                    t.update(status=te["status"], reason=te.get("reason", ""),
                             changed=te.get("changed") or t.get("changed", ""))
                    t["ownerCheck"] = t["status"] == "blocked" and t["reason"] == OWNER_REASON
        m["launched"] = bool(e.get("launched") or m.get("launched") or m["status"] == "done")
        m["commit"] = (e.get("commit") if "commit" in e else m.get("commit", "")) if m["status"] == "done" else ""
        step = e.get("step") if "step" in e else m.get("step", "")
        m["step"] = (step or MILESTONE_STEPS[0]) if m["status"] == "in progress" else ""
    if moved and rollups:
        # The epics as stored, before count changes them in place.
        old_e = {x.get("id"): dict(x) for x in out.get("epics", []) if isinstance(x, dict)}

        def fresh(epic):
            # The newest changed time of the entries of its milestones, so that a load gives the
            # same time on every call; the stored time when none has one.
            times = [run_entry(runs, m["id"]).get("changed") or "" for m in out["milestones"] if m["epic"] == epic]
            return max(times + [""]) or old_e.get(epic, {}).get("changed", "")
        count(own(), folder, out, old_e, fresh)
    return out


def count(o, folder, data, old_e, fresh):
    """The roll-ups of data, in place, from its milestones and tasks: the status of each spec,
    each epic (epic_state; "changed" the stored time of old_e when its status and step are as
    stored, else fresh(epic id)) and the list of the sprints. build gives the stored statuses,
    live the statuses of the live view: one rule for both views."""
    milestones, tasks = data["milestones"], data["tasks"]
    starts = o.epic_starts(folder)  # read once for all epics, not once per epic
    for s in data["specs"]:
        mine = [m["status"] for m in milestones if m["spec"] == s["id"]]
        inside = mine + [t["status"] for t in tasks if t["spec"] == s["id"]] if mine else []
        s["status"] = rollup(inside)
    for e in data["epics"]:
        counted = rollup(s["status"] for s in data["specs"] if s["epic"] == e["id"])
        word, why, step = epic_state(o, folder, int(e["id"][1:]), counted, milestones, tasks, starts)
        was = old_e.get(e["id"])
        same = was is not None and was.get("status") == word and was.get("step", "") == step
        e.update(status=word, reason=why, step=step, changed=was.get("changed", "") if same else fresh(e["id"]))
    data["sprints"] = []
    for c in sorted({int(m["sprint"][1:]) for m in milestones if m["sprint"]}):
        inside = [m["status"] for m in milestones if m["sprint"] == f"S{c}"]
        data["sprints"].append({"id": f"S{c}", "status": rollup(inside),
                                "done": sum(1 for w in inside if w in CLOSED), "total": len(inside)})


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def rollup(words):
    """One status from the statuses inside. archived is closed, never started: with only archived
    and to-do items nothing has started."""
    words = list(words)
    if not words:
        return STATUSES[0]
    if all(w in CLOSED for w in words):
        return "archived" if all(w == "archived" for w in words) else "done"
    if "in progress" in words:
        return "in progress"
    if "blocked" in words:
        return "blocked"
    return "in progress" if "done" in words else STATUSES[0]


def old_state(folder, stem):
    """The status of the milestone with tracker name stem in the live view (entries), as
    lib/ownership.py tracker_status gives a tracker's Status line: (planned | running | done |
    stopped, detail)."""
    m = entries(folder)[0].get(stem)
    word = m["status"] if m else STATUSES[0]
    if word == "done":
        return "done", m.get("commit", "")
    if word == "archived":
        return "stopped", m.get("reason", "")
    return ("planned" if word == STATUSES[0] else "running"), ""


def boxes(task_file):
    """(open "Owner:" boxes, other open boxes) of the Verification list of a task file."""
    owner = other = 0
    inside = False
    for _, line in C.outside_fences(C.read(task_file)):
        if line.startswith("## "):
            inside = line.strip() == "## Verification"
        m = BOX_RE.match(line) if inside else None
        if m and m.group(1) == " ":
            if m.group(2).startswith("Owner:"):
                owner += 1
            else:
                other += 1
    return owner, other


def keep(old):
    """The stored values of an entry: status, reason and changed."""
    return {"status": old.get("status", STATUSES[0]) if old.get("status") in STATUSES else STATUSES[0],
            "reason": old.get("reason", ""), "changed": old.get("changed", "")}


def build(folder, release, stored=None):
    """The whole status file as a dict, the stored view: from the specs, the grid columns and the
    stored entries (stored, else entries_stored). It never takes a value of the run file: a
    milestone in build keeps its stored status, and no milestone gets "launched", "step" or
    "commit" (D82). Stops, writing nothing, when a stored status or an entry of the run file in
    build has an id no spec has."""
    o = own()
    old_m, old_t = stored or entries_stored(folder)
    plan = folder / f"{release}-plan.md"
    comp = o.compute(folder)
    if comp["errors"]:
        o.print_errors(comp["errors"], "status.json not written")
    coll = o.new_collect(folder, plan)
    titles = o.spec_titles(plan)
    links = dict(coll["rows"])
    scope = {m.group(1): m.group(5) for m in C.load("sprints/swimlanes").PLAN_ROW_RE.finditer(
        C.read(plan) if plan.is_file() else "")}
    by_name = {m["name"]: m for m in comp["milestones"]}
    stem = {b["name"]: b["tracker"].name.removesuffix("-tracker.md")
            for bl in coll["blocks"].values() for b in bl}
    epic_of = {num: o.spec_epic(p) for num, p in coll["docs"]}
    fmt = (load_stored(folder) or {}).get("format") or C.skill_version()
    # The status file is the store of the sprint. The placement (comp, which keeps the column of
    # a started milestone from this file) gives it to each milestone of a spec in an epic; there
    # is no grid file to read it back from.
    gcols = {m["name"]: comp["col"][m["name"]] for m in comp["milestones"]
             if epic_of.get(m["spec"]) and m["name"] in comp["col"]}
    milestones, tasks = [], []
    dec_of = deciders(folder)

    def decider(d):
        return dec_of.get(d, "") if d else ""

    def task_entry(num, t, mid):
        tid = f"{num}-{t['id']}"
        has_file = bool(t["path"] and t["path"].is_file())
        e = {"id": tid, "milestone": mid, "spec": num, "number": t["id"],
             "title": t["title"] if t["path"] else re.sub(r"^-\s*Task\s+\d+:\s*", "", t["title"])}
        e.update(keep(old_t.get(tid, {})))
        kind = o.front_matter(C.read(t["path"])).get("type", "") if has_file else ""
        e.update(ownerCheck=e["status"] == "blocked" and e["reason"] == OWNER_REASON,
                 type=kind if kind in ("feat", "bug") else "feat", decision=t["decision"] or "",
                 file=t["path"].relative_to(folder).as_posix() if has_file else "",
                 decider=decider(t["decision"] or ""))
        return e

    for num, p in coll["docs"]:
        placed = set()
        epic = f"E{epic_of[num]}" if epic_of.get(num) else ""
        for k, b in enumerate(coll["blocks"][num], 1):
            mid = stem[b["name"]]
            m = by_name.get(b["name"], {})
            col = gcols.get(b["name"])
            n = int(b["id"].rsplit(".", 1)[1]) if b["id"] else k
            e = {"id": mid, "name": b["name"], "number": n, "section": b["id"] or f"2.2.{n}", "ref": f"{num}.{n}",
                 "epic": epic, "spec": num, "sprint": f"S{col}" if col else ""}
            e.update(keep(old_m.get(mid, {})))
            e.update(critical=b["name"] in comp["paths"].get(epic_of.get(num), []),
                     depends=[stem[d] for d in m.get("deps", []) if d in stem],
                     outcome=scope.get(num, ""), files=m.get("files", []))
            milestones.append(e)
            for t in b["tasks"]:
                placed.add(t["id"])
                tasks.append(task_entry(num, t, mid))
            first = next((x for x in tasks if x["milestone"] == mid and x["decision"]), None)
            e["decider"] = decider(first["decision"]) if first else "agent"
        for t in o.read_spec(p)["tasks"].values():
            if t["id"] not in placed:
                tasks.append(task_entry(num, t, ""))
    have = {e["id"] for e in milestones + tasks}
    lost = sorted(set(i for i, e in {**old_m, **old_t}.items()
                      if i not in have and (e.get("status", STATUSES[0]) != STATUSES[0] or e.get("changed")))
                  | set(lost_runs(read_runs(folder), have)))
    if lost:
        C.die(f"status.json holds statuses no spec has now: {', '.join(lost)}. A spec lost its row or link in "
              "the Deliverables table, or a milestone or task was renamed or removed: restore it, or drop "
              f"each entry with status/status.py {release} drop <id>. Nothing written")
    specs = []
    for num, p in coll["docs"]:
        specs.append({"id": num, "title": titles.get(num, ""), "path": links[num],
                      "epic": f"E{epic_of[num]}" if epic_of.get(num) else "", "status": ""})
        cite = next((c for c in o.read_spec(p)["modules"].values() if c), None)
        specs[-1]["decider"] = decider(f"D{cite[0]}" if cite else "")
    epics = []
    old_e = {e.get("id"): e for e in (load_stored(folder) or {}).get("epics", []) if isinstance(e, dict)}
    for n in o.epic_numbers(folder):
        mine = [s for s in specs if s["epic"] == f"E{n}"]
        head = re.search(rf"^# E{n}:?[ \t]+(\S.*?)[ \t]*$", C.read(o.epic_path(folder, n)), re.M)
        epics.append({"id": f"E{n}", "name": head.group(1) if head else (mine[0]["title"] if mine else ""),
                      "status": "", "reason": "", "step": "", "changed": "", "decider": "you",
                      "specs": [s["id"] for s in mine]})
    data = {"specs": specs, "epics": epics, "milestones": milestones, "tasks": tasks}
    count(o, folder, data, old_e, lambda epic: now())
    sprints = data["sprints"]
    out = {"release": release, "format": fmt,
           "updated": now(), "statuses": list(STORED),
           "sprints": sprints, "epics": epics, "specs": specs, "milestones": milestones, "tasks": tasks}
    kept = C.load("lib/decisions").kept_entries(folder, decision_entries(folder))
    if kept:
        out["decisions"] = kept
    return out


def decision_entries(folder):
    """{"D<n>": entry} of the key "decisions" of the stored file; {} when there is none."""
    got = (load_stored(folder) or {}).get("decisions")
    return got if isinstance(got, dict) else {}


def set_decision(folder, ident, **fields):
    """The entry of decision ident in the key "decisions" with fields set (None removes a field;
    an entry left empty is removed), the entries in the order of the numbers; then status.json
    written. The caller writes the page data (write_page_data). Returns the path
    of status.json. It reads the stored view: a decision recorded during a build writes no live
    value into the status file."""
    data = load_stored(folder)
    if data is None:
        C.die(f"{path(folder)} missing: run sprints/refresh.py {folder.parent.name} first")
    entries = dict(data.get("decisions") or {})
    entry = dict(entries.get(ident) or {})
    for k, v in fields.items():
        if v is None:
            entry.pop(k, None)
        else:
            entry[k] = v
    if entry:
        entries[ident] = entry
    else:
        entries.pop(ident, None)
    order = lambda k: int(re.sub(r"\D", "", k) or 0)
    data["decisions"] = {k: entries[k] for k in sorted(entries, key=order)}
    if not data["decisions"]:
        data.pop("decisions")
    write_json(path(folder), dump(data))
    return path(folder)


def deciders(folder):
    """{"D<n>": decider}: the "decider" line of each decision file (a file with no such line has
    no entry: its decider is "")."""
    return {f"D{c['num']}": c["decider"] for c in C.load("lib/decisions").file_cards(folder) if c["decider"]}


def epic_state(o, folder, n, counted, milestones, tasks, starts=None):
    """(status, reason, step) of epic n, from its file (spec 22, module 1.6.2; D43, D44):
    - no row in its Ownership table (the stub of the next epic): to-do, with or without "starts:";
    - with a "starts:" value (the go ran) the status counted from its specs: to-do counts as in
      progress with the step "run starts", in progress has the step "build", blocked has the
      reason of its first blocked milestone (else task), done and archived stay;
    - else a row with no Spec cell (the specs are being written): in progress, step "specs";
    - else (the specs are ready) blocked with DELEGATE_REASON, or in progress with the step
      "specs" when the file has the line "go: given" (the go given in advance).
    starts is the epic_starts of lib/ownership.py when the caller read it already, else None."""
    text = C.read(o.epic_path(folder, n))
    rows, _ = o.read_table(text)
    if not rows:
        return STATUSES[0], "", ""
    starts = o.epic_starts(folder) if starts is None else starts
    if o.SPRINT_VALUE_RE.match(starts.get(n) or ""):
        if counted == STATUSES[0]:
            return "in progress", "", EPIC_STEPS[1]
        if counted == "in progress":
            return counted, "", EPIC_STEPS[2]
        if counted != "blocked":
            return counted, "", ""
        mine = [m for m in milestones if m["epic"] == f"E{n}"]
        ids = {m["id"] for m in mine}
        held = [m for m in mine if m["status"] == "blocked"]
        held += [t for t in tasks if t["milestone"] in ids and t["status"] == "blocked"]
        return counted, next((x["reason"] for x in held if x["reason"]), ""), ""
    if all(r["spec"] for r in rows) and o.front_matter(text).get(GO_KEY) != GO_VALUE:
        return "blocked", DELEGATE_REASON, ""
    return "in progress", "", EPIC_STEPS[0]


def save(folder, data):
    """Write status.json from data, the stored view (build), when anything but the time changed,
    and the page data of its live view (write_page_data)."""
    p = path(folder)
    old = load_stored(folder)
    if old is not None and {**old, "updated": ""} == {**data, "updated": ""}:
        data = old
    else:
        write_json(p, dump(data))
    write_page_data(folder, data)


def short_name(folder, release):
    """The short name of the release (D81), "<code>-<release without "v" and ".x">" ("Exp-2.1"):
    the start of its session names, from short_name of scripts/run/name.py, so the page and the
    session names never differ. The folder of the code: the cwd of the lead entry of this release
    folder in the registry, else the project folder that holds .ai/plans/. "" when it cannot be
    made: the page then shows the release name."""
    p = Path(os.path.abspath(folder))
    parts = p.parts
    root = str(Path(*parts[:len(parts) - 1 - parts[::-1].index(".ai")])) if ".ai" in parts else ""
    try:
        return C.load("run/name").short_name(release or "", root, os.path.realpath(p)) or ""
    except Exception:  # the page data is written in every step: a short name never stops it
        return ""


def write_page_data(folder, data=None):
    """status.data.js, the data of the page status/index.html: the live view (live) of data, the
    stored view (default: the status file), plus "root" and "shortName" (short_name), the two not
    stored; also dashboard.data.js and dashboard.json, which lib/queue.py write_data writes
    through lib/dashboard.py from the live view, so they are written with status.data.js in every
    step, also after a change of the run file only."""
    data = stored(live(folder, data or load_stored(folder)))
    page = {k: v for k, v in data.items() if k == "release"}
    page["shortName"] = short_name(folder, data.get("release", ""))
    page.update({k: v for k, v in data.items() if k in ("format", "updated")})
    page.update(root=str(folder), **{k: v for k, v in data.items() if k not in page})
    write_json(folder / SCRIPT, f"window.STATUS_DATA = {json.dumps(page, indent=2, ensure_ascii=False)};\n")
    C.load("lib/queue").write_data(folder)


def sync(folder, release, stored=None):
    """Rebuild and write the status file and the page data; the last step of lib/grid.py
    refresh. It writes no plan file."""
    data = build(folder, release, stored)
    save(folder, data)
    return data


def finish(root, folder, message, sync=False, done_before=()):
    """The end of a status command that changed something, under the lock: the sync
    (sync_commit) with message when sync is true (sprints/mark.py merge) or an epic became done
    (its id is in done_epics now and not in done_before); else no commit (D22): the files stay
    written and uncommitted until the next sync. Returns True when a commit was made."""
    if sync or done_epics(folder) - set(done_before):
        return sync_commit(root, folder, message)
    return False


def done_epics(folder):
    """The ids of the epics whose stored status is done."""
    return {e["id"] for e in (load_stored(folder) or {}).get("epics", []) if e["status"] == "done"}


def sync_commit(root, folder, message, why=""):
    """The sync (D22, D38): one commit of every change under the release folder, by that path only
    (lib/common.py commit_tree; why is the one line of a git failure, lib/common.py git_failed). The caller
    holds the lock (lib/common.py lock_file). Removes the list status/data/.pending that an older
    script left after a failed commit: its files are under the folder too. Returns False when
    there was nothing to commit. It commits at every call: status/sync.py calls it only when the
    call names its checkpoint word (D74, D75)."""
    done = C.commit_tree(root, folder, message, why)
    (folder / PENDING).unlink(missing_ok=True)
    return done


def open_files(root, folder):
    """The count of the changed, new and removed files under the release folder that git does not
    ignore: what the next checkpoint commits. 0 when git cannot read the folder."""
    repo, (where,) = C.plan_repo(root, [folder])
    r = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=all", "--", where],
                       capture_output=True, text=True)
    return 0 if r.returncode else len([l for l in r.stdout.splitlines() if l.strip()])


def merge_sync(root, folder, key, sha, message):
    """The plan commit of sprints/mark.py merge (D71), under the lock, after the statuses are
    written (set_status: done in the status file, sha in the "commit" of the entry of the run
    file): every change under the release folder goes into the merge commit sha (lib/common.py
    amend_merge). Then the id of the amended commit, cut to the length of sha, takes the place of
    sha in the "commit" of the entry of the run file (D82), the page data is written, and one line
    names it: the run file is git-ignored, so nothing under the release folder stays open. When
    the step cannot amend (sha is not HEAD, not a merge commit, pushed already, in another
    repository than the release folder, or the amend failed) it prints one line with the case and
    makes the plan commit of the sync (sync_commit) with message, as before D71. Returns True when
    a commit was made or amended."""
    (folder / PENDING).unlink(missing_ok=True)
    new, case = C.amend_merge(root, folder, sha)
    if new == "":
        return False
    if new is None:
        print(f"merge commit not amended: {case}; one plan commit instead")
        return sync_commit(root, folder, message)
    short = new[:len(sha)]
    runs = read_runs(folder)
    runs[key] = dict(run_entry(runs, key), commit=short)
    write_runs(folder, runs)
    write_page_data(folder)
    print(f"merge commit amended: {short} holds the plan changes (was {sha}); {RUNS} names it")
    return True


def synced_line(root, folder):
    """The line of a sync that made a commit: "synced: <n> file(s), <short sha>", from HEAD of the
    plan repository (lib/common.py plan_repo)."""
    repo, _ = C.plan_repo(root, [folder])
    show = subprocess.run(["git", "-C", str(repo), "show", "--name-only", "--format=%h", "HEAD"],
                          capture_output=True, text=True).stdout.split("\n")
    show = [l for l in show if l.strip()]
    return f"synced: {len(show) - 1} file(s), {show[0] if show else 'HEAD'}"


def drop(folder, release, ident):
    """Remove one stored milestone or task entry that no spec has, and the entry of the run file
    of such a milestone. Returns its kind, or None when neither file has such an entry. Dies when
    a spec still has the milestone or task."""
    o = own()
    live = set()
    for num, bl in o.new_collect(folder, folder / f"{release}-plan.md")["blocks"].items():
        for b in bl:
            live.add(b["tracker"].name.removesuffix("-tracker.md"))
    for num, p in o.spec_files(folder):
        doc = o.read_spec(p)
        live |= {f"{num}-{t}" for t in doc["tasks"]} | {f"{num}-{t['id']}" for b in doc["blocks"] for t in b["tasks"]}
    if ident in live:
        C.die(f"{ident} is a milestone or task a spec still has: drop removes only an entry no spec has")
    data = load_stored(folder)
    runs = read_runs(folder)
    found = None
    if ident in runs:
        runs.pop(ident)
        write_runs(folder, runs)
        found = "milestone"
    for kind in ("milestones", "tasks"):
        left = [e for e in data[kind] if e["id"] != ident]
        if len(left) != len(data[kind]):
            data[kind] = left
            write_json(path(folder), dump(data))
            return kind[:-1]
    return found


def find(data, ident):
    """("milestone" | "task" | "spec" | "epic", entry) of an id, or (None, None)."""
    for kind in ("milestones", "tasks", "specs", "epics"):
        for e in data[kind]:
            if e["id"] == ident:
                return kind[:-1], e
    return None, None


def set_step(folder, release, ident, step):
    """Set the step of milestone ident, which is in progress (sprints/mark.py step, D44), with a
    new "changed" time, in its entry of the run file (D82), then write the page data
    (sprints/swimlanes.py write). The status file does not change. The caller holds the lock.
    Returns (entry of the live view, True), or (entry, False) when the milestone has that step
    already (nothing is written). Dies, before anything is written, on a word that is not one of
    MILESTONE_STEPS, an id that is no milestone, and a milestone that is not in progress in the
    live view."""
    if step not in MILESTONE_STEPS:
        C.die(f"bad step '{step}': one of {', '.join(MILESTONE_STEPS)}; nothing written")
    runs = read_runs(folder)
    view = live(folder, build(folder, release), runs)
    kind, e = find(view, ident)
    if kind != "milestone":
        C.die(f"no milestone has the id {ident}; nothing written")
    if e["status"] != "in progress":
        C.die(f"{ident}: {e['status']}, not in progress: a step is set only on a milestone in progress; "
              "nothing written")
    if e.get("step") == step:
        return e, False
    e.update(step=step, changed=now())
    runs[ident] = dict(run_entry(runs, ident), step=step, changed=e["changed"])
    write_runs(folder, runs)
    C.load("sprints/swimlanes").write(folder, release, quiet=True)
    return e, True


def set_status(folder, release, ident, status, reason="", commit="", locked=False, boxes_in=None,
               launched=False):
    """Set one milestone or task and run the chain. launched (sprints/mark.py launch): the
    milestone's "launched" becomes true, and stays true. Returns (kind, entry of the live view,
    the word stored), the word None when nothing changed (then nothing is written). Dies on an
    unknown id, a spec or an epic, a word that is not one of the five, a missing reason, a task
    set to done with an open box that is not an "Owner:" line, a milestone set to done without a
    commit hash or with a task that is not finished. The checks read the live view.

    Where it writes (D82): a launch, and every change of a milestone in build (building) or of
    one of its tasks, goes to the entry of the run file; the status file does not change. done
    (the merge) and archived of a milestone in build move the statuses of its tasks from the
    entry to the status file, then the milestone's: the entry keeps "launched" and gets "commit"
    (the given commit for done, "" for archived), and loses "status", "reason", "step" and
    "tasks". Every other change (a milestone that is not launched: a wait before a launch, a
    hold; a task of a milestone not in build) goes to the status file, as before D82."""
    if status not in STATUSES:
        C.die(f"bad status '{status}': one of {', '.join(STATUSES)}")
    data = build(folder, release)
    runs = read_runs(folder)
    view = live(folder, data, runs)
    kind, e = find(view, ident)
    if kind is None:
        C.die(f"no milestone or task has the id {ident}")
    if kind in ("spec", "epic"):
        C.die(f"the status of {kind} {ident} is counted from what is inside it, never set")
    reason = reason.strip()
    if kind == "task" and status == "done" and e["file"]:
        mine_copy = (boxes_in or folder) / e["file"]  # the builder ticks the boxes in its own copy
        owner, other = boxes(mine_copy if mine_copy.is_file() else folder / e["file"])
        if other:
            C.die(f"task {ident} has {other} open Verification box(es): tick them first")
        if owner:
            status, reason = "blocked", OWNER_REASON
    if status in WITH_REASON and not reason:
        C.die(f'{status} needs --reason "<text>"')
    mid = ident if kind == "milestone" else e["milestone"]
    mine = [t for t in view["tasks"] if t["milestone"] == mid]
    if kind == "milestone" and status == "done":
        if not COMMIT_RE.match(commit):
            C.die(f"milestone {ident}: done is its merge and needs --commit <sha>, 7 to 40 hex characters")
        open_ = [t["number"] for t in mine if not (t["status"] in CLOSED or t["ownerCheck"])]
        if open_:
            C.die(f"milestone {ident} cannot merge: task(s) {', '.join(open_)} are not done, archived or "
                  "waiting for the owner's look")
    new = {"status": status, "reason": reason if status in WITH_REASON else ""}
    if kind == "milestone":
        new["commit"] = commit if status == "done" else ""
        if launched:
            new["launched"] = True
    if all(e[k] == v for k, v in new.items()):
        return kind, e, None
    was = e["status"]
    entry = dict(run_entry(runs, mid)) if mid else {}
    in_build = building(entry)
    store_m = find(data, mid)[1] if mid else None
    e.update(new, changed=now())
    if kind == "milestone":  # the step (D44): build from a launch or a resume, "" when not in progress
        keep_step = e.get("step") if was == status else ""
        e["step"] = (keep_step or MILESTONE_STEPS[0]) if status == "in progress" else ""
        if status in CLOSED and in_build:
            # The end of a build (the merge, or a stop with a decision id): the statuses of the
            # tasks and of the milestone move from the entry to the status file.
            for t in data["tasks"]:
                got = entry_tasks(entry).get(t["id"])
                if t["milestone"] == mid and isinstance(got, dict) and got.get("status") in STATUSES:
                    t.update(status=got["status"], reason=got.get("reason", ""),
                             changed=got.get("changed") or t.get("changed", ""))
                    t["ownerCheck"] = t["status"] == "blocked" and t["reason"] == OWNER_REASON
            for k in ("status", "reason", "step", "tasks"):
                entry.pop(k, None)
            store_m.update(status=status, reason=new["reason"], changed=e["changed"])
            entry.update(commit=new["commit"], changed=e["changed"])
        elif launched or in_build:
            entry.update(status=status, reason=new["reason"], step=e["step"], changed=e["changed"])
            entry["tasks"] = entry_tasks(entry)
            if launched:
                entry["launched"] = True
        else:
            store_m.update(status=status, reason=new["reason"], changed=e["changed"])
            if status == "done":
                entry.update(commit=commit, changed=e["changed"])
            elif entry.get("commit"):
                entry["commit"] = ""
    else:
        e["ownerCheck"] = status == "blocked" and reason == OWNER_REASON
        m = find(view, mid)[1] if mid else None
        if in_build:
            entry["tasks"] = dict(entry_tasks(entry), **{ident: {"status": status, "reason": new["reason"],
                                                                 "changed": e["changed"]}})
        else:
            find(data, ident)[1].update(status=status, reason=new["reason"], changed=e["changed"],
                                        ownerCheck=e["ownerCheck"])
        # The roll-up of a task into its milestone: into the entry of a milestone in build, else
        # into the status file.
        mine_words = [t["status"] for t in mine]
        if m and m["status"] not in CLOSED and any(w not in (STATUSES[0], "archived") for w in mine_words):
            word = rollup(mine_words)
            word = "in progress" if word in CLOSED else word
            why = next((t["reason"] for t in mine if t["status"] == "blocked"), "") if word == "blocked" else ""
            if (m["status"], m["reason"]) != (word, why):
                step = (m.get("step") if m["status"] == word else "") or MILESTONE_STEPS[0]
                m.update(status=word, reason=why, changed=now(), step=step if word == "in progress" else "")
                if in_build:
                    entry.update(status=word, reason=why, changed=m["changed"], step=m["step"])
                else:
                    store_m.update(status=word, reason=why, changed=m["changed"])
    # The order of the two writes (task 04) keeps a call cut off between them repairable by the
    # same call run again. The end of a build (the entry loses its status): the status file
    # first, so the entry stays in build over a stored done or archived. Every other change: the
    # run file first, so a merge with no launch keeps its commit in the entry while the stored
    # status is not yet done.
    def write_status():
        old = load_stored(folder)
        if old is None or {**old, "updated": ""} != {**data, "updated": ""}:
            write_json(path(folder), dump(data))

    def write_run():
        if mid and entry != run_entry(runs, mid):
            runs[mid] = entry
            write_runs(folder, runs)

    ends_build = kind == "milestone" and status in CLOSED and in_build
    for write in ((write_status, write_run) if ends_build else (write_run, write_status)):
        write()
    C.load("lib/grid").refresh(folder, release, quiet=True, locked=locked)
    C.load("sprints/swimlanes").write(folder, release, quiet=True)
    return kind, e, status
