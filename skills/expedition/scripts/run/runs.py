#!/usr/bin/env python3
"""The Workflow run id of each milestone, recorded at launch so a later session finds it.

Usage: python3 -I run/runs.py <release> set <milestone> <run id> [--owner X] [--root PATH]
       python3 -I run/runs.py <release> get <milestone> [--owner X] [--root PATH]
       python3 -I run/runs.py <release> list [--owner X] [--root PATH]

<milestone> is the tracker file name without "-tracker.md", as for sprints/mark.py. The record
is the run file status/data/runs.json (D82), in the release folder of the status file: the one
folder every script writes in (lib/common.py find_folder: the main checkout's copy, also when
called from a milestone worktree that holds a copy of the plan folder). It is git-ignored with
the rest of status/data, so it is never committed, never conflicts with the builder's tracker
writes in the milestone worktree, and stays on disk across sessions. One entry per milestone:
{"run": <id>, "session": <the calling session's $CLAUDE_CODE_SESSION_ID or "">, "at": <time>},
beside the live state of a build that lib/status.py writes there (launched, status, reason,
step, changed, commit, tasks). set changes run, session and at and keeps every other value of
the entry, so the newest id wins (a relaunch, or a fresh run after a dead session). A run that
covers several milestones is set once per milestone. set takes the release's .ids.lock lock and
writes through lib/status.py write_runs (a temporary file, then a rename).

set prints one line. get prints the run id, or "none". list prints one line per milestone with a
run id: milestone, run id, session, time (an entry lib/status.py wrote with no run id, a
milestone launched before set or merged with no run recorded, is left out). A milestone with no
tracker of that name is refused with one line, exit 1. Reads fail soft: a missing or unreadable
runs.json reads as empty.
"""
import argparse
import datetime
import fcntl
import importlib.util
import os
import re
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
ST = C.load("lib/status")
RUNS_JSON = ST.RUNS
RUN_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def folder_of(release, owner=None, root=None):
    """(root, release folder): the folder of the status file and of the run file
    (lib/common.py find_folder, the one function for both)."""
    return C.find_folder(release, owner, root)


def read(folder):
    """The record as a dict, {} when missing or unreadable (lib/status.py read_runs)."""
    return ST.read_runs(folder)


def run_of(folder, key):
    """The recorded run id of a milestone, or None."""
    e = read(folder).get(key)
    return e.get("run") if isinstance(e, dict) and e.get("run") else None


def write(folder, key, run_id):
    """Set run, session and at of the entry of key, under the lock; the other values of the entry
    stay."""
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        d = read(folder)
        d[key] = dict(ST.run_entry(d, key), run=run_id, session=os.environ.get("CLAUDE_CODE_SESSION_ID", ""),
                      at=datetime.datetime.now().isoformat(timespec="seconds"))
        ST.write_runs(folder, d)


def main():
    ap = argparse.ArgumentParser(
        usage="run/runs.py <release> set <milestone> <run id> | get <milestone> | list [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("action", choices=["set", "get", "list"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    want = {"set": 2, "get": 1, "list": 0}[a.action]
    if len(a.args) != want:
        ap.error(f"{a.action} takes {want} argument(s)")
    _, folder = folder_of(a.release, a.owner, a.root)
    if a.action == "list":
        for key, e in sorted(read(folder).items()):
            if isinstance(e, dict) and e.get("run"):
                print(f"{key}\t{e.get('run', '')}\t{e.get('session', '') or '-'}\t{e.get('at', '')}")
        return
    key = Path(a.args[0]).name.removesuffix(".md").removesuffix("-tracker")
    if not (folder / C.TRACKERS_DIR / f"{key}-tracker.md").is_file():
        C.die(f"no milestone has the tracker {C.TRACKERS_DIR}/{key}-tracker.md")
    if a.action == "get":
        print(run_of(folder, key) or "none")
        return
    run_id = a.args[1]
    if not RUN_ID_RE.match(run_id):
        C.die(f"bad run id '{run_id}', expected like wf_00f59832-63b")
    old = run_of(folder, key)
    write(folder, key, run_id)
    print(f"{key}: run {run_id}" + (f" (was {old})" if old and old != run_id else ""))


if __name__ == "__main__":
    main()
