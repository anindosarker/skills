#!/usr/bin/env python3
"""Print the items of the queue (lib/queue.py) that a word selects, in number order, one line
"Q<n> <title>" each; --facts adds the lines of each item's "## Notes" under it, each indented with
one TAB. Default word Open; words are case-insensitive; no item prints "none". Read-only.

The word is a lane word or one of the six status words (to-do, in progress, blocked, done,
backlog, archived). Open lists the to-do and the blocked items, Decided the done items with a
decision line, Autofix the done items without one, Later the backlog items, Dropped the archived
ones; the six words select by status alone (lib/queue.py select). A blocked item has
" (blocked: waits for Q14, Q15)" after its title: the items of its depends_on line that are not
done. The status counts by the blocked check (lib/queue.py effective), also after a hand edit.
The word "all" prints one line per status word with its item count, in the order to-do, in
progress, blocked, done, backlog, archived: each item is counted once.

Usage: python3 -I queue/list.py <release> [lane] [--facts] [--owner X] [--root PATH]
"""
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


def print_items(Q, its, lane, facts):
    """The items of one word, or the count of each status word (lane None)."""
    status = lambda it: Q.effective(it, its)
    if lane is None:
        # the count goes by the six status words, so a blocked item is not hidden in Open (Q25)
        for n in Q.WORDS:
            print(f"{n} {len(Q.select(its, n, status))}")
        return
    mine = Q.select(its, lane, status)
    if not mine:
        print("none")
    for it in mine:
        wait = ""
        if status(it) == "blocked":
            wait = f" (blocked: waits for {', '.join(Q.waits_for(it, its))})"
        print(f"Q{it['file_num']} {it['title']}{wait}")
        if facts:
            for s in Q.notes(it["text"]).split("\n"):
                if s.strip():
                    print("\t" + s)


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    "queue/list.py v0.9.x Open --facts",
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage="queue/list.py <release> [lane] [--facts] [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("lane", nargs="?", default="Open")
    ap.add_argument("--facts", action="store_true", help="add each card's sub-bullets")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    Q = C.load("lib/queue")
    lane = None
    if a.lane.lower() != "all":
        lane = next((n for n in (*Q.LANES, *Q.WORDS) if n.lower() == a.lane.lower()), None)
        if lane is None:
            C.die(f"unknown lane '{a.lane}', expected one of: {', '.join(Q.LANES)}, all, "
                  f"or {', '.join(Q.WORDS)}")
    root = C.repo_root(a.root, a.release)
    folder = C.release_folder(root, C.detect_owner(root, a.owner), a.release)
    print_items(Q, Q.items(folder), lane, a.facts)


if __name__ == "__main__":
    main()
