#!/usr/bin/env python3
"""Create or start the epic file plan/epics/E<n>.md of a release (reference/formats.md, Epic
file), or append a note to it, and commit that one file.

Usage: python3 -I epics/new.py <release> E<n> [--owner X] [--root PATH]
       python3 -I epics/new.py <release> E<n> <D ids> [--owner X] [--root PATH]
       python3 -I epics/new.py <release> E<n> --note "<text>" [--owner X] [--root PATH]

Stub (no D ids): writes the front matter ("status: to-do" and an empty "starts:"), "# E<n>" and the
empty "## Ownership" table, no "## Notes" heading. Refuses when the file exists. run/go.py runs it
for the next epic the moment the previous epic's RUN is sent.

Start the epic (D ids, on the owner's "compose"): creates the file when it does not exist and
writes one table row per decision, "| D<n> <title of the decision file> |  |  |  |  |"; on a rerun
only the missing rows are added, every other row kept as it is. The epic's decisions are the D
ids of the Decision column of its table (the one copy). Refuses, writing nothing: an id with no
decision file, an archived decision, a backlog decision, a decision with the "epic" line of
another epic, and a decision that is done with nothing to run. A blocked decision is accepted:
the owner may put it in an epic. The hold of each decision taken (spec 10, D17: "hold" and
"hold_reason" in decisions.D<n> of status/data/status.json) is removed, also on a rerun that adds
no row.

After the write of a stub or a start the status chain runs (lib/status.py sync), so status.json
and the "status:" lines follow at once, and they are committed with the epic file.

Note (--note): appends "- <text>" at the end of the "## Notes" section, creating the section at
the end of the file when it is missing. An urgent note starts with "Urgent:".
"""
import argparse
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
EPIC_RE = re.compile(r"^E\d+$")
D_RE = re.compile(r"^D(\d+)$")
die = C.die


def stub(own, epic, folder):
    """An empty epic file: front matter (status, starts), the title and the empty table."""
    table = "\n".join([own.OWN_HEAD, ""] + own.render_table([])) + "\n"
    return f"---\nstatus: {C.load('lib/status').STATUSES[0]}\nstarts:\n---\n# {epic}\n\n" + table


def start(own, folder, path, epic, nums):
    """Write the missing rows; return True when the file changed."""
    n = int(epic[1:])
    tags = own.read_tags(folder)
    heads, bullets = own.supersedes(folder)
    gone = {**bullets, **heads}
    bad = []
    for d in nums:
        t = tags.get(d)
        if t is None:
            bad.append(f"D{d} has no decision file")
        elif d in gone:
            bad.append(f"D{d} is superseded by D{gone[d]}")
        elif t["status"] == "backlog":
            bad.append(f"D{d} is backlog: it moved to another release")
        elif t["epic"] and t["epic"] != n:
            bad.append(f"D{d} is already in E{t['epic']}")
        elif t["done"] and not t["epic"]:
            bad.append(f"D{d} is done with nothing to run")
    if bad:
        die("; ".join(bad) + ": nothing written")
    text = own.read(path) if path.is_file() else stub(own, epic, folder)
    rows, err = own.read_table(text)
    if err:
        die(f"{path}: {err}")
    rows = rows or []
    have = {r["decision"] for r in rows}
    ids = sorted(set(own.epic_decision_ids(folder, text)) | set(nums))
    titles = own.decision_titles(folder)
    added = [d for d in ids if d not in have]
    rows += [{"decision": d, "title": titles.get(d, ""), "files": [], "spec": "",
              "milestone": "", "sprint": ""} for d in added]
    new = own.put_table(text, rows)
    print(f"{epic}: Decisions {', '.join(f'D{d}' for d in ids)}; rows added: "
          f"{', '.join(f'D{d}' for d in added) or 'none'}")
    if path.is_file() and new == own.read(path):
        return False
    path.write_text(new, encoding="utf-8")
    return True


def note(own, path, text_line):
    """Append "- <text>" to the Notes section, creating it at the end of the file."""
    lines = own.read(path).rstrip("\n").split("\n")
    span = own.section(lines, own.NOTES_HEAD)
    bullet = f"- {text_line.strip()}"
    if span is None:
        lines += ["", own.NOTES_HEAD, "", bullet]
    else:
        end = span[1]
        while end > span[0] + 1 and not lines[end - 1].strip():
            end -= 1
        lines.insert(end, bullet)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(
        usage="epics/new.py <release> E<n> [<D ids> | --note \"<text>\"] [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("epic")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--note")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    if not EPIC_RE.match(a.epic):
        die(f"bad epic '{a.epic}', expected like E3")
    items = [s.strip() for x in a.ids for s in x.split(",") if s.strip()]
    if any(not D_RE.match(i) for i in items):
        die(f"bad decision ids {' '.join(items)}, expected like D81 D82")
    if items and a.note is not None:
        die("give D ids or --note, not both")
    if a.note is not None and ("\u2014" in a.note or not a.note.strip()):
        die("the note is empty or contains an em dash")
    own = C.load("lib/ownership")
    root = own.repo_root(a.root, a.release)
    folder = own.release_folder(root, own.detect_owner(root, a.owner), a.release)
    path = folder / own.EPICS_DIR / f"{a.epic}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    if a.note is not None:
        if not path.is_file():
            die(f"{path} missing")
        note(own, path, a.note)
        C.commit(root, [path], f"docs(plan): {a.release} {a.epic} note")
    elif items:
        nums = [int(D_RE.match(i).group(1)) for i in items]
        changed = start(own, folder, path, a.epic, nums)
        if changed or held(folder, nums):
            commit(root, folder, a.release, path, f"docs(plan): {a.release} {a.epic} epic started", nums)
    else:
        if path.exists():
            die(f"refusing to overwrite {path}")
        path.write_text(stub(own, a.epic, folder), encoding="utf-8")
        commit(root, folder, a.release, path, f"docs(plan): {a.release} {a.epic} epic file")
    print(path)


def held(folder, nums):
    """The D numbers of nums whose entry in the status file has a hold (lib/decisions.py
    HOLD_KEYS)."""
    dc = C.load("lib/decisions")
    entries = C.load("lib/status").decision_entries(folder)
    return [n for n in nums if any(k in (entries.get(f"D{n}") or {}) for k in dc.HOLD_KEYS)]


def commit(root, folder, release, path, message, nums=()):
    """Commit the epic file. The hold of each decision of nums is removed and the status chain
    runs first (the epic's status is counted from this file); its writes go into the same
    commit."""
    st = C.load("lib/status")
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        drop = held(folder, nums)
        for n in drop:
            st.set_decision(folder, f"D{n}", hold=None, hold_reason=None)
        left = held(folder, drop)  # read back: the holds just removed
        if left:
            die(f"the hold of {', '.join(f'D{n}' for n in left)} is still in {st.path(folder)}: "
                f"remove it with decisions/hold.py {release} D<n> --off")
        with contextlib.redirect_stdout(io.StringIO()):
            st.sync(folder, release)
        st.commit(root, folder, [path], message)
        fcntl.flock(lock, fcntl.LOCK_UN)


if __name__ == "__main__":
    main()
