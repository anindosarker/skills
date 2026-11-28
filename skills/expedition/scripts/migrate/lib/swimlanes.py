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
dashboard page. Cut from this copy since 63e9b2a: the swimlane data of a release without the status
file (build, reasons), which no migration reaches. Library, no CLI.
"""
import importlib.util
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


die = C.die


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
    """The page data of a release with the status file (refresh_board); the migrations call it
    only after they wrote status/data/status.json. The swimlane data of a release without that
    file, built from the grid file in skill commit 63e9b2a, is cut from this copy: no migration
    reaches it."""
    if not C.load("lib/status").active(folder):
        die(f"{C.load('lib/status').path(folder)} missing: the migrations write the page data only after the status file")
    page = refresh_board(folder)
    if not quiet:
        print(folder / C.load("lib/status").SCRIPT)
        if page:
            print(folder / "status" / "index.html")
    return None
