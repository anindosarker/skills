#!/usr/bin/env python3
"""One command for each step of the lead (D49): post an item, record a decision, compose an epic,
the go of an epic, the report of a done epic. The lead gives the judged parts one time, as flags
and on stdin; the verb runs the small scripts of today in their fixed order, as subprocesses (the
way run/go.py runs its steps), so every check and every refusal of those scripts holds.

Usage: python3 -I lead/step.py <release> post [Q<n> | --title "<title>" [--bullet "<remark>"]]
           [--fact "<text>"]... [--new] < the two sections
       python3 -I lead/step.py <release> record Q<n> --decider you|lead [--option <n>]
           [--title "<title>"] [--fact "<text>"]... [--files "a, b"] [--new-round] [--close | --backlog]
           [--compose [--go] --from <lead>] [--new] < the body
       python3 -I lead/step.py <release> compose <D ids> [--epic E<n>] [--go] --from <lead>
           [--note "<text>"] [--new]
       python3 -I lead/step.py <release> go E<n> --from <lead> [--new]
       python3 -I lead/step.py <release> done E<n> [--blocked]
       Every verb also takes [--owner X] [--root PATH].

post: files the item with queue/item.py Q when --title is given (post Q<n> stores an item that
exists); queue/item.py --fact for each --fact; writes "## Details" and "## Options:" from stdin
into the item file (stdin holds the item as posted in chat, from the line "## Details" to the end
of the last option; a "Say:" block after it is left out); status/status.py render;
status/waits.py --skip Q<n>. The two sections of the file are replaced; the front matter, the
title and "## Notes" stay as they are. Stdin without one of the two headings writes nothing.
Prints the Q id, the path of the item file, the Waits for you line.

record: queue/item.py --fact for each --fact; queue/item.py D "<title>" --source Q<n> with the
option, the decider and --new-round when given (the first decision of a triage); writes the body of
the decision file; epics/overlap.py D<m> --files with --files; decisions/close.py with --close or
--backlog; status/status.py render; the steps of compose with --compose; epics/overlap.py;
queue/next.py; status/waits.py --skip <the next item>. With --option and nothing on stdin the body
is the bullets of that option, word for word, and the title is the title of the option without
"Recommended:"; a body on stdin and --title replace them. Prints the D id, the path of the decision
file, the blocks of epics/overlap.py, "Next:" with the path and the text of the next item or "Next:
none", the Waits for you line.

compose: epics/new.py E<n> <D ids> (--go when given); epics/new.py E<n> --note with --note;
run/runner.sh fork <release> E<n> "<D ids>" --from <lead>; status/waits.py. With no --epic the
epic is the next epic stub (the epic file with no row, which run/go.py wrote ahead), else the
number after the highest epic file. Prints "Epic set: E<n>", one line "- D<n> <title>" for each
decision, the line of runner.sh fork (the spec writer window), the Waits for you line.

go: run/go.py E<n> --from <lead>; queue/next.py; status/waits.py. Prints the line of run/go.py,
"Started: E<n>, specs <numbers>, <count> milestones", "Next:", the Waits for you line.

done: reads the status of each milestone of the epic (status/data/status.json) and the lines under
"## Attention" and "## Notes" of their trackers; queue/next.py; epics/overlap.py;
status/waits.py --held; status/waits.py --new. Prints "E<n>: done" (or "E<n>: blocked" with
--blocked, for a BLOCKED line), one line for each milestone with its status and its merge commit,
the tracker lines, "Next:", the blocks of epics/overlap.py, the held block, the Waits for you line
and its "new:" lines, and one "Push:" line: "<release>: E<n> done" (or blocked) and each "new:"
entry joined by " · ", under 200 characters, ending with "· more in chat" when a part does not
fit. The lead sends the push with its own tool; the script sends nothing.

--new is given to status/waits.py in a turn the owner did not start; done always uses it. The
Waits for you line is what status/waits.py prints, unchanged, at the end of the output; when it
prints nothing, the verb prints no such line.

A step that fails stops the verb with one line "<verb> stopped at step <i> (<name>): <the error
of the script>", then one line that says what is written already and which command does the
rest. Nothing is rolled back; the exit status is 1. runner.sh is scripts/run/runner.sh, or the
path in the environment variable EXPEDITION_RUNNER_SH (a check points it at a stub). The script
makes no commit, sends no push and decides nothing.
"""
import fcntl
import importlib.util
import json
import os
import re
import subprocess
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
die = C.die
Q_RE = re.compile(r"^Q\d+$")
D_RE = re.compile(r"^D(\d+)$")
E_RE = re.compile(r"^E(\d+)$")
# The push of the done report stays under 200 characters (reference/discuss.md, Push): a phone
# shows about that much of a notification.
PUSH_MAX = 200
MORE = " · more in chat"
DETAILS, OPTIONS = "## Details", "## Options:"

EXAMPLES = {
    "post": 'lead/step.py v0.9.x post --title "The sidebar has no shortcut" --bullet "Owner: add one." < Q12-post.md',
    "record": 'lead/step.py v0.9.x record Q12 --option 1 --decider you --fact "Owner: as in the editor." < /dev/null',
    "compose": "lead/step.py v0.9.x compose D14 D15 --go --from Exp-0.9-L1",
    "go": "lead/step.py v0.9.x go E3 --from Exp-0.9-L1",
    "done": "lead/step.py v0.9.x done E3",
}
USAGES = {
    "post": 'lead/step.py <release> post [Q<n> | --title "<title>" [--bullet "<remark>"]] [--fact "<text>"]... [--new] '
            '[--owner X] [--root PATH] < the two sections',
    "record": 'lead/step.py <release> record Q<n> --decider you|lead [--option <n>] [--title "<title>"] [--fact "<text>"]... '
              '[--files "a, b"] [--new-round] [--close | --backlog] [--compose [--go] --from <lead>] [--new] [--owner X] [--root PATH] < the body',
    "compose": 'lead/step.py <release> compose <D ids> [--epic E<n>] [--go] --from <lead> [--note "<text>"] [--new] '
               '[--owner X] [--root PATH]',
    "go": "lead/step.py <release> go E<n> --from <lead> [--new] [--owner X] [--root PATH]",
    "done": "lead/step.py <release> done E<n> [--blocked] [--owner X] [--root PATH]",
}


class Stop(Exception):
    pass


def last_line(r):
    """The line of a failed script that says why: its last "error:" line, else its last line."""
    lines = [l for l in (r.stderr or "").splitlines() + (r.stdout or "").splitlines() if l.strip()]
    err = [l for l in lines if l.startswith("error:")]
    return (err or lines or [f"exit {r.returncode}"])[-1].removeprefix("error: ")


def one_line(value, what):
    """value when it is one line with no em dash, else die before anything is written."""
    if "\n" in value:
        die(f"{what} must be one line; nothing written")
    if "\u2014" in value:
        die(f"{what} contains an em dash; nothing written")
    return value


def read_stdin():
    """The text on stdin, "" when stdin is a terminal or empty."""
    if sys.stdin is None or sys.stdin.isatty():
        return ""
    return sys.stdin.read()


class Step:
    """The run of one verb: the steps it ran, the scripts it calls, the stop on a failure."""

    def __init__(self, verb, release, root, folder, owner):
        self.verb, self.release, self.root, self.folder, self.owner = verb, release, root, folder, owner
        self.runner = os.environ.get("EXPEDITION_RUNNER_SH") or str(C.SCRIPTS / "run" / "runner.sh")
        self.i = 0
        self.written = []  # what the steps that ran have written, in words
        self.rest = []     # (name, command) of each step not run yet, for the stop line

    def cmd(self, name, *args):
        return f"{name} {self.release} " + " ".join(f'"{a}"' if (" " in a or not a) else a for a in args)

    def script(self, step, name, *args, wrote=None, ok=(0,)):
        """Run scripts/<name> <release> <args> --owner --root; its stdout. A return code outside
        ok stops the verb."""
        self.i += 1
        r = subprocess.run([sys.executable, "-I", str(C.SCRIPTS / name), self.release, *args,
                            "--owner", self.owner, "--root", str(self.root)],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if r.returncode not in ok:
            self.stop(step, last_line(r), self.cmd(name, *args))
        if r.stderr.strip():
            sys.stderr.write(r.stderr)
        if wrote:
            self.written.append(wrote)
        return r.stdout

    def runner_sh(self, step, *args, wrote=None):
        self.i += 1
        cmd = [self.runner, *args] if os.access(self.runner, os.X_OK) else ["bash", self.runner, *args]
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if r.returncode:
            shown = "run/runner.sh " + " ".join(f'"{a}"' if " " in a else a for a in args)
            self.stop(step, last_line(r), shown)
        if wrote:
            self.written.append(wrote)
        return r.stdout

    def own_step(self, step, fn, wrote=None):
        """A step this script does itself (a write of a section or a body)."""
        self.i += 1
        try:
            out = fn()
        except Stop as e:
            self.stop(step, str(e), "")
        if wrote:
            self.written.append(wrote)
        return out

    def stop(self, step, why, command):
        print(f"{self.verb} stopped at step {self.i} ({step}): {why}", file=sys.stderr)
        done = ", ".join(self.written) or "nothing"
        rest = f"{command}, then the steps after it" if command else \
            "fix the cause, then run the steps after it by hand"
        print(f"Written already: {done}. The rest: {rest}.", file=sys.stderr)
        sys.exit(1)

    def waits(self, *flags):
        return self.script("waits", "status/waits.py", *flags)


# --- reading and writing the item and decision files ---

def item_block(text):
    """The "## Details" and "## Options:" sections from the text on stdin: the lines from the
    "## Details" heading to the end of the last option, without a "Say:" block after it. Dies,
    writing nothing, when a heading is missing."""
    lines = text.replace("\r\n", "\n").split("\n")
    heads = {l.strip(): i for i, (l, inside) in enumerate(C.fence_flags("\n".join(lines)))
             if not inside and l.startswith("## ")}
    missing = [h for h in (DETAILS, OPTIONS) if h not in heads]
    if missing:
        die(f"stdin has no {' and no '.join(repr(h) for h in missing)} heading: give the item as posted, "
            f"from the line {DETAILS} to the end of the last option; nothing written")
    if heads[OPTIONS] < heads[DETAILS]:
        die(f"stdin has {OPTIONS} before {DETAILS}: give {DETAILS} first; nothing written")
    block = lines[heads[DETAILS]:]
    for i, (line, inside) in enumerate(C.fence_flags("\n".join(block))):
        if not inside and i > heads[OPTIONS] - heads[DETAILS] and re.match(r"^\**Say:", line):
            block = block[:i]
            break
    return "\n".join(block).strip("\n")


def put_sections(text, block):
    """The item text with its "## Details" and "## Options:" sections replaced by block; the front
    matter, the title, "## Notes" and every other section stay as they are. The block goes where
    the first of the two sections was, else at the end of the file."""
    lines = text.rstrip("\n").split("\n")
    flags = list(C.fence_flags("\n".join(lines)))
    spans, at = [], None
    for i, (line, inside) in enumerate(flags):
        if inside or not line.startswith("## "):
            continue
        if line.strip() in (DETAILS, OPTIONS, "## Options", "## Details:"):
            end = next((j for j in range(i + 1, len(lines)) if not flags[j][1] and lines[j].startswith("## ")), len(lines))
            spans.append((i, end))
    for i, end in reversed(spans):
        del lines[i:end]
        at = i
    if at is None:
        while lines and not lines[-1].strip():
            lines.pop()
        return "\n".join(lines) + "\n\n" + block + "\n"
    head, tail = lines[:at], lines[at:]
    while head and not head[-1].strip():
        head.pop()
    out = "\n".join(head) + "\n\n" + block + "\n"
    return out + ("\n" + "\n".join(tail).strip("\n") + "\n" if "".join(tail).strip() else "")


def put_body(text, body):
    """The decision file text with the body after its title line replaced by body."""
    lines = text.split("\n")
    m = re.match(r"\A---\n.*?\n---\n", text, re.S)
    start = m.group(0).count("\n") if m else 0
    title = next((i for i in range(start, len(lines)) if lines[i].startswith("# ")), None)
    if title is None:
        raise Stop("the decision file has no title line")
    return "\n".join(lines[:title + 1]) + "\n\n" + body.strip("\n") + "\n"


def write_locked(folder, path, text):
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path.write_text(text, encoding="utf-8")
        fcntl.flock(lock, fcntl.LOCK_UN)


def next_line(out):
    """The "Next:" lines from the output of queue/next.py."""
    out = out.rstrip("\n")
    return "Next: none" if out.strip() == "none" else f"Next: {out}"


def next_id(out):
    first = out.split("\n", 1)[0].strip()
    m = re.search(r"/(Q\d+)-[^/]*\.md$", first)
    return m.group(1) if m else None


def emit(*parts):
    for p in parts:
        if p and p.strip():
            print(p.rstrip("\n"))


# --- the verbs ---

def post(s, a):
    Q = C.load("lib/queue")
    if bool(a.item) == bool(a.title):
        s.parser.error("give Q<n> or --title, not both and not neither")
    if a.bullet and not a.title:
        s.parser.error("--bullet goes with --title: it is the first note of a new item")
    for f in a.fact:
        one_line(f, "--fact")
    if a.title:
        one_line(a.title, "--title")
        one_line(a.bullet or "", "--bullet")
    block = item_block(read_stdin())
    if a.item:
        if Q.find(s.folder, int(a.item[1:])) is None:
            die(f"{a.item} is not in {s.folder / Q.QUEUE_DIR}; nothing written")
        ident = a.item
    else:
        args = ["Q", a.title] + (["--bullet", a.bullet] if a.bullet else [])
        ident = s.script("file", "queue/item.py", *args, wrote="the item file").strip()
    num = int(ident[1:])
    for f in a.fact:
        s.script("fact", "queue/item.py", "--fact", ident, f, wrote=f"a note of {ident}")
    path = Q.find(s.folder, num)["path"]

    def store():
        write_locked(s.folder, path, put_sections(C.read(path), block))

    s.own_step("sections", store, wrote=f"the two sections of {ident}")
    s.script("render", "status/status.py", "render", wrote="the dashboard page")
    w = s.waits("--skip", ident, *(["--new"] if a.new else []))
    emit(ident, str(path), w)


def option_of(Q, ident, text, key):
    """The option key of the item text, or die, writing nothing, with the options it has."""
    opts = Q.options(text)
    for o in opts:
        if o["key"] == key:
            return o
    die(f"{ident} has no option {key}: its options are "
        f"{', '.join(o['key'] for o in opts) if opts else 'not written yet (no ## Options: section)'}; nothing written")


def record(s, a):
    Q = C.load("lib/queue")
    if a.go and not a.compose:
        s.parser.error("--go goes with --compose")
    if a.compose and not a.lead:
        s.parser.error("--compose needs --from <lead>")
    if a.option is not None and not re.fullmatch(r"[1-9]\d*", a.option):
        s.parser.error(f"bad option '{a.option}', expected a number like 2")
    for f in a.fact:
        one_line(f, "--fact")
    item = Q.find(s.folder, int(a.item[1:]))
    if item is None:
        die(f"{a.item} is not in {s.folder / Q.QUEUE_DIR}; nothing written")
    body = read_stdin().strip("\n")
    opt = None
    if a.option is not None:
        opt = option_of(Q, a.item, item["text"], a.option)
    title = a.title or (opt["title"] if opt else "")
    if not body.strip():
        body = opt["body"] if opt else ""
    if not body.strip():
        die(f"record {a.item} needs --option <n> or the body of the decision on stdin; nothing written")
    if not title.strip():
        die(f"record {a.item} needs --title \"<title>\" or --option <n>; nothing written")
    one_line(title, "the title")
    if "\u2014" in body:
        die("the body contains an em dash; nothing written")
    for f in a.fact:
        s.script("fact", "queue/item.py", "--fact", a.item, f, wrote=f"a note of {a.item}")
    args = ["D", title, "--source", a.item, "--decider", a.decider] + (["--option", a.option] if a.option else []) \
        + (["--new-round"] if a.new_round else [])
    ident = s.script("decision", "queue/item.py", *args, wrote="the decision file").strip().split("\n")[-1]
    dc = C.load("lib/decisions")
    path = dc.new_path(s.folder, int(ident[1:]), title)
    if not path.is_file():
        path = next(iter(sorted((s.folder / "decisions").glob(f"{ident}-*.md"))), path)

    def write_body():
        if not path.is_file():
            raise Stop(f"{path} missing")
        write_locked(s.folder, path, put_body(C.read(path), body))

    s.own_step("body", write_body, wrote=f"the body of {ident}")
    out = []
    if a.files is not None:
        out.append(s.script("files", "epics/overlap.py", ident, "--files", a.files,
                            wrote=f"the files of {ident}", ok=(0, 1)))
    if a.close or a.backlog:
        out.append(s.script("close", "decisions/close.py", ident, *(["--backlog"] if a.backlog else []),
                            wrote=f"{ident} closed"))
    s.script("render", "status/status.py", "render", wrote="the dashboard page")
    emit(ident, str(path), *out)
    if a.compose:
        compose_steps(s, [ident], None, a.go, a.lead, None)
    ready = s.script("overlap", "epics/overlap.py")
    nxt = s.script("next", "queue/next.py")
    skip = next_id(nxt)
    w = s.waits(*(["--skip", skip] if skip else []), *(["--new"] if a.new else []))
    emit(ready, next_line(nxt), w)


def next_stub(own, folder):
    """The number of the next epic stub: the lowest epic file with no row in its table, else the
    number after the highest epic file (1 when there is none)."""
    nums = own.epic_numbers(folder)
    for n in sorted(nums):
        rows, _ = own.read_table(own.read(own.epic_path(folder, n)))
        if not rows:
            return n
    return max(nums, default=0) + 1


def compose_steps(s, ids, epic, go, lead, note):
    """The steps of compose; prints Epic set, the decision lines and the fork line."""
    own = C.load("lib/ownership")
    n = int(E_RE.match(epic).group(1)) if epic else next_stub(own, s.folder)
    e = f"E{n}"
    s.script("epic file", "epics/new.py", e, *ids, *(["--go"] if go else []),
             wrote=f"the epic file {own.EPICS_DIR}/{e}.md (its rows{', go: given' if go else ''})")
    if note:
        s.script("note", "epics/new.py", e, "--note", note, wrote=f"the note in {e}.md")
    titles = own.decision_titles(s.folder)
    fork = s.runner_sh("fork", "fork", s.release, e, " ".join(ids), "--from", lead,
                       wrote="the spec writer window")
    emit(f"Epic set: {e}", *[f"- {d} {titles.get(int(d[1:]), '')}".rstrip() for d in ids], fork)
    return e


def compose(s, a):
    ids = [x.strip() for v in a.ids for x in v.split(",") if x.strip()]
    if not ids or any(not D_RE.match(i) for i in ids):
        s.parser.error(f"bad decision ids '{' '.join(a.ids)}', expected like D14 D15")
    if a.epic and not E_RE.match(a.epic):
        s.parser.error(f"bad epic '{a.epic}', expected like E3")
    if a.note is not None:
        one_line(a.note, "--note")
    compose_steps(s, ids, a.epic, a.go, a.lead, a.note)
    emit(s.waits(*(["--new"] if a.new else [])))


def milestones_of(folder, e):
    p = folder / C.STATUS_FILE
    data = json.loads(C.read(p)) if p.is_file() else {}
    return [m for m in data.get("milestones", []) if m.get("epic") == e]


def go(s, a):
    if not E_RE.match(a.epic):
        s.parser.error(f"bad epic '{a.epic}', expected like E3")
    line = s.script("go", "run/go.py", a.epic, "--from", a.lead, wrote=f"the go of {a.epic}")
    ms = milestones_of(s.folder, a.epic)
    specs = sorted({m["spec"] for m in ms}, key=C.num_key)
    m = re.search(r" go: specs ([^;]*);", line)
    shown = m.group(1) if m else ", ".join(specs)
    nxt = s.script("next", "queue/next.py")
    w = s.waits(*(["--new"] if a.new else []))
    emit(line, f"Started: {a.epic}, specs {shown}, {len(ms)} milestones", next_line(nxt), w)


def tracker_lines(folder, mid):
    """The lines under "## Attention" and "## Notes" of the tracker of milestone mid."""
    p = folder / C.TRACKERS_DIR / f"{mid}-tracker.md"
    if not p.is_file():
        return []
    out, keep = [], False
    for line, inside in C.fence_flags(C.read(p)):
        if not inside and line.startswith("## "):
            keep = line.strip().rstrip(":") in ("## Attention", "## Notes")
            if keep:
                out.append(f"{mid} {line.strip()}")
            continue
        if keep and line.strip():
            out.append(line.rstrip())
    return out if any(not l.startswith(f"{mid} ## ") for l in out) else []


def push_line(release, head, new):
    """The push text: "<release>: <head>" and each new entry joined by " · ", under PUSH_MAX
    characters; parts that do not fit are left out and the text ends with "· more in chat"."""
    text = f"{release}: {head}"
    left = list(new)
    while left:
        cand = f"{text} · {left[0]}"
        rest = len(left) > 1
        if len(cand) + (len(MORE) if rest else 0) >= PUSH_MAX:
            return text + MORE
        text = cand
        left.pop(0)
    return text


def done(s, a):
    if not E_RE.match(a.epic):
        s.parser.error(f"bad epic '{a.epic}', expected like E3")
    word = "blocked" if a.blocked else "done"
    ms = sorted(milestones_of(s.folder, a.epic), key=lambda m: (C.num_key(m.get("spec")), m.get("number") or 0))
    if not ms:
        die(f"{a.epic} has no milestone in {s.folder / C.STATUS_FILE}: is it the epic of the DONE line?")
    lines = [f"{a.epic}: {word}"]
    for m in ms:
        extra = f", {m['reason']}" if m.get("reason") and m.get("status") != "done" else ""
        lines.append(f"- {m['id']}: {m.get('status', '')} {m.get('commit') or 'no merge commit'}{extra}")
    for m in ms:
        lines += tracker_lines(s.folder, m["id"])
    nxt = s.script("next", "queue/next.py")
    ready = s.script("overlap", "epics/overlap.py")
    held = s.waits("--held")
    w = s.waits("--new")
    new = [l[len("new: "):] for l in w.splitlines() if l.startswith("new: ")]
    emit("\n".join(lines), next_line(nxt), ready, held, w,
         "Push: " + push_line(s.release, f"{a.epic} {word}", new))


VERBS = {"post": post, "record": record, "compose": compose, "go": go, "done": done}


def build():
    ap = C.Parser(usage="lead/step.py <release> post|record|compose|go|done ...",
                  examples=[EXAMPLES[v] for v in VERBS],
                  description="One command for each step of the lead (D49).")
    ap.add_argument("release")
    sub = ap.add_subparsers(dest="verb", metavar="post|record|compose|go|done")
    sub.required = True
    subs = {}

    def verb(name, help_):
        p = sub.add_parser(name, usage=USAGES[name], examples=[EXAMPLES[name]], help=help_)
        p.add_argument("--owner")
        p.add_argument("--root", help="repository root (default: found from the cwd)")
        subs[name] = p
        return p

    p = verb("post", "file or store an item")
    p.add_argument("item", nargs="?", metavar="Q<n>")
    p.add_argument("--title")
    p.add_argument("--bullet")
    p.add_argument("--fact", action="append", default=[])
    p.add_argument("--new", action="store_true")

    p = verb("record", "record a decision from an item")
    p.add_argument("item", metavar="Q<n>")
    p.add_argument("--decider", required=True, choices=("you", "lead"))
    p.add_argument("--option")
    p.add_argument("--title")
    p.add_argument("--fact", action="append", default=[])
    p.add_argument("--files")
    p.add_argument("--new-round", action="store_true", help="the first decision of a triage: the next round")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--close", action="store_true")
    g.add_argument("--backlog", action="store_true")
    p.add_argument("--compose", action="store_true")
    p.add_argument("--go", action="store_true")
    p.add_argument("--from", dest="lead")
    p.add_argument("--new", action="store_true")

    p = verb("compose", "start an epic and its spec writer")
    p.add_argument("ids", nargs="+", metavar="D<n>")
    p.add_argument("--epic")
    p.add_argument("--go", action="store_true")
    p.add_argument("--from", dest="lead", required=True)
    p.add_argument("--note")
    p.add_argument("--new", action="store_true")

    p = verb("go", "the go of an epic")
    p.add_argument("epic", metavar="E<n>")
    p.add_argument("--from", dest="lead", required=True)
    p.add_argument("--new", action="store_true")

    p = verb("done", "the report of a done or blocked epic")
    p.add_argument("epic", metavar="E<n>")
    p.add_argument("--blocked", action="store_true")
    return ap, subs


def main():
    ap, subs = build()
    a, extra = ap.parse_known_args()
    if extra:
        subs[a.verb].error(f"unrecognized arguments: {' '.join(extra)}")
    if a.verb == "record" and not Q_RE.match(a.item):
        subs["record"].error(f"bad item '{a.item}', expected like Q12")
    if a.verb == "post" and a.item and not Q_RE.match(a.item):
        subs["post"].error(f"bad item '{a.item}', expected like Q12")
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    root = C.repo_root(a.root, a.release)
    owner = C.detect_owner(root, a.owner)
    folder = C.release_folder(root, owner, a.release)
    s = Step(a.verb, a.release, root, folder, owner)
    s.parser = subs[a.verb]
    VERBS[a.verb](s, a)


if __name__ == "__main__":
    main()
