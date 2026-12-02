#!/usr/bin/env python3
"""The only writer of the run marks: set one milestone's run status in status/data/status.json,
then run the refresh chain, as one command per event (lib/status.py set_status).

Usage: python3 -I sprints/mark.py <release> <milestone> launch|wait|resume|merge|stop [--reason "<text>"] [--commit <sha>] [--owner X] [--root PATH]
       python3 -I sprints/mark.py <release> <milestone> step build|checks|review|merge [--owner X] [--root PATH]

<milestone> is the milestone's tracker file name without "-tracker.md", for example
47-comparison-page for run/trackers/47-comparison-page-tracker.md (a path or the full file name
is accepted too). The runner and the workflow know it: the tracker path is in the MILESTONES
entry and in every prompt.

The verb sets the milestone's status (mark_status below): wait and stop need --reason "<text>",
merge needs --commit <sha>. Under the .ids.lock lock: the status file, the Sprint column of every
unfinished epic's table and the decision files follow it (lib/grid.py refresh), and the page data
is written (sprints/swimlanes.py). Prints one line. launch first runs the sync of the release
folder when it has uncommitted changes and the milestone is not yet in progress (D38), and then
prints the line of status/sync.py too. The launch and the merge are the two sync points of a run
(D59): the go of an epic, the lead and the runner make no sync before a launch, so the launch
commits their files, and the runner runs it before it creates the branch of the milestone.

A milestone with no tracker of that name is refused with one line, exit 1. A repeat call (the
milestone already has the status) changes nothing, prints one line and exits 0.

step stores the step of a milestone that is in progress (D44): "step": "<word>" and a new
"changed" time in its entry of status/data/status.json, then the page data is written
(lib/status.py set_step). The words are build, checks, review and merge. launch sets build, and
resume does when it gives in progress; merge, wait and stop clear it. step on a milestone that is
not in progress, or with another word, is refused with one line and writes nothing. A repeat of
the same step changes nothing. step makes no commit and prints one line.
"""
import argparse
import contextlib
import fcntl
import importlib.util
import io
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


def milestone_of(own, folder, release, key):
    """(spec number, milestone name, tracker path) of the milestone whose tracker file is
    <key>-tracker.md, or None."""
    blocks = own.new_collect(folder, folder / f"{release}-plan.md")["blocks"]
    for num, bl in blocks.items():
        for b in bl:
            if b["tracker"].name == f"{key}-tracker.md":
                return num, b["name"], b["tracker"]
    return None


def mark_status(a, st, root, folder, key, num, name):
    """The verb is a status of the status file (lib/status.py). launch: in progress, and
    "launched": true in the milestone's entry, which no later verb changes. resume, on a blocked
    milestone only: in progress when it was launched before (its "launched" value,
    lib/ownership.py launched_keys), to-do when it never was. merge: done, with --commit (a commit
    hash), refused while a task of the milestone is not done, archived or waiting for the owner's
    look. wait and stop: blocked, with --reason; a stop whose reason starts with a decision id
    ("D15 ...") is archived. It writes the one release folder the scripts keep their lock in,
    also when run from a milestone worktree that holds a copy of the plan folder. No plan script
    commits by itself (D38), so launch first runs the sync (lib/status.py sync_commit) when the
    release folder has uncommitted changes: the plan a builder reads from git (a milestone just
    added with plan/milestone.py add, its task files, the files of the go of an epic, D59) is in
    git before the launch; with a clean folder, or a milestone already in progress (a repeat
    call), it makes no commit, and a failed sync stops the launch before any status changes. The
    status change of launch, wait, resume and stop makes no commit (D22): the next launch or
    merge commits it; merge, and a verb that makes an epic done, end with the sync (lib/status.py
    finish): one commit of every change under the release folder, with the message of the verb."""
    word = {"launch": "in progress", "merge": "done"}.get(a.action, "blocked")
    if a.action == "resume":
        now = st.entries(folder)[0].get(key, {}).get("status", "to-do")
        if now != "blocked":
            C.die(f"{key}: {now}, not blocked: nothing to resume")
        word = "in progress" if C.load("lib/grid").resume_mark(folder, key) == "[ ]" else "to-do"
    if a.action == "stop" and re.match(r"^D\d+\b", a.reason.strip()):
        word = "archived"
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # A repeat launch (already in progress) changes nothing and makes no commit: one line.
        stored_now = st.entries(folder)[0].get(key, {})
        repeat = stored_now.get("status") == "in progress" and stored_now.get("launched")
        synced = a.action == "launch" and not repeat and st.sync_commit(
            root, folder, f"docs(plan): {a.release} sync before {key} launch",
            why=f"{key}: launch stopped, no status changed: the sync of the release folder failed: {{}}; "
                "fix the git error, then run the launch again")
        if synced:
            print(st.synced_line(root, folder))
        done_before = st.done_epics(folder)
        with contextlib.redirect_stdout(io.StringIO()):
            _, e, stored = st.set_status(folder, a.release, key, word, a.reason, a.commit, locked=True,
                                         launched=a.action == "launch")
        if stored is None:
            print(f"{key}: already {e['status']}, nothing changed")
            return
        made = st.finish(root, folder, f"docs(plan): {a.release} {key} {a.action}",
                         sync=a.action == "merge", done_before=done_before)
        fcntl.flock(lock, fcntl.LOCK_UN)
    # The line says committed only when a commit was made: launch, wait, resume and stop make
    # none, and their line is the same line without "; committed".
    print(f"{key}: {stored} ({num} {name})" + ("; committed" if made else ""))


def mark_step(a, st, folder, key, num, name):
    """The verb step (lib/status.py set_step), under the .ids.lock lock: no commit, one line."""
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with contextlib.redirect_stdout(io.StringIO()):
            _, changed = st.set_step(folder, a.release, key, a.word)
        fcntl.flock(lock, fcntl.LOCK_UN)
    print(f"{key}: step {a.word} ({num} {name})" if changed else f"{key}: already step {a.word}, nothing changed")


def main():
    ap = argparse.ArgumentParser(
        usage="sprints/mark.py <release> <milestone> launch|wait|resume|merge|stop [--reason \"<text>\"] "
              "[--commit <sha>] [--owner X] [--root PATH] | <release> <milestone> step build|checks|review|merge")
    ap.add_argument("release")
    ap.add_argument("milestone")
    ap.add_argument("action", choices=C.load("lib/grid").ACTIONS + ["step"])
    ap.add_argument("word", nargs="?", help="step: build, checks, review or merge")
    ap.add_argument("--reason", default="", help="wait, stop: a few words")
    ap.add_argument("--commit", default="", help="merge: the merge commit")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    steps = C.load("lib/status").MILESTONE_STEPS
    if a.action == "step" and a.word not in steps:
        C.die(f"step needs one of {', '.join(steps)}; got '{a.word or ''}'; nothing written")
    if a.action != "step" and a.word is not None:
        C.die(f"{a.action} takes no word after it (only step does); nothing written")
    if a.action == "step" and (a.reason or a.commit):
        C.die("step takes no --reason and no --commit; nothing written")
    key = Path(a.milestone).name.removesuffix(".md").removesuffix("-tracker")
    root, folder = C.find_folder(a.release, a.owner, a.root)
    hit = milestone_of(C.load("lib/ownership"), folder, a.release, key)
    if hit is None:
        C.die(f"no milestone has the tracker {C.TRACKERS_DIR}/{key}-tracker.md")
    num, name, _ = hit
    if a.action == "step":
        mark_step(a, C.load("lib/status"), folder, key, num, name)
        return
    mark_status(a, C.load("lib/status"), root, folder, key, num, name)


if __name__ == "__main__":
    main()
