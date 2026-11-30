#!/usr/bin/env python3
"""Print the grid of a release (lib/grid.py write_grid: columns, rows, cells kept and placed),
built from status/data/status.json (spec 04, D13): "# <release> sprints", an "Updated:" line, the
table "| Milestone | S1 | ... |" and the "Marks:" legend. Writes nothing; there is no grid file.

Usage: python3 -I sprints/grid.py <release> [--owner X] [--root PATH]

The epic files' Sprint column and the decision files follow a grid change: sprints/refresh.py
runs the whole chain, and sessions use it (or sprints/mark.py for a mark) rather than this script.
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
    "sprints/grid.py v0.9.x",
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage="sprints/grid.py <release> [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    _, folder = C.find_folder(a.release, a.owner, a.root)
    text, _ = C.load("lib/grid").write_grid(folder, a.release, quiet=True)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
