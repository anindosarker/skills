#!/usr/bin/env python3
"""Read and write the status of a release: status/data/status.json, the only store of the
status of every epic, spec, milestone and task (lib/status.py).

Usage: python3 -I status/status.py <release> set <id> "<status>" [--reason "<text>"] [--commit <sha>]
       python3 -I status/status.py <release> get <id>
       python3 -I status/status.py <release> list [--status "<status>"] [--kind epic|spec|milestone|task]
       python3 -I status/status.py <release> drop <id>
       python3 -I status/status.py <release> render
       [--owner X] [--root PATH]

<id>: a task is "<spec>-<number>" (27-03), a milestone its tracker file name without
"-tracker.md" (27-collapse-shortcut), a spec its number (27), an epic E11.
<status>: to-do, in progress, blocked, done or archived. blocked and archived need --reason, a
few words; the full text goes under "## Attention" of the milestone's tracker (lib/status.py).

set works on a task or a milestone; the status of a spec and an epic is counted. It writes the
JSON file, rolls a task change up into its milestone, counts the spec, the epic and the sprint,
and writes the page data. A task of a milestone in build, and the milestone itself, are written
to the run file status/data/runs.json instead, which git ignores: from the launch of a milestone
to its merge the status file does not change (D82, lib/status.py set_status). get and list show
the live view, the run file over the status file. No spec, task or epic file gets a "status:" line (D82). It commits
nothing (D22, D38): the files stay written until the next
checkpoint (SKILL.md, Scripts); a set that makes an epic done ends with a sync, with the message of
the set. A task set to
done with an open "Owner:" box becomes blocked, "waits for the owner's look"; with another open
Verification box the change is refused. A milestone's done is its merge: it needs --commit, a
commit hash, and is refused while one of its tasks is not done, archived or waiting for the
owner's look (sprints/mark.py <release> <milestone> merge --commit <sha> calls the same code).
A set that changes nothing writes nothing and makes no commit.

drop removes one stored milestone or task entry that no spec has any more (a renamed or removed
milestone or task), and makes no commit either (D38). The other commands stop, naming such entries, until they are restored or
dropped: a stored status is never thrown away by itself.

It writes in the one release folder every script writes in (lib/common.py one_copy: the main
checkout's copy), also when it is run from a milestone worktree that holds its own copy of the
plan folder; the Verification boxes of a task are read from the caller's copy, where the
builder ticked them.

render writes the page again from the files: it installs the page (sprints/swimlanes.py
install_dashboard) and writes status.data.js, dashboard.data.js and dashboard.json (lib/status.py
write_page_data, lib/dashboard.py write). It changes no status and no plan file, makes no commit,
and prints one line, "<release>: page written". The lead runs it after a targeted edit of a plan
file, and the watcher (run/nudge-watch.sh) runs it for a release whose plan files are newer than
its page data (D44).

get prints "<id>: <status>", with the reason in brackets. list prints one line per item,
"<kind> <id>: <status> (<reason>) <name>", filtered by --status and --kind.

Refuses: a release of a format lower than 2.3 (lib/common.py release_folder names the migration
guide); an unknown id; a word that is not one of the five.
"""
import contextlib
import fcntl
import importlib.util
import io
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
KINDS = ("epic", "spec", "milestone", "task")


def line(st, folder, kind, e):
    why = f" ({e['reason']})" if e.get("reason") else ""
    return f"{kind} {e['id']}: {e['status']}{why} {e.get('name') or e.get('title') or ''}".rstrip()


def render(folder):
    """The page and its data from the files, and nothing else (D44). lib/status.py write_page_data
    writes status.data.js and then calls lib/queue.py write_data, which also runs the blocked check
    of the items and writes queue.md when it is not in step: plan files. Here that call writes the
    dashboard data only (lib/dashboard.py write), so a render changes no plan file."""
    C.load("sprints/swimlanes").install_dashboard(folder)
    q, dash = C.load("lib/queue"), C.load("lib/dashboard")
    full = q.write_data
    q.write_data = dash.write
    try:
        C.load("lib/status").write_page_data(folder)
    finally:
        q.write_data = full


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    'status/status.py v0.9.x set 27-03 "done"',
    "status/status.py v0.9.x render",
]


def main():
    ap = C.Parser(examples=EXAMPLES,
        usage='status/status.py <release> set <id> "<status>" [--reason "<text>"] [--commit <sha>]\n'
              "       status/status.py <release> get <id>\n"
              '       status/status.py <release> list [--status "<status>"] [--kind epic|spec|milestone|task]\n'
              "       status/status.py <release> drop <id>\n"
              "       status/status.py <release> render")
    ap.add_argument("release")
    ap.add_argument("action", choices=("set", "get", "list", "drop", "render"))
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--reason", default="")
    ap.add_argument("--commit", default="")
    ap.add_argument("--status")
    ap.add_argument("--kind", choices=KINDS)
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    st = C.load("lib/status")
    root, folder = C.find_folder(a.release, a.owner, a.root)
    # The caller's own copy of the release folder (a milestone worktree): the builder ticks the
    # Verification boxes there. Every write goes to the one folder find_folder gives.
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
    mine = Path(top) / folder.relative_to(root) if top and not a.root else None
    if a.action == "render":
        if a.rest:
            C.die("render takes no id")
        with open(C.lock_file(folder), "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                render(folder)
            except OSError as e:
                C.die(f"page not written ({e}): make {folder / 'status'} writable, then run render again")
            fcntl.flock(lock, fcntl.LOCK_UN)
        print(f"{a.release}: page written")
        return
    if a.action == "list":
        want = a.status or None
        if a.rest or (want and want not in st.STATUSES):
            C.die(f"list takes --status (one of {', '.join(st.STATUSES)}) and --kind")
        data = st.load(folder)
        for kind in KINDS:
            for e in data[kind + "s"] if a.kind in (None, kind) else []:
                if want in (None, e["status"]):
                    print(line(st, folder, kind, e))
        return
    if a.action == "get":
        if len(a.rest) != 1:
            C.die("get takes one id")
        kind, e = st.find(st.load(folder), a.rest[0])
        if kind is None:
            C.die(f"nothing has the id {a.rest[0]}")
        print(f"{e['id']}: {e['status']}" + (f" ({e['reason']})" if e.get("reason") else ""))
        return
    if a.action == "drop":
        if len(a.rest) != 1:
            C.die("drop takes one id")
        with open(C.lock_file(folder), "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            kind = st.drop(folder, a.release, a.rest[0])
            if kind is None:
                C.die(f"status.json has no milestone or task entry {a.rest[0]}")
            fcntl.flock(lock, fcntl.LOCK_UN)
        print(f"{kind} {a.rest[0]}: dropped")
        return
    if len(a.rest) != 2:
        C.die('set takes <id> "<status>"')
    ident, word = a.rest[0], a.rest[1].strip().lower()
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        done_before = st.done_epics(folder)
        with contextlib.redirect_stdout(io.StringIO()):
            kind, e, stored = st.set_status(folder, a.release, ident, word, a.reason, a.commit, locked=True,
                                            boxes_in=mine if mine and mine.is_dir() else None)
        if stored is None:
            now = e["status"]
            print(f"{kind} {ident}: already {now}, nothing changed")
            return
        st.finish(root, folder, f"docs(plan): {a.release} {kind} {ident} {stored}", done_before=done_before)
        fcntl.flock(lock, fcntl.LOCK_UN)
    print(f"{kind} {ident}: {stored}" + (f" ({e['reason']})" if e["reason"] else ""))


if __name__ == "__main__":
    main()
