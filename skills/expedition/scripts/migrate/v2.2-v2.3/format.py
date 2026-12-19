#!/usr/bin/env python3
"""Move a release from format 2.2 to 2.3 (D82): the "status:" line leaves every spec, task and
epic file, and the live state of a build moves from the status file to the run file.

Usage: python3 -I migrate/v2.2-v2.3/format.py <release> [--check] [--owner X] [--root PATH]

Its first line, on stderr, tells the session that runs it to read the skill again: the scripts of
format 2.3 read no "status:" line, and keep the live state of a build in status/data/runs.json.

It loads the live libraries, scripts/lib/common.py and scripts/lib/status.py, never the frozen
copies of scripts/migrate/lib: their sync writes the "status:" lines back. It finds the release
folder itself (lib/common.py repo_root and detect_owner), because the live release_folder
refuses a release of format 2.2.

Refuses with one line, writing nothing: a format that is not 2.2 (a lower one names the guide of
its next step, a higher one says there is nothing to change); a release of format 2.2 that still
keeps the decisions.md board (lib/common.py board_format names the guide of v2.1-v2.2); a run file
that is not valid JSON; a plan file that is not UTF-8 (the line names it).

The run, in this order, under the lock status/data/.ids.lock:
1. The .gitignore of the repository of the plans gets the lines of RENDER_IGNORES when git does
   not ignore status/data/runs.json (lib/common.py ensure_gitignore).
2. The first commit, "docs(plan): <release> sync before format 2.3": every change that is open in
   the release folder, and the .gitignore of step 1. Before it, queue.md and the blocked check of
   the items are written (lib/queue.py settle, write_list), so that this commit takes them and the
   render at the end changes no file git follows. With nothing open, no commit. The status file is
   open after every merge of format 2.2, so an open change does not stop the step.
3. In every spec file plan/specs/<NN-slug>/<NN-slug>.md, every task file of its tasks/ folder and
   every epic file plan/epics/E<n>.md, the "status:" line of the front matter leaves (any other
   .md file under plan/ is not touched). A front matter that is then empty leaves with its two
   "---" lines. Every other byte stays.
4. The run file: "launched", "step" and "commit" of every milestone go into its entry, which keeps
   "run", "session" and "at". A milestone with no entry gets one only when one of the three has a
   value. A milestone that is launched and in progress or blocked (in build) also gets its status,
   reason and changed time, and in "tasks" those of each of its tasks that is not to-do.
5. The status file: the three keys leave every milestone; a milestone of step 4 in build and its
   tasks become to-do with no reason; the roll-ups of spec, epic and sprint are counted again from
   the stored statuses (lib/status.py count); "format" becomes "2.3". This file is written last.
6. The second commit, "docs(plan): <release> moved to format 2.3", of the release folder, in the
   repository of the plans (lib/common.py plan_repo). A status file that git does not follow
   stops the step before it, with the ignore line that hides it.
Then the page data is written again from the live view (a render, never committed).

A failure after the first commit puts every file the step wrote back to the text it had after
that commit: the step keeps the old bytes of each file, the run file included. It never runs git
checkout, git restore or git reset. A worktree of a builder is not touched: its copy of the plan
files keeps its "status:" lines until the merge (sprints/mark.py merge --worktree takes the open
change of a file, not the file). The step types into no window, stops no run, and writes no file
outside the release folder and the .gitignore of step 1.

--check prints one line per file the run would change and writes nothing: the item files whose
status the blocked check changes and queue.md included.
"""
import argparse
import fcntl
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path


def _common():
    """The live scripts/lib/common.py, loaded by its path."""
    name = "expedition_lib_common"
    if name not in sys.modules:
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parents[2] / "lib" / "common.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


C = _common()
ST = C.load("lib/status")
Q = C.load("lib/queue")
FROM, TO = "2.2", "2.3"
SYNC_SUBJECT = "sync before format 2.3"
MOVED_SUBJECT = "moved to format 2.3"
MOVED_KEYS = ("launched", "step", "commit")  # the keys that leave the status file (D82)
IN_BUILD = ("in progress", "blocked")
REREAD = ("The expedition skill reads no status: line in a spec, task or epic file of format 2.3 and "
          "keeps the live state of a build in status/data/runs.json: read SKILL.md and "
          "scripts/migrate/v2.2-v2.3/README.md again before the next command.")


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def find(release, owner, root_flag):
    """(root, release folder, format). The folder of the live scripts' rule, found without
    release_folder, which refuses format 2.2. Dies with one line on a folder this step cannot move."""
    root = C.repo_root(root_flag, release)
    folder = root / ".ai" / "plans" / release / C.detect_owner(root, owner)
    if not folder.is_dir():
        C.die(f"release folder missing: {folder}")
    if not (folder / "plan").is_dir() or (folder / C.LEGACY_OWNERSHIP_MD).is_file() or C.legacy_fixes(folder):
        C.die(C.older_than_v1(folder))
    fmt = C.release_format(folder)
    v = C.version(fmt)
    if v > C.version(FROM):
        C.die(f"{release} is in format {fmt}: it has no status: lines to remove; nothing to change, nothing written")
    if v < C.version(FROM):
        C.die(f"{release} is in format {fmt}, not {FROM}: move it on first, next step "
              f"{C.SCRIPTS / 'migrate' / C.migration_step(fmt) / 'README.md'}; nothing written")
    if C.decisions_board(folder):
        C.die(f"{C.board_format(folder)}; nothing written")
    return root, folder, fmt


def plan_files(folder):
    """Every spec file plan/specs/<NN-slug>/<NN-slug>.md, every task file of its tasks/ folder and
    every epic file plan/epics/E<n>.md (lib/ownership.py spec_files and epic_path). Any other .md
    file under plan/, such as a note in a reference/ folder, keeps its front matter."""
    O = ST.own()
    out = []
    for _, f in O.spec_files(folder):
        out.append(f)
        out += sorted((f.parent / "tasks").glob("*.md"))
    return out + [O.epic_path(folder, n) for n in O.epic_numbers(folder)]


def stripped(p):
    """(bytes of p, the same without its status line); Failure on a file that is not UTF-8."""
    raw = p.read_bytes()
    try:
        return raw, without_status(raw)
    except UnicodeDecodeError as e:
        raise Failure(f"{p} is not UTF-8 ({e.reason} at byte {e.start}): save it as UTF-8, then run again")


def changed(folder):
    """[(path, new bytes)] of the plan files that lose a status line."""
    return [(p, new) for p, (raw, new) in ((p, stripped(p)) for p in plan_files(folder)) if new != raw]


def lists(folder):
    """{path: old bytes} of the queue files that the blocked check and the list of the queue
    (lib/queue.py settle, write_list) would write: queue.md and the item files."""
    return {p: (p.read_bytes() if p.exists() else None)
            for p in [folder / C.QUEUE_MD] + list(Q.item_files(folder).values())}


def without_status(raw):
    """raw (bytes of a file) without the "status:" line of its front matter, and without the
    front matter when it is then empty; raw itself when it has no such line."""
    lines = raw.decode("utf-8").splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        return raw
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip("\r\n") == "---"), None)
    if end is None:
        return raw
    inside = [l for l in lines[1:end] if not l.startswith("status:")]
    if len(inside) == end - 1:
        return raw
    head = lines[:1] + inside + lines[end:end + 1] if inside else []
    return "".join(head + lines[end + 1:]).encode("utf-8")


def run_plan(data, runs):
    """(new run file, [(milestone id, what moved)], {ids of the milestones in build}): step 4."""
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in runs.items()}
    tasks_of = {}
    for t in data.get("tasks", []):
        tasks_of.setdefault(t.get("milestone", ""), []).append(t)
    moved, build = [], set()
    for m in data.get("milestones", []):
        vals = {k: m[k] for k in MOVED_KEYS if m.get(k)}
        in_build = bool(m.get("launched")) and m.get("status") in IN_BUILD
        if not vals and not in_build:
            continue
        e = dict(ST.run_entry(out, m["id"]))
        e.update(vals)
        what = [k for k in MOVED_KEYS if k in vals]
        if in_build:
            build.add(m["id"])
            e.update(status=m["status"], reason=m.get("reason", ""), changed=m.get("changed", ""))
            live = {t["id"]: {"status": t["status"], "reason": t.get("reason", ""), "changed": t.get("changed", "")}
                    for t in tasks_of.get(m["id"], []) if t.get("status") != ST.STATUSES[0]}
            e["tasks"] = {**ST.entry_tasks(e), **live}
            what.append(f"status {m['status']}" + (f", {plural(len(live), 'task')}" if live else ""))
        out[m["id"]] = e
        moved.append((m["id"], ", ".join(what)))
    return out, moved, build


def status_plan(folder, data, build):
    """The status file of format 2.3 as a dict (step 5): a new dict, data is not changed."""
    new = json.loads(json.dumps(data))
    for m in new.get("milestones", []):
        for k in MOVED_KEYS:
            m.pop(k, None)
        if m["id"] in build:
            m.update(status=ST.STATUSES[0], reason="")
    for t in new.get("tasks", []):
        if t.get("milestone") in build:
            t.update(status=ST.STATUSES[0], reason="", ownerCheck=False)
    old_e = {e.get("id"): dict(e) for e in new.get("epics", []) if isinstance(e, dict)}
    ST.count(ST.own(), folder, new, old_e, lambda epic: ST.now())
    new["format"] = TO
    return new


def commit(root, paths, message, stage=True):
    """Commit the open changes of paths in one commit by those paths only, in the repository of
    the plans (lib/common.py plan_repo). stage=True takes new, changed and removed files that git
    does not ignore (git add -A); stage=False takes the changed files git follows, and git add does
    not run, so a commit that fails leaves the index as it was. Returns False when there is nothing
    to commit; raises Failure on a git failure, and when the commit is not HEAD after it."""
    repo, specs = C.plan_repo(root, [Path(p).resolve() for p in paths])
    g = lambda *args: subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if stage:
        r = g("add", "-A", "--", *specs)
        if r.returncode:
            raise Failure(C.git_failed(r, "git add"))
        if not g("diff", "--cached", "--name-only", "--", *specs).stdout.strip():
            return False
    elif not g("status", "--porcelain", "--untracked-files=no", "--", *specs).stdout.strip():
        return False
    r = g("commit", "-q", "-m", message, "--only", "--", *specs)
    if r.returncode:
        raise Failure(C.git_failed(r, "git commit"))
    if g("log", "-1", "--format=%s").stdout.strip() != message:
        raise Failure(f"the commit '{message}' is not HEAD of {repo} after git commit")
    C.push_plans(root, repo)
    return True


class Failure(Exception):
    """A step failed: the files go back, and the script ends with this line."""


def main():
    ap = argparse.ArgumentParser(usage="migrate/v2.2-v2.3/format.py <release> [--check] [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("--check", action="store_true", help="print the files the run would change; write nothing")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    print(REREAD, file=sys.stderr)
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    root, folder, _ = find(a.release, a.owner, a.root)
    rel = lambda p: Path(p).relative_to(folder).as_posix()
    runs_path = folder / ST.RUNS
    if runs_path.exists():
        try:
            if not isinstance(json.loads(runs_path.read_text(encoding="utf-8")), dict):
                raise ValueError("not an object")
        except (OSError, ValueError) as e:
            C.die(f"{runs_path} cannot be read as JSON ({e}): correct it by hand, then run again; nothing written")
    top = subprocess.run(["git", "-C", str(folder.resolve()), "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True).stdout.strip()
    if not top:
        C.die(f"{folder} is in no git repository: the step commits the release folder; nothing written")
    ignored = subprocess.run(["git", "-C", str(folder.resolve()), "check-ignore", "-q", str(runs_path.resolve())],
                             capture_output=True, text=True).returncode == 0
    try:
        files = [p for p, _ in changed(folder)]  # a file that is not UTF-8 stops the step here
    except Failure as e:
        C.die(f"{e}; nothing written")

    if a.check:
        data = ST.load_stored(folder)
        _, moved, build = run_plan(data, ST.read_runs(folder))
        if not ignored:
            print(f"would add to .gitignore: {', '.join(C.render_ignores(folder, top))}")
        its = Q.items(folder)
        for it in its:  # the blocked check of the run (lib/queue.py settle), before the first commit
            want = Q.effective(it, its)
            if want != Q.status_of(it):
                print(f"would write the status of {rel(it['path'])}: {want}, before the first commit")
        if not Q.list_in_step(folder):
            print(f"would write {C.QUEUE_MD} from the item files, before the first commit")
        print(f"would commit first, when open: every change of the release folder ({SYNC_SUBJECT})")
        for p in files:
            print(f"would remove the status line: {rel(p)}")
        for mid, what in moved:
            print(f"would move to {ST.RUNS}: {mid}: {what}")
        for mid in sorted(build):
            print(f"would set to-do in {ST.FILE}: {mid} and its tasks (in build: the run file holds the status)")
        print(f"would write {ST.FILE}: no launched, step or commit, format {TO}")
        print(f"check; nothing written: {plural(len(files), 'file')} lose the status line, "
              f"{plural(len(moved), 'milestone')} move values to the run file")
        return

    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        gi_path = None
        gi_before = None
        if not ignored:
            gi_path = Path(top) / ".gitignore"
            gi_before = gi_path.read_bytes() if gi_path.is_file() else None
            C.ensure_gitignore(folder)
        before = lists(folder)
        try:
            # The tracked list queue.md and the blocked check of the items, written now so that the
            # first commit takes them, and the render after the second commit changes no file git
            # follows.
            Q.settle(folder)
            if not Q.list_in_step(folder):
                Q.write_list(folder)
            first = commit(root, [folder] + ([gi_path] if gi_path else []), f"docs(plan): {a.release} {SYNC_SUBJECT}")
        except (Exception, SystemExit) as e:
            if gi_path:
                if gi_before is None:
                    gi_path.unlink(missing_ok=True)
                else:
                    gi_path.write_bytes(gi_before)
            for p, raw in before.items():
                if raw is None:
                    p.unlink(missing_ok=True)
                elif not p.exists() or p.read_bytes() != raw:
                    p.write_bytes(raw)
            what = str(e) if isinstance(e, Failure) else f"{type(e).__name__}: {e}"
            C.die(f"{what}; the step stopped before its first commit, and no plan file was changed "
                  f"(an open change git add took stays staged)")
        print(f"committed: docs(plan): {a.release} {SYNC_SUBJECT}" if first else "nothing open: no first commit")

        saved = {}  # path: the bytes after the first commit, None for a file that did not exist

        def write(p, raw):
            if p not in saved:
                saved[p] = p.read_bytes() if p.exists() else None
            if p.name == Path(ST.FILE).name:
                ST.write_json(p, raw.decode("utf-8"))  # a temporary file, then a rename
            else:
                p.write_bytes(raw)

        try:
            data = ST.load_stored(folder)
            runs = ST.read_runs(folder)
            files = changed(folder)
            new_runs, moved, build = run_plan(data, runs)
            new_data = status_plan(folder, data, build)
            for p, new in files:
                write(p, new)
                print(f"status line removed: {rel(p)}")
            if moved:
                saved[runs_path] = runs_path.read_bytes() if runs_path.exists() else None
                ST.write_runs(folder, new_runs)  # the lock is held; a temporary file, then a rename
            for mid, what in moved:
                print(f"moved to {ST.RUNS}: {mid}: {what}")
            write(ST.path(folder), ST.dump(new_data).encode("utf-8"))  # last: the format says 2.3
            print(f"{ST.FILE}: no launched, step or commit, {plural(len(build), 'milestone')} in build set to-do, format {TO}")
            # The check after the writes.
            left = [rel(p) for p, _ in changed(folder)]
            got = ST.load_stored(folder)
            keys = [m["id"] for m in got["milestones"] if any(k in m for k in MOVED_KEYS)]
            stop = ([f"a status line is left in {left[0]}"] if left else []) + \
                   ([f"{keys[0]} keeps launched, step or commit"] if keys else []) + \
                   ([f"the format is {got.get('format')}"] if got.get("format") != TO else [])
            if stop:
                raise Failure("; ".join(stop))
            status_file = str(ST.path(folder).resolve())
            if subprocess.run(["git", "-C", top, "ls-files", "--error-unmatch", "--", status_file],
                              capture_output=True, text=True).returncode:
                why = subprocess.run(["git", "-C", top, "check-ignore", "-v", "--no-index", status_file],
                                     capture_output=True, text=True).stdout.strip()
                raise Failure(f"git does not follow {ST.path(folder)}"
                              + (f" (the ignore line {why.split(chr(9))[0]})" if why else "")
                              + ": correct the ignore line and commit the file")
            if not commit(root, [folder], f"docs(plan): {a.release} {MOVED_SUBJECT}", stage=False):
                raise Failure(f"the commit '{MOVED_SUBJECT}' found no change that git follows in {folder}")
        except BaseException as e:
            for p, raw in saved.items():
                if raw is None:
                    p.unlink(missing_ok=True)
                else:
                    p.write_bytes(raw)
            what = (str(e) if isinstance(e, Failure) else "the step stopped (its error is above)"
                    if isinstance(e, SystemExit) else f"{type(e).__name__}: {e}")
            C.die(f"{what}; every file of the release folder is back as it was after the first commit, "
                  f"and the step made no second commit: correct the cause, then run again")
        print(f"committed: docs(plan): {a.release} {MOVED_SUBJECT}")
    try:
        ST.write_page_data(folder)  # a render: the live view of format 2.3
    except (Exception, SystemExit) as e:
        print(f"warning: the page data was not written ({e}); the next command of the skill writes it", file=sys.stderr)


if __name__ == "__main__":
    main()
