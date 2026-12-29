#!/usr/bin/env python3
"""Print the Waits for you list of a release: each thing that waits for the
owner, and each decision the owner holds (spec 10, modules 1.6.1 and 1.6.5, D17 and D76).

Usage: python3 -I status/waits.py <release> [--skip <id>] [--owner X] [--root PATH]
       python3 -I status/waits.py <release> --new [--skip <id>] [--owner X] [--root PATH]
       python3 -I status/waits.py <release> --held [--owner X] [--root PATH]

The lead makes one call for a message: with no flag in a turn the owner started, with --new in
every other turn. Each form prints the list and records the keys of what it printed, so a call
with no flag followed by --new prints no "new:" line for an entry the first call already
printed: never make two calls for one message.

The rows are built at each call by lib/dashboard.py build from the plan files and the status
file, so the list is never older than the files (status/data/dashboard.json is not read). One
entry per row that waits, in this order: epics, decisions, tasks, milestones, queue items; inside
a kind in the order of the numbers; the quick items (run/quick.py) come after them. Each entry has a short form, the text of its "new:" line and
of a push message:
- epic, blocked, turn you (planned, waits for delegate): "E3 planned: delegate"
- decision, ready, turn you (the owner made it): "D14 ready: compose"; ready with a hold that is
  over: "D14: hold over, ready: compose". A ready decision the lead starts (turn lead: its decider
  is the lead or an agent, D47) has no entry
- task, turn you: "05-04: your look" (the row's label)
- milestone, turn you, and none of its tasks has an entry: "<label>: <the reason>", without a
  leading "owner: "
- queue item, turn you: "Q18: record it"
- quick item of run/quick.py: ready and asked for by the owner, "K3: your look"; stopped because it is
  bigger than it looked, also one of the lead, "K3 bigger: move it, or keep it quick"
- a decision held (a hold that is not over, lib/decisions.py hold_state) and to-do or blocked:
  no entry; its id is in the last line, "Held: D9, D14", in the order of the numbers.

The list (D76): a first line "Waits for you:", then one line per entry, then the Held line last.
In each line the id is a link to its file, "[<id>](<url>)", <url> the file:// address of the
absolute path (pathlib.Path.as_uri(), so a space is %20); a file that is not found: the id with
no link. After the id comes only the answer that is expected:
- epic: "- [E3](<url>): delegate", the epic file
- decision: "- [D14](<url>): compose"; hold over: "- [D14](<url>): hold over, compose"
- task: "- [05-04](<url>), your look: <text>", the task file; <text> is the text of each open
  "- [ ] Owner: <text>" box of the file, in its order, joined by one space; no such box:
  "- [05-04](<url>): your look"
- milestone: "- [<label>](<url>): <the reason>", the tracker run/trackers/<milestone>-tracker.md
- queue item: "- [Q18](<url>): <answer>", the item file; <answer> from the numbered options
  under "## Options:": none or one "record it", two "1 or 2", more "1, 2 or 3"
- quick item: "- K3, your look: <the change> (<where>)", or "- K3 is bigger than it looked, <why>:
  move it, or keep it quick"; no link, it has no file of its own
- held: "- Held: [D9](<url>), [D14](<url>)", each decision file.
No entry and nothing held: nothing is printed.

--skip <id>: leaves out the entries of that id (the queue item the same message posts); a key of
that id is neither added nor removed.

--new: after the list, one line "new: <entry>", in the short form with no link, for each entry whose key was not recorded before
this call. A held decision is never a "new:" line.

The keys: status/data/waits.json (a render, git-ignored by the status/data/* line of .gitignore)
holds {"keys": [...]}, the keys of the entries the last call printed: "E3 planned", "D14 ready",
"D14 hold over", "05-04 look", "<label> owner" for a milestone, "Q18", "K3 look <commit>", "K3 bigger". An entry that is no longer
in the list loses its key, so a thing that waits a second time is new again. "Held:" has no key.
The file is read back after the write.

--held: prints "Held:" and one line per held decision, "- D<n> <title>", with ": until <id>" or
": <the reason in words>" when there is one; nothing when no decision is held. Reads and writes
no key.
"""
import importlib.util
import json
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
KEYS_FILE = "status/data/waits.json"
KIND_ORDER = ("epic", "decision", "task", "milestone", "queue")  # the order of the entries in the list
OWNER_PREFIX = "owner:"  # stripped from a milestone reason in its entry
OWNER_BOX = re.compile(r"^\s*- \[ \] Owner:\s*(.*?)\s*$")  # an open box only the owner checks
USAGE = "status/waits.py <release> [--new | --held] [--skip <id>] [--owner X] [--root PATH]"


def number_key(text):
    """The numbers in an id or a label, to sort by: "05-04" is (5, 4), "D14" is (14,)."""
    return tuple(int(x) for x in re.findall(r"\d+", text or ""))


def link(folder, rid, rel):
    """"[<id>](<file:// url>)" for the file rel of the release folder; the bare id when rel is empty
    or the file is not found."""
    path = (folder / rel).resolve() if rel else None
    return f"[{rid}]({path.as_uri()})" if path and path.is_file() else rid


def answer(row):
    """The answer a queue item expects, from the numbered options of its "## Options:" section."""
    keys = [o["number"] for o in row.get("option_list") or []]
    if len(keys) < 2:
        return "record it"
    return f"{', '.join(keys[:-1])} or {keys[-1]}"


def look_text(folder, rel):
    """The texts of the open Owner: boxes of a task file, in its order, joined by one space; "" when
    the file is not found or has none."""
    path = folder / rel if rel else None
    if not path or not path.is_file():
        return ""
    found = (OWNER_BOX.match(line) for line in C.read(path).splitlines())
    return " ".join(m.group(1) for m in found if m and m.group(1))


def entries(folder, data, rows):
    """[(kind, row id, entry text, key, list line)] of the rows that wait, in the order of the
    list, and the sorted D numbers of the held decisions (id, title, entry of the status file).
    The entry text is the short form ("new:" lines, push); the list line has the link."""
    dc = C.load("lib/decisions")
    st = C.load("lib/status")
    holds = st.decision_entries(folder)
    statuses = dc.id_statuses(folder)
    task_milestone = {t["id"]: t.get("milestone", "") for t in data.get("tasks", [])}
    out, held = [], []
    for r in rows:
        k, rid = r["kind"], r["id"]
        if k == "epic" and r["status"] == "blocked" and r["turn"] == "you":
            out.append((k, rid, f"{r['label']} planned: delegate", f"{rid} planned",
                        f"- {link(folder, r['label'], r['file'])}: delegate"))
        elif k == "decision":
            state = dc.hold_state(holds.get(rid), statuses)
            if r["ready"] and r["turn"] != "you":
                continue  # the lead starts it (D47): it does not wait for the owner
            if r["ready"] and state == "over":
                out.append((k, rid, f"{rid}: hold over, ready: compose", f"{rid} hold over",
                            f"- {link(folder, rid, r['file'])}: hold over, compose"))
            elif r["ready"]:
                out.append((k, rid, f"{rid} ready: compose", f"{rid} ready", f"- {link(folder, rid, r['file'])}: compose"))
            elif state == "held" and r["status"] in dc.OPEN_WORDS:
                held.append((rid, r["title"], holds.get(rid) or {}))
        elif k == "task" and r["turn"] == "you":
            text = look_text(folder, r["file"])
            line = f"- {link(folder, r['label'], r['file'])}" + (f", your look: {text}" if text else ": your look")
            out.append((k, rid, f"{r['label']}: your look", f"{r['label']} look", line))
        elif k == "queue" and r["turn"] == "you":
            out.append((k, rid, f"{rid}: record it", rid, f"- {link(folder, rid, r['file'])}: {answer(r)}"))
    waiting_tasks = {task_milestone.get(e[1]) for e in out if e[0] == "task"}
    for r in rows:
        if r["kind"] == "milestone" and r["turn"] == "you" and r["id"] not in waiting_tasks:
            reason = r["reason"]
            if reason.lower().startswith(OWNER_PREFIX):
                reason = reason[len(OWNER_PREFIX):].strip()
            tracker = f"{C.TRACKERS_DIR}/{r['id']}-tracker.md"
            out.append(("milestone", r["id"], f"{r['label']}: {reason}", f"{r['label']} owner",
                        f"- {link(folder, r['label'], tracker)}: {reason}"))
    label = {r["id"]: r["label"] for r in rows}
    out.sort(key=lambda e: (KIND_ORDER.index(e[0]), number_key(label.get(e[1], e[1]))))
    held.sort(key=lambda h: number_key(h[0]))
    return out, held


def quick_entries(folder):
    """The entries of the quick items (run/quick.py): the ones the owner asked for and has to look
    at, and every one that waits for his word because it is bigger than it looked."""
    out = []
    for i in C.load("run/quick").load(folder):
        if i["status"] == "ready" and i["decider"] == "you":
            out.append(("quick", i["id"], f"{i['id']}: your look", f"{i['id']} look {i['commit']}",
                        f"- {i['id']}, your look: {i['text']} ({i['where']})"))
        elif i["status"] == "waits" and i.get("bigger"):
            out.append(("quick", i["id"], f"{i['id']} bigger: move it, or keep it quick", f"{i['id']} bigger",
                        f"- {i['id']} is bigger than it looked, {i['why']}: move it, or keep it quick"))
    return out


def left_out(entry, skip, label):
    """True when --skip names the entry's row, by its id or its label (label: {row id: label})."""
    return skip is not None and skip in (entry[1], label.get(entry[1]))


def read_keys(path):
    """The recorded keys; an empty list when the file is missing or cannot be read (a render:
    the next write makes it again)."""
    try:
        got = json.loads(C.read(path)).get("keys")
    except (OSError, ValueError, AttributeError):
        return []
    return [k for k in got if isinstance(k, str)] if isinstance(got, list) else []


def write_keys(path, keys):
    """Write the keys and read them back: a file that does not hold them ends the script."""
    C.load("lib/status").write_json(path, json.dumps({"keys": keys}, indent=2, ensure_ascii=False) + "\n")
    if read_keys(path) != keys:
        C.die(f"{path} does not hold the keys just written: delete it and run the call again")


def held_block(held):
    """The lines of --held."""
    lines = ["Held:"] if held else []
    dc = C.load("lib/decisions")
    for rid, title, entry in held:
        until = dc.hold_target(entry.get("hold"))
        why = f"until {until}" if until else entry.get("hold_reason", "")
        lines.append(f"- {rid} {title}" + (f": {why}" if why else ""))
    return lines


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    "status/waits.py v0.9.x --new --skip Q12",
    "status/waits.py v0.9.x --held",
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage=USAGE)
    ap.add_argument("release")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--new", action="store_true", help="also print each entry that was not in the last list")
    mode.add_argument("--held", action="store_true", help="print each held decision with its reason")
    ap.add_argument("--skip", help="leave out the entries of this id, like Q19")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    if a.held and a.skip is not None:
        C.die("--held takes no --skip: the held block names every held decision")
    _, folder = C.find_folder(a.release, a.owner, a.root)
    dash = C.load("lib/dashboard")
    st = C.load("lib/status")
    data = st.stored(st.load(folder))
    built = dash.build(folder)
    found, held = entries(folder, data, built["rows"])
    found += quick_entries(folder)
    if a.held:
        for line in held_block(held):
            print(line)
        return
    label = {r["id"]: r["label"] for r in built["rows"]}
    shown = [e for e in found if not left_out(e, a.skip, label)]
    keys_path = folder / KEYS_FILE
    before = read_keys(keys_path)
    files = {r["id"]: r["file"] for r in built["rows"] if r["kind"] == "decision"}
    lines = [e[4] for e in shown]
    if held:
        lines.append("- Held: " + ", ".join(link(folder, h[0], files.get(h[0], "")) for h in held))
    if lines:
        print("Waits for you:")
        for line in lines:
            print(line)
    if a.new:
        for e in shown:
            if e[3] not in before:
                print(f"new: {e[2]}")
    skip_keys = {e[3] for e in found if left_out(e, a.skip, label)}
    keys = [e[3] for e in shown] + [k for k in before if k in skip_keys]
    if keys != before or not keys_path.is_file():
        write_keys(keys_path, keys)


if __name__ == "__main__":
    main()
