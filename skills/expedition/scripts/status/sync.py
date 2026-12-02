#!/usr/bin/env python3
"""The sync (D22, D38): commit every change under the release folder in one commit.

Usage: python3 -I status/sync.py <release> [-m "<message>"] [--owner X] [--root PATH]

No plan script commits by itself (D38): a status change, a queue item, a decision change, an
epic file, a new milestone or task writes its files and makes no commit. This command commits
them, with the boxes a builder ticked, the trackers and the hand edits of the lead. The sync
points (D59):
- the launch of a milestone: sprints/mark.py launch runs the same sync first when the release
  folder has uncommitted changes (the go of an epic and a new milestone make no commit of their
  own: this one commits their files);
- a milestone merge: sprints/mark.py merge ends with the same sync;
- epic done: the status change that makes an epic done ends with the same sync;
- a handoff of the lead (lead/step.py handoff) and a roll over: the session runs this command;
  the runner's handoff rewrite at a milestone boundary makes no sync;
- a merge that git refuses because a file under the release folder has an uncommitted change:
  the session that merges runs this command, then the merge again;
- the owner's word: any session runs this command when the owner asks for a sync.
No session runs it at another point.

It stages the changed, new and removed files under the release folder (git-ignored renders
stay out) and commits them by that path only, under the scripts' lock (lib/common.py
lock_file): a change outside the folder stays uncommitted. Default message:
"docs(plan): <release> sync". Prints "synced: <n> file(s), <short sha>", or "nothing to sync"
and exit 0 when the folder has no change.
"""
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


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    'status/sync.py v0.9.x -m "docs(plan): v0.9.x Q12 recorded"',
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage='status/sync.py <release> [-m "<message>"] [--owner X] [--root PATH]')
    ap.add_argument("release")
    ap.add_argument("-m", "--message", default="", help='the commit subject (default: "docs(plan): <release> sync")')
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    root, folder = C.find_folder(a.release, a.owner, a.root)
    st = C.load("lib/status")
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        made = st.sync_commit(root, folder, a.message.strip() or f"docs(plan): {a.release} sync")
        fcntl.flock(lock, fcntl.LOCK_UN)
    if not made:
        print("nothing to sync")
        return
    print(st.synced_line(root, folder))


if __name__ == "__main__":
    main()
