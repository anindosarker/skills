#!/usr/bin/env python3
"""Close a decision with nothing to run: the file of D<n> gets "status: done" (lib/decisions.py).

Usage: python3 -I decisions/close.py <release> D<n> [--backlog] [--owner X] [--root PATH]

The stored done is the record (lib/decisions.py, the status rule): a later sync keeps it done
while no epic that has gone has a row for it. Under the .ids.lock lock: refuses an id with no
decision file, a decision with an "epic" line, or one with a row in an epic that has gone (its
work closes it on merge); a decision that is done already changes nothing. --backlog stores
"status: backlog", for a decision that moves to another release; it is refused for an id with no
file and for a decision that is done or archived. Then the status rule on every decision file and
the list, and the dashboard data written again (lib/dashboard.py). It makes no commit (D38): the
files stay written until the next sync (status/sync.py <release>). Prints one line.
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
    "decisions/close.py v0.9.x D14",
    "decisions/close.py v0.9.x D14 --backlog",
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage="decisions/close.py <release> D<n> [--backlog] [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("id")
    ap.add_argument("--backlog", action="store_true", help="decision files: the decision moves to another release")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    m = D_RE.match(a.id)
    if not m:
        die(f"bad id '{a.id}', expected like D7")
    num = int(m.group(1))
    root, folder = C.find_folder(a.release, a.owner, a.root)
    close_file(a, root, folder, num, C.load("lib/decisions"))


def close_file(a, root, folder, num, dc):
    """close.py and close.py --backlog on a decision file."""
    word = "backlog" if a.backlog else "done"
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        card = next((c for c in dc.file_cards(folder) if c["num"] == num), None)
        if card is None:
            die(f"{a.id} has no file in {folder / dc.DECISIONS_DIR}")
        if a.backlog:
            if card["status"] in ("done", "archived"):
                die(f"{a.id} is {card['status']}: only a decision that is not done or archived moves to the backlog")
            if card["status"] == "backlog":
                print(f"{a.id} is backlog already; nothing changed")
                return
        else:
            if card["status"] == "done":
                print(f"{a.id} is already in Done; nothing changed")
                return
            if card["status"] in ("backlog", "archived"):
                die(f"{a.id} is {card['status']}: it is closed already")
            if card["epic"]:
                die(f"{a.id} is in E{card['epic']}: its work closes it on merge")
            if dc.started_rows(folder).get(num):
                die(f"{a.id} has a row in an epic that has gone: its work closes it on merge")
        dc.set_fields(folder, num, status=word)
        got = next(c for c in dc.file_cards(folder) if c["num"] == num)["status"]
        if got != word:  # the status rule must keep what this command stored
            die(f"{a.id} is {got} after the status rule, not {word}: the status rule gave another status "
                f"than the one this command stored; look at \"git diff -- {card['path']}\", "
                f"correct the line by hand, then run the call again")
        dc.write_data(folder)
        fcntl.flock(lock, fcntl.LOCK_UN)
    print(f"{a.id} to backlog" if a.backlog else f"{a.id} to Done (nothing to run)")


if __name__ == "__main__":
    main()
