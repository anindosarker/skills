#!/usr/bin/env python3
"""The only writer of the run marks: set one milestone's run status, then run the refresh chain,
as one command per event (lib/status.py set_status). While a milestone is in build, from its
launch to its merge, its status, step and the statuses of its tasks are in the run file
status/data/runs.json, which git ignores, and status/data/status.json does not change (D82).

Usage: python3 -I sprints/mark.py <release> <milestone> launch|wait|resume|merge|stop [--reason "<text>"] [--commit <sha>] [--worktree PATH]... [--owner X] [--root PATH]
       python3 -I sprints/mark.py <release> <milestone> step build|checks|review|merge [--owner X] [--root PATH]

<milestone> is the milestone's tracker file name without "-tracker.md", for example
47-comparison-page for run/trackers/47-comparison-page-tracker.md (a path or the full file name
is accepted too). The runner and the workflow know it: the tracker path is in the MILESTONES
entry and in every prompt.

The verb sets the milestone's status (mark_status below): wait and stop need --reason "<text>",
merge needs --commit <sha>. Where each value is written (lib/status.py set_status, D82):
- launch: "launched": true, "status": "in progress", the step build and "changed" in the entry of
  the milestone in the run file.
- wait, resume and stop with a reason that does not start with a decision id, on a milestone in
  build: the status and the reason in the entry. On a milestone that is not launched (a wait
  before a launch, a hold): the status file, as before D82.
- stop with a reason that starts with a decision id ("D5 replaces it"): archived in the status
  file, with the statuses its tasks had in the entry; the entry keeps no status.
- merge: done in the status file, with the statuses of the tasks from the entry and the
  roll-ups; the entry loses its status, step and tasks and gets the merge commit in "commit".
Under the .ids.lock lock: the Sprint column of every unfinished epic's table and the decision
files follow it (lib/grid.py refresh), and the page data is written from the live view
(sprints/swimlanes.py). Prints one line. The launch and the merge are the two plan commits of a
run (D59, D71):
- launch first runs the sync of the release folder when the milestone is not yet in progress and
  a file its builder reads differs from HEAD or is not in git (builder_files: the spec, the task
  files, the tracker, process.md), and then prints the line of status/sync.py too. Other changes
  (a recorded decision, the release plan, queue items) stay uncommitted until the next go or
  merge. The runner runs the launch before it creates the branch of the milestone.
- merge, run after the merge commit and before the push, puts every change under the release
  folder into the merge commit (git commit --amend, lib/common.py amend_merge), writes the id of
  the amended commit to the entry of the run file, and prints one line with it: nothing under the
  release folder stays open. When the merge commit is not HEAD, not a merge, pushed already or in
  another repository than the release folder, or the amend fails, it prints one line with the
  case and makes one plan commit. A merge of a milestone that is done already prints
  "<milestone>: already done, nothing changed" and makes no commit.
- merge --worktree <path> (D82, once for each worktree of the milestone: a milestone built in file
  sets has one for each set) first takes the open changes of the plan files of the milestone (its
  tracker and the task files of its block) from that worktree into the release folder of the main
  checkout: the change, not the file (git diff HEAD there, git apply here), so a change of the same
  file in the main checkout stays. An agent that changed no code leaves its ticked boxes and its
  tracker lines open in its worktree, and so the merge commit takes them. It prints
  "took <n> open plan file(s) of <path>", and for a change that does not apply
  "not taken: <file>: the change of <path> does not apply in the main checkout" (that file stays
  open there). The patch is made with fixed options (no color, no external diff, the prefixes a/
  and b/), so the git config of the user does not change it; a git diff that fails or gives no
  patch prints "not taken: <file>: git diff in <path> ...". Two worktrees that add a line at the
  same place of one file (the tracker of a milestone built in file sets): only the change of the
  first is taken, the other prints the "not taken:" line and stays open in its worktree. After
  the plan commit it puts each file it took back to HEAD in the worktree (a file that HEAD of the
  worktree does not have is removed), so the worktree is clean for its removal or its next
  branch, and prints "still open in <path>: <file>: <git error>" for a file that is not. A
  worktree with no copy of the release
  folder (the plans outside the repository of the code, or behind a link) gives nothing to take.
  A path that is no folder or no git work tree stops the verb before any change. With no
  --worktree, merge does what it did before.
- launch and merge print one line with the count of the plan commits made by hand since the last
  merge of a milestone (lib/common.py hand_commits), when there are any. It blocks nothing.

A milestone with no tracker of that name is refused with one line, exit 1. A repeat call (the
milestone already has the status) changes nothing, prints one line and exits 0.

step stores the step of a milestone that is in progress (D44): "step": "<word>" and a new
"changed" time in its entry of the run file status/data/runs.json, then the page data is written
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
import shutil
import subprocess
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
    """(spec number, milestone name, tracker path, the files its builder reads, its plan files)
    of the milestone whose tracker file is <key>-tracker.md, or None. The files its builder reads
    (builder_files) decide whether the launch makes a commit (D71). Its plan files, the tracker
    and the task files of its block, are the files merge --worktree takes (D82)."""
    found = own.new_collect(folder, folder / f"{release}-plan.md")
    specs = dict(found["docs"])
    for num, bl in found["blocks"].items():
        for b in bl:
            if b["tracker"].name == f"{key}-tracker.md":
                plan = [b["tracker"], *(t["path"] for t in b["tasks"] if t.get("path"))]
                return num, b["name"], b["tracker"], builder_files(folder, release, specs.get(num), b), plan
    return None


def builder_files(folder, release, spec, block):
    """The files of the release folder whose change makes the launch commit (D71, D82): the spec,
    the task files of its block, its tracker and process.md. decisions.md and <release>-plan.md
    are not counted: a recorded decision and a new spec of another epic change them, and a
    recorded decision stays uncommitted until its go (D82); the builder reads them as the last
    commit has them."""
    files = [spec, block["tracker"], *(t["path"] for t in block["tasks"] if t.get("path"))]
    files += [folder / "process.md"]
    return [f for f in files if f is not None]


def mark_status(a, st, root, folder, key, num, name, reads, plan=()):
    """The verb is a status of the milestone (lib/status.py set_status: in the run file while it
    is in build, else in the status file; D82). launch: in progress, and "launched": true in the
    milestone's entry of the run file, which no later verb changes. resume, on a blocked
    milestone only: in progress when it was launched before (its "launched" value,
    lib/ownership.py launched_keys), to-do when it never was. merge: done, with --commit (a commit
    hash), refused while a task of the milestone is not done, archived or waiting for the owner's
    look. wait and stop: blocked, with --reason; a stop whose reason starts with a decision id
    ("D15 ...") is archived. It writes the one release folder the scripts keep their lock in,
    also when run from a milestone worktree that holds a copy of the plan folder. No plan script
    commits by itself (D38), so launch first runs the sync (lib/status.py sync_commit) when a file
    of reads (builder_files) differs from HEAD or is not in git (D71): the plan a builder reads
    (a milestone just added with plan/milestone.py add, its task files, the spec of the go of an
    epic) is in git before the launch; with no such file, or a milestone already in progress (a
    repeat call), it makes no commit, and a failed sync stops the launch before any status
    changes. The status change of launch, wait, resume and stop makes no commit (D22): on a
    milestone in build it changes only the run file, which git ignores; else the next plan commit
    takes it. A verb that makes an epic done ends with the sync (lib/status.py
    finish). merge ends with lib/status.py merge_sync: the changes under the release folder go
    into the merge commit, or into one plan commit with the message of the verb (D71). Between
    the status and that commit, merge takes the open plan files of each --worktree (take_open, D82),
    and after the commit puts them back to HEAD there (put_back). Before that, launch and merge
    print the line of lib/common.py hand_commits_line when it has one."""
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
        # A repeat launch (already in progress) changes nothing and makes no commit: one line. The
        # status is that of the live view: the run file over the status file (D82).
        stored_now = st.entries(folder)[0].get(key, {})
        repeat = stored_now.get("status") == "in progress" and stored_now.get("launched")
        if a.action == "merge" and stored_now.get("status") == "done":
            print(f"{key}: already done, nothing changed")
            return
        if (a.action == "launch" and not repeat) or (a.action == "merge" and stored_now.get("status") != "done"):
            hand = C.hand_commits_line(folder, a.release, merged_id(root, folder, a.commit))
            if hand:
                print(hand)
        # D71: the launch commits only when a file its builder reads differs from HEAD or is not in git.
        synced = a.action == "launch" and not repeat and C.changed_in_git(root, reads) and st.sync_commit(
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
        message = f"docs(plan): {a.release} {key} {a.action}"
        # D82: the open plan files of each worktree go into the main checkout before the merge commit takes them.
        taken = [take_open(folder, wt, plan) for wt in a.worktree] if a.action == "merge" else []
        made = (st.merge_sync(root, folder, key, a.commit, message) if a.action == "merge"
                else st.finish(root, folder, message, done_before=done_before))
        for (wt, files) in taken:
            put_back(folder, wt, files)
        fcntl.flock(lock, fcntl.LOCK_UN)
    # The line says committed only when a commit was made: launch, wait, resume and stop make
    # none, and their line is the same line without "; committed".
    print(f"{key}: {stored} ({num} {name})" + ("; committed" if made else ""))


def git_in(where, *args, data=None):
    """git in the folder where, with the paths as written (core.quotePath off)."""
    return subprocess.run(["git", "-C", str(where), "-c", "core.quotePath=false", *args],
                          input=data, capture_output=True, text=True)


def git_error(stderr):
    """The line of a git error to print: the first that starts with "error:" or "fatal:" (git
    prints its hints after it), else the last line, else "no message"."""
    lines = stderr.strip().splitlines()
    return next((l for l in lines if l.startswith(("error:", "fatal:"))), lines[-1] if lines else "no message")


def top_of(where):
    """The resolved top folder of the git work tree that holds where, or None."""
    r = git_in(where, "rev-parse", "--show-toplevel")
    return Path(r.stdout.strip()).resolve() if r.returncode == 0 and r.stdout.strip() else None


def check_worktree(p):
    """The resolved path of a --worktree value; dies with one line, before any change, when it
    is no folder or no git work tree."""
    wt = Path(p).expanduser().resolve()
    if not wt.is_dir():
        C.die(f"--worktree takes the folder of a git worktree of the milestone; {p} is no folder; nothing written")
    if git_in(wt, "rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
        C.die(f"--worktree takes the folder of a git worktree of the milestone; {p} is no git work tree; nothing written")
    return wt


def copy_of(folder, wt):
    """The copy of the release folder in the worktree wt, at the same path under its top as the
    release folder has under the top of the main checkout, or None: the worktree has no such
    folder, the path goes through a link (the plans behind a link or in another repository), or
    it is the release folder itself (wt is the main checkout)."""
    main_top, wt_top = top_of(folder), top_of(wt)
    if main_top is None or wt_top is None:
        return None
    try:
        rel = Path(folder).resolve().relative_to(main_top)
    except ValueError:
        return None
    copy = wt_top / rel
    if not copy.is_dir() or copy.resolve() != copy or copy == Path(folder).resolve():
        return None
    return copy


def take_open(folder, wt, plan):
    """Take the open changes of the plan files plan (paths in the release folder) from the copy
    of the release folder in the worktree wt into the release folder (D82). A file is open when
    git status in wt lists it. A changed file: its change (git diff HEAD in wt) is applied here
    with git apply, so a change of the same file here stays; a change that is here already counts
    as taken. A file that is not in git in wt is copied when the release folder has no file at
    that path. A change that does not apply is not taken: one line, and it stays open in wt.
    The patch is made with fixed options, so the git config of the user (diff.noprefix,
    diff.external, color.ui, diff.context, diff.relative) does not change it; a
    git diff that fails or gives no patch is not taken, with its own line. Prints "took <n> open
    plan file(s) of <wt>" when it took one. Returns (wt, [(relative path, not in HEAD of wt)])
    for put_back."""
    copy = copy_of(folder, wt)
    if copy is None:
        return wt, []
    folder = Path(folder).resolve()
    took = []
    for f in plan:
        try:
            rel = Path(f).resolve().relative_to(folder)
        except ValueError:
            continue  # never a file outside the release folder
        theirs, mine = copy / rel, folder / rel
        state = git_in(wt, "status", "--porcelain", "--untracked-files=all", "--", str(theirs)).stdout
        if not state.strip():
            continue
        if state.startswith("??"):
            if mine.exists():
                print(f"not taken: {rel.as_posix()}: the change of {wt} does not apply in the main checkout")
                continue
            mine.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(theirs, mine)
            took.append((rel, True))
            continue
        # Fixed options: the patch does not follow the git config of the user (diff.noprefix,
        # diff.external, color.ui=always, diff.context=0, diff.relative=true), which git apply
        # here would refuse or apply at the wrong place. 3 context lines: the git default.
        diff = git_in(wt, "diff", "--binary", "--no-color", "--no-ext-diff", "--no-textconv",
                      "--src-prefix=a/", "--dst-prefix=b/", "--unified=3", "--no-relative",
                      "HEAD", "--", str(theirs))
        if diff.returncode != 0:
            print(f"not taken: {rel.as_posix()}: git diff in {wt} failed: {git_error(diff.stderr)}")
            continue
        patch = diff.stdout
        if not patch.strip():
            print(f"not taken: {rel.as_posix()}: git diff in {wt} gave no patch")
            continue
        main_top = top_of(folder)
        applied = git_in(main_top, "apply", "--whitespace=nowarn", "-", data=patch).returncode == 0
        # A change the main checkout holds already (a call that stopped after the take) is taken too.
        if not applied and git_in(main_top, "apply", "--reverse", "--check", "-", data=patch).returncode != 0:
            print(f"not taken: {rel.as_posix()}: the change of {wt} does not apply in the main checkout")
            continue
        # A file staged as new in wt (status "A") is not in HEAD there: put_back removes it like a copied file.
        took.append((rel, state.startswith("A")))
    if took:
        print(f"took {len(took)} open plan file(s) of {wt}")
    return wt, took


def put_back(folder, wt, files):
    """After the plan commit: each file take_open took goes back to HEAD in the worktree wt (a
    file that HEAD there does not have, copied or staged as new, is taken out of the index and
    removed), so that git worktree remove and the next branch of a pool worktree find it clean.
    The check before: a file still open in the release folder (the commit did not take it) stays
    open in wt too, with one line. The check after: a file that git status in wt still lists
    gets one line "still open in <wt>: <file>: <git error>"."""
    copy = copy_of(folder, wt)
    if copy is None or not files:
        return
    folder = Path(folder).resolve()
    errors = {}
    for rel, new in files:
        if git_in(folder, "status", "--porcelain", "--", str(folder / rel)).stdout.strip():
            print(f"kept open in {wt}: {rel.as_posix()}: the plan commit does not hold it")
            continue
        theirs = copy / rel
        if new:
            # -f: the index may differ from the file and from HEAD (status "AM"); the check
            # before has shown that the plan commit holds the change, so nothing is lost.
            r = git_in(wt, "rm", "-q", "--cached", "-f", "--ignore-unmatch", "--", str(theirs))
            try:
                theirs.unlink(missing_ok=True)
            except OSError as e:
                errors[rel] = str(e)
        else:
            r = git_in(wt, "checkout", "HEAD", "--", str(theirs))
        if r.returncode != 0:
            errors[rel] = git_error(r.stderr)
        open_now = git_in(wt, "status", "--porcelain", "--untracked-files=all", "--", str(theirs)).stdout.strip()
        if open_now:
            print(f"still open in {wt}: {rel.as_posix()}: {errors.get(rel) or open_now}")


def merged_id(root, folder, sha):
    """The full id of the merge commit sha in the repository of the release folder, "" when sha
    is empty or no commit there: the count of hand-made commits at a merge starts before it."""
    if not sha:
        return ""
    repo, _ = C.plan_repo(root, [folder])
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", f"{sha}^{{commit}}"],
                       capture_output=True, text=True)
    return r.stdout.strip()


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
              "[--commit <sha>] [--worktree PATH]... [--owner X] [--root PATH] | <release> <milestone> step build|checks|review|merge")
    ap.add_argument("release")
    ap.add_argument("milestone")
    ap.add_argument("action", choices=C.load("lib/grid").ACTIONS + ["step"])
    ap.add_argument("word", nargs="?", help="step: build, checks, review or merge")
    ap.add_argument("--reason", default="", help="wait, stop: a few words")
    ap.add_argument("--commit", default="", help="merge: the merge commit")
    ap.add_argument("--worktree", action="append", default=[],
                    help="merge: a worktree of the milestone whose open plan files the merge commit takes; once for each")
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
    if a.worktree and a.action != "merge":
        C.die(f"--worktree is for merge only, not {a.action}; nothing written")
    a.worktree = [check_worktree(p) for p in a.worktree]
    key = Path(a.milestone).name.removesuffix(".md").removesuffix("-tracker")
    root, folder = C.find_folder(a.release, a.owner, a.root)
    hit = milestone_of(C.load("lib/ownership"), folder, a.release, key)
    if hit is None:
        C.die(f"no milestone has the tracker {C.TRACKERS_DIR}/{key}-tracker.md")
    num, name, _, reads, plan = hit
    if a.action == "step":
        mark_step(a, C.load("lib/status"), folder, key, num, name)
        return
    mark_status(a, C.load("lib/status"), root, folder, key, num, name, reads, plan)


if __name__ == "__main__":
    main()
