#!/usr/bin/env python3
"""status/data/status.json: the only store of the status of every epic, spec, milestone and
task of a release, and the data of the status page. Library for status/status.py,
sprints/mark.py, lib/grid.py and the readers; no CLI. plan/new_release.py writes the first file.

Five words (STATUSES): "to-do", "in progress", "blocked", "done", "archived". A blocked or
archived item carries a short reason. The key "statuses" of the file is STORED, the five and
"backlog", the word of a decision moved to another release. Stored: the status, reason, changed
time and merge commit of each milestone, and the status, reason and changed time of each task.
Counted on every write (rollup): the status of a spec, an epic and a sprint, from the milestones
inside. An epic is counted so only once it has gone (a "starts:" value); before that it is
in progress from the owner's compose (D44), and blocked with the reason DELEGATE_REASON while
every row of its Ownership table has a Spec cell and its file has no "go: given" line (D43).
epic_state has the whole rule. An epic entry also has "step" (EPIC_STEPS or "") and "changed",
the time its status or step last changed (a build that changes neither keeps the stored time).
A milestone entry also has "step" (MILESTONE_STEPS or "", D44): "build" from its launch, and from
a resume or a roll-up that makes it in progress; then the word of sprints/mark.py step (set_step);
"" while it is not in progress (merge, wait and stop clear it). A step change sets "changed".
This file is also the store of each milestone's "sprint" (spec 04, D13: kept for a started
milestone, placed again for the others by lib/ownership.py compute, which reads the started
columns from here) and of "launched", true from its first sprints/mark.py launch on;
lib/ownership.py grid reads the grid rows from here.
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
milestone, the JSON file, the grid (lib/grid.py refresh, which ends in sync), the page data
(status.data.js and the dashboard data, lib/dashboard.py), and the "status:" front matter line of
every task, spec and epic file (mirror), but a task file of a milestone in build (in_build). Nobody writes a status by hand. A status change makes no
commit (D22, D38): status/sync.py commits the release folder.
- A task set to done with an open "Owner:" box in its Verification list becomes blocked with
  the reason OWNER_REASON; with any other open box the change is refused.
- A task change rolls up into its milestone while the milestone is not done or archived: in
  progress when a task is in work or some are finished, blocked when none is in work and one is
  blocked. A milestone becomes done only by its merge (sprints/mark.py merge, with the commit).
"""
import datetime
import importlib.util
import json
import os
import re
import subprocess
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
FILE = "status/data/status.json"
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


def load(folder):
    """The stored file as a dict; None for a release without it. A file that cannot be parsed
    ends the script with one line."""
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
    """({milestone id: entry}, {task id: entry}) of the stored file."""
    data = load(folder) or {}
    return ({m["id"]: m for m in data.get("milestones", [])}, {t["id"]: t for t in data.get("tasks", [])})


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
    """The stored status of the milestone with tracker name stem, as lib/ownership.py
    tracker_status gives a tracker's Status line: (planned | running | done | stopped, detail)."""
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


def keep(old, with_commit=False):
    out = {"status": old.get("status", STATUSES[0]) if old.get("status") in STATUSES else STATUSES[0],
           "reason": old.get("reason", ""), "changed": old.get("changed", "")}
    if with_commit:
        out["commit"] = old.get("commit", "")
    return out


def build(folder, release, stored=None):
    """The whole file as a dict, from the specs, the grid columns and the stored entries."""
    o = own()
    old_m, old_t = stored or entries(folder)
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
    fmt = (load(folder) or {}).get("format") or C.skill_version()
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
            e.update(keep(old_m.get(mid, {}), with_commit=True))
            e["launched"] = bool(old_m.get(mid, {}).get("launched"))
            e["step"] = old_m.get(mid, {}).get("step", "") if e["status"] == "in progress" else ""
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
    lost = sorted(i for i, e in {**old_m, **old_t}.items()
                  if i not in have and (e.get("status", STATUSES[0]) != STATUSES[0] or e.get("changed")))
    if lost:
        C.die(f"status.json holds statuses no spec has now: {', '.join(lost)}. A spec lost its row or link in "
              "the Deliverables table, or a milestone or task was renamed or removed: restore it, or drop "
              f"each entry with status/status.py {release} drop <id>. Nothing written")
    specs = []
    for num, p in coll["docs"]:
        mine = [m["status"] for m in milestones if m["spec"] == num]
        inside = mine + [t["status"] for t in tasks if t["spec"] == num] if mine else []
        specs.append({"id": num, "title": titles.get(num, ""), "path": links[num],
                      "epic": f"E{epic_of[num]}" if epic_of.get(num) else "", "status": rollup(inside)})
        cite = next((c for c in o.read_spec(p)["modules"].values() if c), None)
        specs[-1]["decider"] = decider(f"D{cite[0]}" if cite else "")
    epics = []
    old_e = {e.get("id"): e for e in (load(folder) or {}).get("epics", []) if isinstance(e, dict)}
    for n in o.epic_numbers(folder):
        mine = [s for s in specs if s["epic"] == f"E{n}"]
        head = re.search(rf"^# E{n}:?[ \t]+(\S.*?)[ \t]*$", C.read(o.epic_path(folder, n)), re.M)
        epics.append({"id": f"E{n}", "name": head.group(1) if head else (mine[0]["title"] if mine else ""),
                      "status": rollup(s["status"] for s in mine),
                      "specs": [s["id"] for s in mine]})
    for e in epics:
        word, why, step = epic_state(o, folder, int(e["id"][1:]), e["status"], milestones, tasks)
        specs_ = e.pop("specs")
        was = old_e.get(e["id"])
        same = was is not None and was.get("status") == word and was.get("step", "") == step
        e.update(status=word, reason=why, step=step, changed=was.get("changed", "") if same else now(),
                 decider="you", specs=specs_)
    sprints = []
    for c in sorted({int(m["sprint"][1:]) for m in milestones if m["sprint"]}):
        inside = [m["status"] for m in milestones if m["sprint"] == f"S{c}"]
        sprints.append({"id": f"S{c}", "status": rollup(inside),
                        "done": sum(1 for w in inside if w in CLOSED), "total": len(inside)})
    out = {"release": release, "format": fmt,
           "updated": now(), "statuses": list(STORED),
           "sprints": sprints, "epics": epics, "specs": specs, "milestones": milestones, "tasks": tasks}
    kept = C.load("lib/decisions").kept_entries(folder, decision_entries(folder))
    if kept:
        out["decisions"] = kept
    return out


def decision_entries(folder):
    """{"D<n>": entry} of the key "decisions" of the stored file; {} when there is none."""
    got = (load(folder) or {}).get("decisions")
    return got if isinstance(got, dict) else {}


def set_decision(folder, ident, **fields):
    """The entry of decision ident in the key "decisions" with fields set (None removes a field;
    an entry left empty is removed), the entries in the order of the numbers; then status.json
    written. The caller writes the page data (write_page_data). Returns the path
    of status.json."""
    data = load(folder)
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


def epic_state(o, folder, n, counted, milestones, tasks):
    """(status, reason, step) of epic n, from its file (spec 22, module 1.6.2; D43, D44):
    - no row in its Ownership table (the stub of the next epic): to-do, with or without "starts:";
    - with a "starts:" value (the go ran) the status counted from its specs: to-do counts as in
      progress with the step "run starts", in progress has the step "build", blocked has the
      reason of its first blocked milestone (else task), done and archived stay;
    - else a row with no Spec cell (the specs are being written): in progress, step "specs";
    - else (the specs are ready) blocked with DELEGATE_REASON, or in progress with the step
      "specs" when the file has the line "go: given" (the go given in advance)."""
    text = C.read(o.epic_path(folder, n))
    rows, _ = o.read_table(text)
    if not rows:
        return STATUSES[0], "", ""
    if o.SPRINT_VALUE_RE.match(o.epic_starts(folder).get(n) or ""):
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
    """Write status.json when anything but the time changed, and status.data.js, the same data
    with "root", the release folder on this machine (a render, git-ignored)."""
    p = path(folder)
    old = load(folder)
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
    """status.data.js, the data of the page status/index.html: the stored file plus "root" and
    "shortName" (short_name), the two not stored; also dashboard.data.js and dashboard.json,
    which lib/queue.py write_data writes through lib/dashboard.py, so they are written with
    status.data.js in every step."""
    data = stored(data or load(folder))
    page = {k: v for k, v in data.items() if k == "release"}
    page["shortName"] = short_name(folder, data.get("release", ""))
    page.update({k: v for k, v in data.items() if k in ("format", "updated")})
    page.update(root=str(folder), **{k: v for k, v in data.items() if k not in page})
    write_json(folder / SCRIPT, f"window.STATUS_DATA = {json.dumps(page, indent=2, ensure_ascii=False)};\n")
    C.load("lib/queue").write_data(folder)


def in_build(data):
    """The ids of the milestones in build: launched, and in progress or blocked (D59). The builder
    ticks the boxes of their task files on its branch, so no script writes the "status:" line of
    those files in the main checkout: an uncommitted change there would make git refuse the merge
    of the branch. sprints/mark.py merge (done) and stop (archived) end the build, and the chain
    of that verb writes the lines."""
    return {m["id"] for m in data.get("milestones", [])
            if m.get("launched") and m.get("status") in ("in progress", "blocked")}


def mirror(folder, data):
    """The "status:" front matter line of every task, spec and epic file, from data. A task file
    of a milestone in build (in_build) is left out: its line is written at the merge or at a stop
    with a decision (archived). A plain stop leaves the milestone blocked, still in build, and
    writes no task line."""
    o = own()
    data = stored(data)
    skip = in_build(data)
    want = [(folder / t["file"], t["status"]) for t in data["tasks"] if t["file"] and t["milestone"] not in skip]
    want += [(folder / s["path"], s["status"]) for s in data["specs"]]
    want += [(o.epic_path(folder, int(e["id"][1:])), e["status"]) for e in data["epics"]]
    for p, word in want:
        if p.is_file():
            text = C.read(p)
            if o.front_matter(text).get("status") != word:
                p.write_text(o.set_front(text, "status", word, first=True), encoding="utf-8")


def differences(folder):
    """[(file, its status line, the stored status)] of each front matter line that differs from
    status.json: a status edited by hand. A task file of a milestone in build (in_build) is left
    out: mirror does not write its line until the merge or a stop with a decision (archived); a
    plain stop leaves the milestone blocked, still in build, and writes no task line."""
    o = own()
    data = stored(load(folder) or {})
    skip = in_build(data)
    want = [(folder / t["file"], t["status"]) for t in data.get("tasks", [])
            if t["file"] and t.get("milestone") not in skip]
    want += [(folder / s["path"], s["status"]) for s in data.get("specs", [])]
    want += [(o.epic_path(folder, int(e["id"][1:])), e["status"]) for e in data.get("epics", [])]
    out = []
    for p, word in want:
        have = o.front_matter(C.read(p)).get("status") if p.is_file() else None
        if p.is_file() and have != word:
            out.append((p, have, word))
    return out


def sync(folder, release, stored=None):
    """Rebuild and write the file and the mirrors; the last step of lib/grid.py refresh."""
    data = build(folder, release, stored)
    save(folder, data)
    mirror(folder, data)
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
    return {e["id"] for e in (load(folder) or {}).get("epics", []) if e["status"] == "done"}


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
    written: every change under the release folder goes into the merge commit sha (lib/common.py
    amend_merge). Then the id of the amended commit is written to the milestone's "commit" in
    status.json and the page data, and one line names it: that one change stays uncommitted, and
    the next plan commit takes it. When the step cannot amend (sha is not HEAD, not a merge
    commit, pushed already, in another repository than the release folder, or the amend failed)
    it prints one line with the case and makes the plan commit of the sync (sync_commit) with
    message, as before D71. Returns True when a commit was made or amended."""
    (folder / PENDING).unlink(missing_ok=True)
    new, case = C.amend_merge(root, folder, sha)
    if new == "":
        return False
    if new is None:
        print(f"merge commit not amended: {case}; one plan commit instead")
        return sync_commit(root, folder, message)
    short = new[:len(sha)]
    data = load(folder)
    for m in data["milestones"]:
        if m["id"] == key:
            m["commit"] = short
    write_json(path(folder), dump(data))
    write_page_data(folder, data)
    print(f"merge commit amended: {short} holds the plan changes (was {sha}); status/data/status.json "
          "names it and stays uncommitted: the next plan commit takes it")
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
    """Remove one stored milestone or task entry that no spec has. Returns its kind, or None
    when the file has no such entry. Dies when a spec still has the milestone or task."""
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
    data = load(folder)
    for kind in ("milestones", "tasks"):
        left = [e for e in data[kind] if e["id"] != ident]
        if len(left) != len(data[kind]):
            data[kind] = left
            write_json(path(folder), dump(data))
            return kind[:-1]
    return None


def find(data, ident):
    """("milestone" | "task" | "spec" | "epic", entry) of an id, or (None, None)."""
    for kind in ("milestones", "tasks", "specs", "epics"):
        for e in data[kind]:
            if e["id"] == ident:
                return kind[:-1], e
    return None, None


def set_step(folder, release, ident, step):
    """Set the step of milestone ident, which is in progress (sprints/mark.py step, D44), with a
    new "changed" time, then write status.json and the page data (sprints/swimlanes.py write). The
    caller holds the lock. Returns (entry, True), or (entry, False) when the milestone has that
    step already (nothing is written). Dies, before anything is written, on a word that is not one
    of MILESTONE_STEPS, an id that is no milestone, and a milestone that is not in progress."""
    if step not in MILESTONE_STEPS:
        C.die(f"bad step '{step}': one of {', '.join(MILESTONE_STEPS)}; nothing written")
    data = build(folder, release)
    kind, e = find(data, ident)
    if kind != "milestone":
        C.die(f"no milestone has the id {ident}; nothing written")
    if e["status"] != "in progress":
        C.die(f"{ident}: {e['status']}, not in progress: a step is set only on a milestone in progress; "
              "nothing written")
    if e.get("step") == step:
        return e, False
    e.update(step=step, changed=now())
    write_json(path(folder), dump(data))
    C.load("sprints/swimlanes").write(folder, release, quiet=True)
    return e, True


def set_status(folder, release, ident, status, reason="", commit="", locked=False, boxes_in=None,
               launched=False):
    """Set one milestone or task and run the chain. launched (sprints/mark.py launch): the
    milestone's "launched" becomes true, and stays true. Returns (kind, entry, the word stored),
    the word None when nothing changed (then nothing is written). Dies on an unknown id, a spec or
    an epic, a word that is not one of the five, a missing reason, a task set to done with an
    open box that is not an "Owner:" line, a milestone set to done without a commit hash or with
    a task that is not finished."""
    if status not in STATUSES:
        C.die(f"bad status '{status}': one of {', '.join(STATUSES)}")
    data = build(folder, release)
    kind, e = find(data, ident)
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
    mine = [t for t in data["tasks"] if t["milestone"] == (ident if kind == "milestone" else e["milestone"])]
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
    e.update(new, changed=now())
    if kind == "milestone":  # the step (D44): build from a launch or a resume, "" when not in progress
        keep_step = e.get("step") if was == status else ""
        e["step"] = (keep_step or MILESTONE_STEPS[0]) if status == "in progress" else ""
    if kind == "task":
        e["ownerCheck"] = status == "blocked" and reason == OWNER_REASON
        m = find(data, e["milestone"])[1] if e["milestone"] else None
        mine_words = [t["status"] for t in mine]
        if m and m["status"] not in CLOSED and any(w not in (STATUSES[0], "archived") for w in mine_words):
            word = rollup(mine_words)
            word = "in progress" if word in CLOSED else word
            why = next((t["reason"] for t in mine if t["status"] == "blocked"), "") if word == "blocked" else ""
            if (m["status"], m["reason"]) != (word, why):
                step = (m.get("step") if m["status"] == word else "") or MILESTONE_STEPS[0]
                m.update(status=word, reason=why, changed=now(), step=step if word == "in progress" else "")
    write_json(path(folder), dump(data))
    C.load("lib/grid").refresh(folder, release, quiet=True, locked=locked)
    C.load("sprints/swimlanes").write(folder, release, quiet=True)
    return kind, e, status
