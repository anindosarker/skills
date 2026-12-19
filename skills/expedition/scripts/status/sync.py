#!/usr/bin/env python3
"""The sync (D22, D38, D74, D82): commit every change under the release folder in one commit, at
a checkpoint only.

Usage: python3 -I status/sync.py <release> [-m "<message>"]
           [--checkpoint handoff|roll-over|refused-merge|owner] [--owner X] [--root PATH]

No plan script commits by itself (D38): a status change, a queue item, a decision change, an
epic file, a new milestone or task writes its files and makes no commit. The plan commits (D74,
D82), each of every open file of the release folder, and who makes each:
- the go of an epic: run/go.py, after its last file write and before the RUN line,
  "docs(plan): <release> E<n> go";
- the launch of a milestone: sprints/mark.py launch, only when the spec, a task file, the tracker
  or process.md differs from HEAD;
- a code commit on a milestone branch: an agent, with its code and the open plan files of its
  worktree;
- the merge of a milestone: sprints/mark.py merge, in the merge commit (D71);
- an epic becomes done: the status change that makes it done;
- a handoff, a roll over: the session, status/sync.py --checkpoint handoff|roll-over
  (lead/step.py handoff passes --checkpoint handoff);
- a merge that git refused because a file under the release folder has an uncommitted change:
  the session, status/sync.py --checkpoint refused-merge, then the merge again;
- the owner's word: the session, status/sync.py --checkpoint owner.
No commit: lead/step.py record (every decider: a recorded decision stays open until the go), a
status change, a step, a task status, an agent that changed no code, the handoff of the runner.
The go, the launch, the merge and an epic done call the commit of this command (lib/status.py
sync_commit) and never the command, so the rule below does not apply to them.

A call without --checkpoint never makes a commit (D75), also when no milestone of the release
is in progress: it prints "no sync: this call names no checkpoint, and the next checkpoint takes
the changes (<n> file(s) open); for a handoff, a roll over, a refused merge or the owner's word:
--checkpoint handoff|roll-over|refused-merge|owner" and ends with exit 0, or prints "nothing to
sync" when the release folder has no change. -m alone does not make a commit. With --checkpoint
it commits. A word after --checkpoint that is not one of the four is a usage error: nothing is
written.

It stages the changed, new and removed files under the release folder (git-ignored renders
stay out) and commits them by that path only, under the scripts' lock (lib/common.py
lock_file): a change outside the folder stays uncommitted. Default message:
"docs(plan): <release> sync (<word>)". Prints
"synced: <n> file(s), <short sha>", or "nothing to sync" and exit 0 when the folder has no change.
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
    "status/sync.py v0.9.x --checkpoint owner",
    'status/sync.py v0.9.x --checkpoint handoff -m "docs(plan): v0.9.x handoff of the lead"',
]
USAGE = ('status/sync.py <release> [-m "<message>"] [--checkpoint ' + "|".join(C.CHECKPOINTS)
         + "] [--owner X] [--root PATH]")


def main():
    ap = C.Parser(examples=EXAMPLES, usage=USAGE)
    ap.add_argument("release")
    ap.add_argument("-m", "--message", default="",
                    help='the commit subject of a call with --checkpoint (default: "docs(plan): <release> sync (<word>)")')
    ap.add_argument("--checkpoint", choices=C.CHECKPOINTS,
                    help="the checkpoint of this sync: a call without it makes no commit (D74, D75)")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    root, folder = C.find_folder(a.release, a.owner, a.root)
    st = C.load("lib/status")
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not a.checkpoint:
            n = st.open_files(root, folder)
            fcntl.flock(lock, fcntl.LOCK_UN)
            if not n:
                print("nothing to sync")
                return
            print(f"no sync: this call names no checkpoint, and the next checkpoint takes the changes ({n} file(s) open); "
                  "for a handoff, a roll over, a refused merge or the owner's word: --checkpoint "
                  + "|".join(C.CHECKPOINTS))
            return
        made = st.sync_commit(root, folder, a.message.strip() or f"docs(plan): {a.release} sync ({a.checkpoint})")
        fcntl.flock(lock, fcntl.LOCK_UN)
    if not made:
        print("nothing to sync")
        return
    print(st.synced_line(root, folder))


if __name__ == "__main__":
    main()
