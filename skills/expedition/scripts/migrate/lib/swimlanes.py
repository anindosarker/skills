#!/usr/bin/env python3
"""Frozen copy for the migrations (D31): this file is scripts/sprints/swimlanes.py as of skill commit 63e9b2a, the
last commit whose kept scripts read formats 1.0, 2.0 and 2.1. Only scripts/migrate/*/format.py
load it, through scripts/migrate/lib/common.py; no kept script does. Do not change it for
format 2.2: scripts/sprints/swimlanes.py is the code of that format.

The page and its data, as the migrations write them (write). A release with
status/data/status.json: status.data.js and the other page data from the status file (lib/status.py
write_page_data); for format 2.2 also the dashboard page, board/dashboard.html as
status/index.html and status/src/ with the files of board/src/ (install_dashboard). Below format
2.2 no page is written: the release is moved on to format 2.2, whose migration installs the
dashboard page. A release without the status file gets the swimlane data, status/data/sprints.json
and sprints.data.js, from its grid file status/sprints.md. Library, no CLI.
"""
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path


def _common():
    name = "expedition_migrate_lib_common"
    if name not in sys.modules:
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / "common.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


C = _common()

NUM = r"\d{2}(?:\.\d+)?"
PLAN_ROW_RE = re.compile(r"^\|\s*(" + NUM + r")\s*\|\s*\[(.+?)\]\((.+?)\)\s*\|\s*(E\d+)?\s*\|\s*(.+?)\s*\|\s*$", re.M)
GRID_LABEL_RE = re.compile(r"^(E\d+)\s+(" + NUM + r")\s+(.+)$")


die = C.die


def load_ownership():
    return C.load("lib/ownership")


STATUS = {"[ ]": "running", "[~]": "waiting", "[!]": "stopped", "[x]": "done"}


def status_of(marker):
    return STATUS.get(marker, "planned")


def reasons(folder, release, own, rows):
    """{milestone name: short reason} of the waiting and stopped rows [(name, cell)], read as
    status/progress.py reads the trackers."""
    want = [(n, c) for n, c in rows if status_of(c) in ("waiting", "stopped")]
    if not want:
        return {}
    pg = C.load("status/progress")
    root = next((p.parent for p in folder.parents if p.name == ".ai"), None)
    blocks = own.new_collect(folder, folder / f"{release}-plan.md")["blocks"]
    trackers = {b["name"]: b["tracker"] for bl in blocks.values() for b in bl}
    wts = pg.worktrees(root) if root else []
    out = {}
    for name, cell in want:
        path = trackers.get(name)
        status = pg.tracker_state(own, path.relative_to(root), wts) if path and root else None
        kind, reason, _ = pg.effective(cell, status)
        text = pg.reason_of(own, kind, reason, path)
        if not text and status and status[0] == "stopped":
            text = status[1]
        out[name] = "" if text in (None, "waits") else text.removeprefix("waits on the ")
    return out


def build(folder, release, own):
    """The swimlane data dict of a release folder."""
    sprints_path = folder / own.SPRINTS_MD
    if not sprints_path.is_file():
        die(f"{sprints_path.relative_to(folder)} missing: run {C.old_cmd('sprints/refresh.py')}")
    sprints_md = own.read(sprints_path)
    plan = folder / f"{release}-plan.md"
    plan_md = own.read(plan) if plan.is_file() else ""
    updated = re.search(r"^Updated: (.+)$", sprints_md, re.M)

    specs = {m.group(1): {"title": m.group(2), "spec": m.group(3), "outcome": m.group(5)}
             for m in PLAN_ROW_RE.finditer(plan_md)}
    comp = own.compute(folder)
    if comp["errors"]:
        for e in comp["errors"]:
            print(f"error: {e}", file=sys.stderr)
        die(f"the milestones do not schedule: fix the specs ({C.old_cmd('sprints/check.py')} names the error)")
    owners = {m["name"]: m for m in comp["milestones"]}
    paths = {f"E{e}": names for e, names in sorted(comp["paths"].items())}
    union = [n for names in paths.values() for n in names]

    head, grid = own.table_rows(sprints_md, "Milestone")
    if head is None:
        die("status/sprints.md has no grid whose header starts \"| Milestone\"")
    milestones = []
    for row in grid:
        if not row or not row[0]:
            continue
        label, cells = row[0], row[1:]
        col = next((i for i, c in enumerate(cells) if c), None)
        if col is None:
            continue
        m = GRID_LABEL_RE.match(label)
        if not m:
            continue
        epic, number, name = m.groups()
        o = owners.get(name, {})
        spec = specs.get(number, {}) if number else {}
        milestones.append({
            "id": name,
            "name": name,
            "epic": epic,
            "number": number,
            "sprint": col,
            "status": status_of(cells[col]),
            "marker": cells[col],
            "depends": o.get("deps", []),
            "files": o.get("files", []),
            "specTitle": spec.get("title"),
            "specPath": spec.get("spec"),
            "outcome": spec.get("outcome"),
            "critical": name in paths.get(epic, []),
            "specAbs": str(folder / spec["spec"]) if spec.get("spec") else None,
        })
    why = reasons(folder, release, own, [(ms["name"], ms["marker"]) for ms in milestones])
    for ms in milestones:
        ms["reason"] = why.get(ms["name"], "")
    epics = []
    for ms in milestones:
        if ms["epic"] not in epics:
            epics.append(ms["epic"])
    epics.sort(key=lambda e: int(e[1:]))
    repo = next((p.parent for p in folder.parents if p.name == ".ai"), None)
    return {
        "release": release,
        "repoRoot": str(repo) if repo else None,
        "updated": updated.group(1) if updated else None,
        "source": str(folder),
        "sprints": head[1:],
        "epics": epics,
        "milestones": milestones,
        "criticalPaths": paths,
        "criticalPath": union,
    }


DASHBOARD = C.BOARD / "dashboard.html"
DASHBOARD_SRC = C.BOARD / "src"
# The release format from which status/index.html is the dashboard page: format 2.2 holds the
# status words and the data (dashboard.data.js) that the page reads (D15).
DASHBOARD_FORMAT = (2, 2)


def dashboard_release(folder):
    """True for a release of format 2.2 or higher: its page is the dashboard page."""
    st = C.load("lib/status")
    return st.version(st.release_format(folder)) >= DASHBOARD_FORMAT


def install_dashboard(folder):
    """status/index.html from board/dashboard.html and status/src/ with the files of board/src/,
    each copied when it is missing or differs; a file in status/src/ that board/src/ does not hold
    is removed. Checks each copy after it. Returns the paths written."""
    src = sorted(p for p in DASHBOARD_SRC.glob("*") if p.is_file()) if DASHBOARD_SRC.is_dir() else []
    if not DASHBOARD.is_file() or not src:
        die(f"template missing: {DASHBOARD} or the files of {DASHBOARD_SRC}; restore board/ of the skill from git")
    out = folder / "status" / "src"
    out.mkdir(parents=True, exist_ok=True)
    want = [(DASHBOARD, folder / "status" / "index.html")] + [(p, out / p.name) for p in src]
    written = []
    for tpl, dst in want:
        if not dst.is_file() or dst.read_bytes() != tpl.read_bytes():
            shutil.copyfile(tpl, dst)
            if dst.read_bytes() != tpl.read_bytes():
                die(f"{dst} differs from {tpl} after the copy: check the disk and run {C.old_cmd('sprints/refresh.py')} again")
            written.append(dst)
    names = {p.name for p in src}
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name not in names:
            p.unlink()
    return written


def refresh_board(folder):
    """A release with status/data/status.json: its data, status.data.js (and the queue or the
    dashboard data, lib/status.py write_page_data), is written from the status file, and the
    swimlane data files of the earlier page are removed. Format 2.2: the dashboard page
    (install_dashboard), and a left-over queue.data.js is removed. Below 2.2 no page is written.
    Returns True when the page was written."""
    st = C.load("lib/status")
    st.write_page_data(folder)
    for old in ("sprints.json", "sprints.data.js"):
        (folder / "status" / "data" / old).unlink(missing_ok=True)
    if dashboard_release(folder):
        (folder / C.load("lib/queue").DATA).unlink(missing_ok=True)
        return folder / "status" / "index.html" in install_dashboard(folder)
    return False


def write(folder, release, quiet=False):
    if C.load("lib/status").active(folder):
        page = refresh_board(folder)
        if not quiet:
            print(folder / C.load("lib/status").SCRIPT)
            if page:
                print(folder / "status" / "index.html")
        return None
    own = load_ownership()
    data = build(folder, release, own)
    out = folder / "status" / "data"
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    (out / "sprints.json").write_text(text + "\n", encoding="utf-8")
    (out / "sprints.data.js").write_text(f"window.SPRINT_DATA = {text};\n", encoding="utf-8")
    page = False  # below format 2.2 no page is written (refresh_board)
    if not quiet:
        print(out / "sprints.data.js")
        if page:
            print(folder / "status" / "index.html")
        print(f"{len(data['milestones'])} milestones, {len(data['epics'])} lanes, "
              f"{len(data['sprints'])} sprints, {len(data['criticalPaths'])} epic paths")
    return data
