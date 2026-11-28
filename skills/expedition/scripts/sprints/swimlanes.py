#!/usr/bin/env python3
"""Keep the dashboard page of a release and its data current (D15): status/index.html from
board/dashboard.html and status/src/ with the files of board/src/, each copied when it is missing
or differs (install_dashboard), and the page data from status/data/status.json (lib/status.py
write_page_data: status.data.js, and dashboard.data.js and dashboard.json through lib/queue.py and
lib/dashboard.py). Data files of an earlier page that are left over (sprints.json,
sprints.data.js, queue.data.js) are removed. Reads no grid file.

Usage: python3 -I sprints/swimlanes.py <release> [--owner X] [--root PATH]

The page and its data are renders, ignored by git (plan/new_release.py adds the .gitignore
lines), never committed. Writes nothing else. sprints/refresh.py runs it last, after the grid
chain.
"""
import argparse
import importlib.util
import re
import shutil
import sys
from pathlib import Path


def _common():
    name = "expedition_lib_common"
    if name not in sys.modules:
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent.parent / "lib" / "common.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


C = _common()

NUM = r"\d{2}(?:\.\d+)?"
# A row of the Deliverables table of <release>-plan.md (lib/status.py build reads the scope).
PLAN_ROW_RE = re.compile(r"^\|\s*(" + NUM + r")\s*\|\s*\[(.+?)\]\((.+?)\)\s*\|\s*(E\d+)?\s*\|\s*(.+?)\s*\|\s*$", re.M)
DASHBOARD = C.BOARD / "dashboard.html"
DASHBOARD_SRC = C.BOARD / "src"
LEFT_OVER = ("sprints.json", "sprints.data.js")  # the data files of an earlier page, in status/data/


die = C.die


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
                die(f"{dst} differs from {tpl} after the copy: check the disk and run sprints/refresh.py again")
            written.append(dst)
    names = {p.name for p in src}
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name not in names:
            p.unlink()
    return written


def refresh_board(folder):
    """The page data from the status file (lib/status.py write_page_data), the data files of an
    earlier page removed, and the dashboard page (install_dashboard). Returns True when the page
    was written."""
    st = C.load("lib/status")
    st.write_page_data(folder)
    for old in LEFT_OVER:
        (folder / "status" / "data" / old).unlink(missing_ok=True)
    (folder / C.load("lib/queue").DATA).unlink(missing_ok=True)
    return folder / "status" / "index.html" in install_dashboard(folder)


def write(folder, release, quiet=False):
    page = refresh_board(folder)
    if not quiet:
        print(folder / C.load("lib/status").SCRIPT)
        if page:
            print(folder / "status" / "index.html")


def main():
    ap = argparse.ArgumentParser(usage="sprints/swimlanes.py <release> [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    _, folder = C.find_folder(a.release, a.owner, a.root)
    write(folder, a.release)


if __name__ == "__main__":
    main()
