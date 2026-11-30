#!/usr/bin/env python3
"""Create or start the epic file plan/epics/E<n>.md of a release (reference/formats.md, Epic
file), or append a note to it. It makes no commit (D38): the files stay written until the next
sync (status/sync.py <release>).

Usage: python3 -I epics/new.py <release> E<n> [--owner X] [--root PATH]
       python3 -I epics/new.py <release> E<n> <D ids> [--go] [--owner X] [--root PATH]
       python3 -I epics/new.py <release> E<n> --go [--owner X] [--root PATH]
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

The go given in advance (--go, D43, on the owner's "compose delegate"): writes the line
"go: given" into the front matter of the epic file, after "starts:"; a rerun leaves one line.
With D ids it does so after the start; with no D id it writes the line into an epic file that
exists and changes no row, and refuses, writing nothing, when the file does not exist. While the
epic has no "starts:" value, lib/status.py epic_state reads the line: the epic is never blocked
with the reason "waits for delegate".

After the write of a stub, a start or the go line the status chain runs (lib/status.py sync), so status.json
and the "status:" lines follow at once.

Note (--note): appends "- <text>" at the end of the "## Notes" section, creating the section at
the end of the file when it is missing. An urgent note starts with "Urgent:".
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


def go(own, path):
    """Write the front matter line "go: given" (lib/status.py GO_KEY, GO_VALUE) after "starts:";
    return True when the file changed. The line is read back."""
    st = C.load("lib/status")
    text = own.read(path)
    if own.front_matter(text).get(st.GO_KEY) == st.GO_VALUE:
        print(f"{path.stem}: {st.GO_KEY}: {st.GO_VALUE} already")
        return False
    new = own.set_front(text, st.GO_KEY, None)
    lines = new.split("\n")
    if lines[0] == "---" and "---" in lines[1:]:
        end = lines.index("---", 1)
        at = next((i + 1 for i in range(1, end) if lines[i].partition(":")[0].strip() == "starts"), end)
        lines.insert(at, f"{st.GO_KEY}: {st.GO_VALUE}")
        new = "\n".join(lines)
    else:
        new = own.set_front(new, st.GO_KEY, st.GO_VALUE)
    path.write_text(new, encoding="utf-8")
    if own.front_matter(own.read(path)).get(st.GO_KEY) != st.GO_VALUE:
        die(f"{path}: the line {st.GO_KEY}: {st.GO_VALUE} did not stick: add it to the front matter by hand")
    print(f"{path.stem}: {st.GO_KEY}: {st.GO_VALUE} written")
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


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    "epics/new.py v0.9.x E3 D14 D15 --go",
    'epics/new.py v0.9.x E3 --note "Owner: the toasts go first."',
]


def main():
    ap = C.Parser(examples=EXAMPLES,
        usage="epics/new.py <release> E<n> [<D ids> [--go] | --go | --note \"<text>\"] [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("epic")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--note")
    ap.add_argument("--go", action="store_true", help='write "go: given": the go given in advance (D43)')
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
    if a.go and a.note is not None:
        die("give --go or --note, not both")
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
    elif items:
        nums = [int(D_RE.match(i).group(1)) for i in items]
        changed = start(own, folder, path, a.epic, nums)
        changed = go(own, path) or changed if a.go else changed
        if changed or held(folder, nums):
            settle(folder, a.release, nums)
    elif a.go:
        if not path.is_file():
            die(f"{path} missing: start the epic with its D ids, epics/new.py {a.release} {a.epic} <D ids> --go; "
                "nothing written")
        if go(own, path):
            settle(folder, a.release)
    else:
        if path.exists():
            die(f"refusing to overwrite {path}")
        path.write_text(stub(own, a.epic, folder), encoding="utf-8")
        settle(folder, a.release)
    print(path)


def held(folder, nums):
    """The D numbers of nums whose entry in the status file has a hold (lib/decisions.py
    HOLD_KEYS)."""
    dc = C.load("lib/decisions")
    entries = C.load("lib/status").decision_entries(folder)
    return [n for n in nums if any(k in (entries.get(f"D{n}") or {}) for k in dc.HOLD_KEYS)]


def settle(folder, release, nums=()):
    """After a write of the epic file: the hold of each decision of nums is removed and the status
    chain runs (the epic's status is counted from this file). No commit (D38)."""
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
        fcntl.flock(lock, fcntl.LOCK_UN)


if __name__ == "__main__":
    main()
