#!/usr/bin/env python3
"""Supersede a built decision (lib/decisions.py): the old file gets "status: archived" and
"replaced_by: D<new>"; its title line is not changed. The new file is not changed: its body is
free, and "replaced_by" of the old file holds the link.

Usage: python3 -I decisions/supersede.py <release> D<old> D<new> [--owner X] [--root PATH]

Under the .ids.lock lock. Refuses an id with no file, the same id twice, and an old decision with
a "replaced_by" line already. Then the status rule on every decision file and the list, and the
dashboard data written again (lib/dashboard.py). It makes no commit (D38): the files stay written
until the next sync. Sending "NOTE D<old>: superseded by D<new>" to the other session stays a
session step, after status/sync.py <release>. Prints one line.
"""
import fcntl
import importlib.util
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
D_RE = re.compile(r"^D(\d+)$")
die = C.die


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    "decisions/supersede.py v0.9.x D7 D15",
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage="decisions/supersede.py <release> D<old> D<new> [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    for x in (a.old, a.new):
        if not D_RE.match(x):
            die(f"bad id '{x}', expected like D7")
    old, new = int(a.old[1:]), int(a.new[1:])
    if old == new:
        die(f"{a.old} cannot supersede itself")
    root, folder = C.find_folder(a.release, a.owner, a.root)
    supersede_file(a, root, folder, old, new, C.load("lib/decisions"))


def supersede_file(a, root, folder, old, new, dc):
    """supersede.py on decision files: the old file archived, with replaced_by."""
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        cards = {c["num"]: c for c in dc.file_cards(folder)}
        missing = [x for x, n in ((a.old, old), (a.new, new)) if n not in cards]
        if missing:
            die(f"no file in {folder / dc.DECISIONS_DIR}: {', '.join(missing)}")
        if cards[old]["sup_by"]:
            die(f"{a.old} is superseded already by D{cards[old]['sup_by'][0]}")
        dc.set_fields(folder, old, status="archived", replaced_by=f"D{new}")
        got = next(c for c in dc.file_cards(folder) if c["num"] == old)["status"]
        if got != "archived":  # the status rule must keep what this command stored
            die(f"{a.old} is {got} after the status rule, not archived: the status rule gave another status "
                f"than the one this command stored; look at \"git diff -- {cards[old]['path']}\", "
                f"correct the line by hand, then run the call again")
        dc.write_data(folder)
        fcntl.flock(lock, fcntl.LOCK_UN)
    print(f"{a.old} superseded by {a.new}, to Done")


if __name__ == "__main__":
    main()
