#!/usr/bin/env python3
"""The one command after a change to the specs, the epics or the grid: the chain of lib/grid.py
refresh(), then the page, in this order:

1. the placement, stored in status/data/status.json (lib/status.py),
2. the Sprint column of every unfinished epic's table (sprints/sync_epic_sprints.py),
3. the status rule on every decision file (lib/decisions.py sync_files),
4. the page data and the dashboard page (sprints/swimlanes.py).

Usage: python3 -I sprints/refresh.py <release> [--owner X] [--root PATH]

Runs under the .ids.lock lock, so it never interleaves with sprints/mark.py. Prints what each
step prints. Commits nothing (D38): the next sync (status/sync.py, the sync of a launch or a
merge, D59) commits the epic files, decisions.md, decisions/, queue.md and queue/ the chain
changed.
"""
import argparse
import fcntl
import importlib.util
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


def main():
    ap = argparse.ArgumentParser(usage="sprints/refresh.py <release> [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    _, folder = C.find_folder(a.release, a.owner, a.root)
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        C.load("lib/grid").refresh(folder, a.release, locked=True)
        C.load("sprints/swimlanes").write(folder, a.release)
        fcntl.flock(lock, fcntl.LOCK_UN)


if __name__ == "__main__":
    main()
