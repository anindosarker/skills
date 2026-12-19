#!/usr/bin/env python3
"""Add a task to a spec: its task file and its pointer line.

Usage: python3 -I plan/task.py add <release> <spec> "<Title>" [--module 1.6.N]
       [--milestone "<name>"] [--type feat|bug] [--owner X] [--root PATH]

Writes the file tasks/NN-<slug>.md from templates/task.md (front matter "type:", --type,
default feat; no "status:" line: status/data/status.json holds the status, to-do; NN is the next
task number of the spec) and the line
"- NN <Title> · module 1.6.N · tasks/NN-<slug>.md" at the end of 2.1 Tasks. --module names the
task's module: default the module of the milestone's first task, else the spec's last module.
--milestone adds the number to that milestone's "- Tasks:" line; a task joins a milestone only
while the milestone is to-do. Without --milestone the task is in no milestone yet, which a
spec allows only while one of its milestones is to-do (the next one takes the task). A new
piece of work with its own module and milestone is plan/milestone.py add; a task's status is
status/status.py.

A spec is not refused because it is done; it has no to-do milestone, so the rules above refuse
the task. New work on a spec whose milestones have all started or merged is always a new
milestone (plan/milestone.py add), on a done spec too.

Refuses, writing nothing: a spec with no file or without the sections Modules, Tasks and
Milestones; an unknown module or milestone; a milestone that has started; no --milestone on a
spec that has no to-do milestone. Writes the spec, the task file and status.json, and makes no
commit (D38): the next checkpoint (SKILL.md, Scripts) commits them.
"""
import contextlib
import fcntl
import importlib.util
import io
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
NUM_RE = re.compile(r"^\d{2}(?:\.\d+)?$")
die, load = C.die, C.load


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    'plan/task.py add v0.9.x 27 "The toast closes after five seconds" --milestone "Toast timer"',
]


def main():
    ap = C.Parser(examples=EXAMPLES,
        usage='plan/task.py add <release> <spec> "<Title>" [--module 1.6.N] [--milestone "<name>"] '
              "[--type feat|bug] [--owner X] [--root PATH]")
    ap.add_argument("action", choices=("add",))
    ap.add_argument("release")
    ap.add_argument("spec")
    ap.add_argument("title")
    ap.add_argument("--module")
    ap.add_argument("--milestone")
    ap.add_argument("--type", choices=("feat", "bug"), default="feat")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    a.title = a.title.strip()
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    if not NUM_RE.fullmatch(a.spec):
        die(f"bad spec number '{a.spec}', expected like 41 or 41.1")
    if "\u2014" in a.title or "|" in a.title:
        die("the title contains an em dash or '|'")
    own, sp, st = load("lib/ownership"), load("lib/specs"), load("lib/status")
    sp.check_title("title", a.title)
    root, folder = C.find_folder(a.release, a.owner, a.root)
    # The lock is taken before the spec is read: two adds at once must not number the same task.
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = dict(own.spec_files(folder)).get(a.spec)
        if path is None:
            die(f"spec {a.spec} has no file in {own.SPECS_DIR}")
        text = own.read(path)
        if not sp.new_form(text) or path.parent.name != path.stem:
            die(f"spec {a.spec} has no sections Modules, Tasks and Milestones in its folder: write its Task line by hand")
        doc = own.read_spec(path)
        # The live view (D82): a milestone in build is to-do in the status file, in progress here.
        data = st.live(folder, st.build(folder, a.release))
        block = None
        if a.milestone:
            block = next((b for b in doc["blocks"] if b["name"] == a.milestone), None)
            if block is None:
                die(f"spec {a.spec} has no milestone '{a.milestone}'")
            state = next((m["status"] for m in data["milestones"]
                          if m["spec"] == a.spec and m["name"] == a.milestone), st.STATUSES[0])
            if state != st.STATUSES[0]:
                die(f"milestone '{a.milestone}' is {state}: a task joins a milestone only while it is "
                    "to-do; add the work as its own milestone (plan/milestone.py add)")
        else:
            # A task in no milestone is run only by a later to-do milestone. Without one, nothing
            # would run or close it, and a done spec would stay in progress for good.
            states = {m["name"]: m["status"] for m in data["milestones"] if m["spec"] == a.spec}
            if not any(states.get(b["name"], st.STATUSES[0]) == st.STATUSES[0] for b in doc["blocks"]):
                die(f"spec {a.spec} has no to-do milestone, so a task in no milestone would never run: "
                    f"add the work as its own milestone, plan/milestone.py add {a.release} {a.spec} \"<Name>\"")
        module = a.module or (block["tasks"][0]["module"] if block and block["tasks"] else None) \
            or (list(doc["modules"])[-1] if doc["modules"] else None)
        if module not in doc["modules"]:
            die(f"spec {a.spec} has no module {module}: name one with --module")
        number = sp.next_task(doc, path)
        rel = f"tasks/{number}-{sp.file_slug(a.title)}.md"
        text = sp.add_pointer(text, number, a.title, module, rel)
        if block:
            text = sp.link_task(text, a.milestone, number)
        out = path.parent / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(sp.task_file_text(a.title, a.type), encoding="utf-8")
        path.write_text(text, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            st.sync(folder, a.release)
    where = f"in milestone '{a.milestone}'" if block else "in no milestone yet"
    print(f"task {number} of spec {a.spec}: '{a.title}' {where}, module {module}, file {out.relative_to(folder).as_posix()}")


if __name__ == "__main__":
    main()
