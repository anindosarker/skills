#!/usr/bin/env python3
"""Print the to-do item of the queue with the lowest number (lib/queue.py), as its file path on
one line and the text of the file below it; "none" when no item is to-do. A blocked item is never
printed. Read-only.

Usage: python3 -I queue/next.py <release> [--owner X] [--root PATH]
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


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    "queue/next.py v0.9.x",
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage="queue/next.py <release> [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    root = C.repo_root(a.root, a.release)
    folder = C.release_folder(root, C.detect_owner(root, a.owner), a.release)
    Q = C.load("lib/queue")
    its = Q.items(folder)
    # the blocked check, also after a hand edit: a blocked item is never printed
    item = next((it for it in its if Q.effective(it, its) == "to-do"), None)
    print(f"{item['path']}\n{item['text'].rstrip()}" if item else "none")


if __name__ == "__main__":
    main()
