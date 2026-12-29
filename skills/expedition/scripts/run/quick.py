#!/usr/bin/env python3
"""The quick items of a release: small changes built at once, with no queue item, spec or milestone
(reference/playbooks/quick-iteration.md).

Usage: python3 -I run/quick.py <release> add "<the change>" [--decision D<n>] [--decider you|lead]
       python3 -I run/quick.py <release> ready K<n> --commit <sha> --where "<page, screen or file>"
       python3 -I run/quick.py <release> wait K<n> "<why>" [--bigger]
       python3 -I run/quick.py <release> go K<n>
       python3 -I run/quick.py <release> approve K<n> [--title "<title>"] [--bullet "<text>"] [--decider you|lead]
       python3 -I run/quick.py <release> drop K<n>
       python3 -I run/quick.py <release> list [open|building|ready|waits|approved|dropped|all]
       Every verb also takes [--owner X] [--root PATH].

The store is run/quick.json of the release folder: {"items": [{"id", "text", "status", "decider",
"added", ...}]}. git follows it; the script makes no commit (the next go, merge or checkpoint takes
it). The lead and the runner both write it, so each call holds the lock status/data/.quick.lock.

The words of "status": building, ready (committed, the owner has not approved it), waits, approved,
dropped. "open" is every item that is building, ready or waits.

add: a new item, "building"; prints its id. --decision: the decision that is recorded for it
already (an item of the queue); approve then writes no second one. --decider lead: a fault the lead
found itself, which waits for no look of the owner.
ready: the commit that holds the change, and where to look. A second round overwrites both.
wait: the item stops, with the reason. --bigger: it needs the owner's word (move it to an epic, or
keep it quick), so status/waits.py lists it.
go: "building" again, after a wait or for one more round.
approve: a ready item only. It writes one decision (queue/item.py D) when the item has none, closes it as done
(decisions/close.py), then sets "approved". Without a decision it needs --title. A call that stopped
after the decision was written goes on with that decision.
drop: "dropped". It changes no code: the agent takes the commits back.
list: one line for each item; "none" when there is none. No word: open.
"""
import fcntl
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime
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
STORE = "run/quick.json"
OPEN = ("building", "ready", "waits")
CLOSED = ("approved", "dropped")
K_RE = re.compile(r"^K[1-9]\d*$")
D_RE = re.compile(r"^D[1-9]\d*$")
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
SCRIPTS = Path(__file__).resolve().parent.parent
USAGE = "run/quick.py <release> add|ready|wait|go|approve|drop|list ... [--owner X] [--root PATH]"
EXAMPLES = [
    'run/quick.py v0.9.x add "The export icon is too big"',
    'run/quick.py v0.9.x ready K3 --commit 1a2b3c4 --where "http://localhost:3000/reports"',
    'run/quick.py v0.9.x approve K3 --title "The export icon is 16 px"',
]


def load(folder):
    """The items of the store, [] when there is none. A store that cannot be read ends the script:
    a write over it would lose items."""
    path = folder / STORE
    if not path.is_file():
        return []
    try:
        items = json.loads(C.read(path))["items"]
        if not all(isinstance(i, dict) and K_RE.match(i["id"]) and i["status"] for i in items):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        C.die(f"{path} is not a store of quick items: correct it by hand, then run the call again")
    return items


def save(folder, items):
    path = folder / STORE
    path.parent.mkdir(parents=True, exist_ok=True)
    C.load("lib/status").write_json(path, json.dumps({"items": items}, indent=2, ensure_ascii=False) + "\n")


def one_line(text, what):
    text = " ".join((text or "").split())
    if not text:
        C.die(f"empty {what}")
    return text


def line(item):
    """One line of list."""
    parts = [f"{item['id']} {item['status']}: {item['text']}"]
    if item["status"] == "waits":
        parts.append(f"why: {item.get('why', '')}")
    for key in ("where", "commit", "decision"):
        if item.get(key):
            parts.append(f"{key}: {item[key]}")
    if item["status"] in OPEN and item["decider"] == "lead":
        parts.append("the lead's own fix")
    return " | ".join(parts)


def script(name, *args):
    """Run a script of the skill; its output, or the end of this one with its error."""
    r = subprocess.run([sys.executable, "-I", str(SCRIPTS / name), *args], capture_output=True, text=True)
    if r.returncode != 0:
        C.die(f"{name} failed: {(r.stderr or r.stdout).strip()}. Correct the cause, then run approve again")
    return r.stdout


def approve(a, folder, items, item):
    decider = a.decider or item["decider"]
    where = [x for flag in ("owner", "root") if getattr(a, flag) for x in (f"--{flag}", getattr(a, flag))]
    if item.get("decision"):
        if a.title or a.bullet:
            C.die(f"{item['id']} has {item['decision']} already: change the text of that file by hand, "
                  "and run approve with no --title and no --bullet")
    else:
        if not a.title:
            C.die(f"{item['id']} has no decision yet: give --title \"<title>\", and --bullet \"<what holds now>\"")
        args = [a.release, "D", one_line(a.title, "title"), "--decider", decider]
        args += ["--bullet", one_line(a.bullet or item["text"], "bullet")]
        m = re.search(r"\bD[1-9]\d*\b", script("queue/item.py", *args, *where))
        if not m:
            C.die("queue/item.py printed no D id: look in decisions.md for the new decision, then give its id "
                  f"to {item['id']} in {STORE} (\"decision\")")
        item["decision"] = m.group(0)
        save(folder, items)
    script("decisions/close.py", a.release, item["decision"], *where)
    item["status"], item["decider"] = "approved", decider


def build():
    ap = C.Parser(examples=EXAMPLES, usage=USAGE)
    ap.add_argument("release")
    ap.add_argument("verb", choices=("add", "ready", "wait", "go", "approve", "drop", "list"))
    ap.add_argument("what", nargs="?", help="the change (add), a K id, or a word (list)")
    ap.add_argument("why", nargs="?", help="the reason (wait)")
    ap.add_argument("--decision")
    ap.add_argument("--decider", choices=("you", "lead"))
    ap.add_argument("--commit")
    ap.add_argument("--where")
    ap.add_argument("--bigger", action="store_true")
    ap.add_argument("--title")
    ap.add_argument("--bullet")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    return ap


# The flags each verb takes; another flag is a usage error, so that a text is never lost in silence.
FLAGS = {
    "add": ("decision", "decider"),
    "ready": ("commit", "where"),
    "wait": ("why", "bigger"),
    "go": (),
    "approve": ("title", "bullet", "decider"),
    "drop": (),
    "list": (),
}


def main():
    ap = build()
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    for flag in ("decision", "decider", "commit", "where", "why", "bigger", "title", "bullet"):
        if getattr(a, flag) and flag not in FLAGS[a.verb]:
            ap.error(f"{a.verb} takes no {'second text' if flag == 'why' else '--' + flag}")
    _, folder = C.find_folder(a.release, a.owner, a.root)

    if a.verb == "list":
        word = a.what or "open"
        if word not in OPEN + CLOSED + ("open", "all"):
            C.die(f"bad word '{word}': open, all, {', '.join(OPEN + CLOSED)}")
        found = [i for i in load(folder) if word in ("all", i["status"]) or (word == "open" and i["status"] in OPEN)]
        print("\n".join(line(i) for i in found) or "none")
        return

    lock_path = C.lock_file(folder).with_name(".quick.lock")
    with open(lock_path, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        items = load(folder)
        if a.verb == "add":
            if a.decision and not D_RE.match(a.decision):
                C.die(f"bad --decision '{a.decision}', expected like D14")
            item = {"id": f"K{max([int(i['id'][1:]) for i in items], default=0) + 1}",
                    "text": one_line(a.what, "change"), "status": "building", "decider": a.decider or "you",
                    "added": datetime.now().strftime("%Y-%m-%d %H:%M")}
            if a.decision:
                item["decision"] = a.decision
            items.append(item)
        else:
            item = next((i for i in items if i["id"] == a.what), None)
            if item is None:
                C.die(f"no quick item '{a.what}'; {a.verb} takes an id like K3 (run/quick.py {a.release} list all)")
            if item["status"] in CLOSED:
                C.die(f"{item['id']} is {item['status']} already: add a new item for a new change")
            if a.verb == "ready":
                if not SHA_RE.match(a.commit or ""):
                    C.die("ready needs --commit <sha>, the commit that holds the change")
                item.update(status="ready", commit=a.commit, where=one_line(a.where, "--where"))
            elif a.verb == "wait":
                item.update(status="waits", why=one_line(a.why, "reason"), bigger=a.bigger)
            elif a.verb == "go":
                item["status"] = "building"
            elif a.verb == "drop":
                item["status"] = "dropped"
            else:
                if item["status"] != "ready":
                    C.die(f"{item['id']} is {item['status']}, not ready: approve comes after its ready call")
                approve(a, folder, items, item)
            if item["status"] != "waits":
                item.pop("why", None)
                item.pop("bigger", None)
        save(folder, items)
    print(item["id"] if a.verb == "add" else line(item))


if __name__ == "__main__":
    main()
