#!/usr/bin/env python3
"""Allocate the next D or Q id of a release and file the item under it, so two sessions
on one checkout never pick the same number.

Usage: python3 -I queue/item.py <release> D|Q "<title>" [--source Q<n>] [--option <n>]
       [--decider you|lead|agent] [--bullet "<text>"] [--new-round] [--owner X] [--root PATH]
       python3 -I queue/item.py <release> --move Q<n> Open|Later|Dropped|Autofix|to-do|backlog|archived|done
       [--decider you|lead|agent]
       python3 -I queue/item.py <release> --fact Q<n> "<text>"
       python3 -I queue/item.py <release> --depends Q<n> "<Q ids>"
       python3 -I queue/item.py <release> --lookup Q<n> on|off

Under an exclusive lock on <release folder>/status/data/.ids.lock, re-reading the files right
before the write. The queue keeps each item in queue/Q<n>-<slug>.md and queue.md as a list the
script writes again after each change (lib/queue.py):

- Q: a new item file with "status: to-do", the title and the --bullet text under "## Notes";
  <n> is one above every item file and every line of queue.md.
- --fact: one bullet at the end of "## Notes"; no other line of the file changes.
- --move: "status" set to the word, in any case: to-do or Open, backlog or Later, archived or
  Dropped, done or Autofix (lib/queue.py move_status). Every --move removes "decision", "option"
  and "decider" first. A move that closes the item needs --decider and is refused without it,
  before anything is written: archived (Dropped) takes you or lead, done (Autofix) takes agent;
  the item gets "decider: <word>". to-do and backlog need no --decider and write none.
- D: a decision file of its own (lib/decisions.py). D needs --decider you, lead or agent on every
  call and is refused without it before anything is written (D --source takes you or lead only:
  a decided item is closed by you or lead). It writes decisions/D<n>-<slug>.md with "status:
  to-do", "decider" and, with --source, "source"; the title line; the --bullet line as the body.
  <n> is one above the highest decision file; the slug is the rule of a queue item file. The
  round goes to status/data/status.json, "decisions.D<n>.round" (lib/status.py set_decision): the
  highest round of the release (1 when none), the next one with --new-round. With --source, the
  item gets "status: done", "decision: D<n>" (an item already decided keeps the highest decision
  number), "decider" and, with --option, "option: <n>". An option number the item's
  "## Options:" does not have is refused before anything is written; --option needs --source.
- --depends Q<n> "Q14, Q15" replaces the "depends_on" line of Q<n>; an empty text removes it.
  Refused, before anything is written: an id that is not a queue item id, an id with no item
  file, the item itself, a ring of items that wait for each other.
- --lookup Q<n> on writes the line "lookup: running" into the front matter of the item (D44): the
  lead's lookup agent runs for it, and the page shows "lookup runs"; --lookup Q<n> off removes it.
  A repeat call writes nothing more. A done, backlog or archived item is refused before anything
  is written. A call that closes an item (D --source, --move to done, backlog or archived) removes
  the line.

After every command the blocked check (lib/queue.py settle) sets "blocked" or "to-do" on each
to-do or blocked item from what it waits for, the status rule runs on every decision file and
decisions.md is written as a list (lib/decisions.py sync_files), and queue.md is written when it
is not in step; then the page and dashboard data written again. It makes no commit (D38): the
files stay written until the next sync (status/sync.py <release>). Prints the id alone, e.g. Q11.
"""
import argparse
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
SOURCE_RE = re.compile(r"^Q\d+$")
die = C.die


class _Once(argparse.Action):
    def __call__(self, parser, ns, value, option_string=None):
        if getattr(ns, self.dest) is not None:
            parser.error(f"{option_string} is given twice: one bullet per card, add more with --fact")
        setattr(ns, self.dest, value)


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    'queue/item.py v0.9.x Q "The sidebar has no shortcut" --bullet "Owner: add one."',
    "queue/item.py v0.9.x --move Q12 Later",
]


def main():
    ap = C.Parser(examples=EXAMPLES,
        usage='queue/item.py <release> D|Q "<title>" [--source Q<n>] [--option <n>] [--decider W] [--bullet "<text>"] [--new-round] | '
              '<release> --move Q<n> Open|Later|Dropped|Autofix|to-do|backlog|archived|done [--decider W] | <release> --fact Q<n> "<text>" | '
              '<release> --depends Q<n> "<Q ids>" | <release> --lookup Q<n> on|off [--owner X] [--root PATH]'
    )
    ap.add_argument("release")
    ap.add_argument("kind", nargs="?")
    ap.add_argument("title", nargs="?")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    ap.add_argument("--source")
    ap.add_argument("--option", help="the number of the option the owner picked (D --source)")
    ap.add_argument("--decider", help="you, lead or agent, who closed the item (--move Dropped|Autofix, D --source); "
                    "who made the call (every D)")
    ap.add_argument("--bullet", action=_Once)
    ap.add_argument("--move", nargs=2, metavar=("Q<n>", "LANE"))
    ap.add_argument("--fact", nargs=2, metavar=("Q<n>", "TEXT"))
    ap.add_argument("--depends", nargs=2, metavar=("Q<n>", "IDS"), help='the items Q<n> waits for, "Q14, Q15"')
    ap.add_argument("--lookup", nargs=2, metavar=("Q<n>", "on|off"), help="on while the lead's lookup agent runs for Q<n>")
    ap.add_argument("--new-round", action="store_true")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    card_op = a.move or a.fact or a.depends or a.lookup
    if a.lookup and (a.move or a.fact or a.depends):
        die("--lookup is a separate call")
    if sum(1 for x in (a.move, a.fact, a.depends) if x) > 1:
        die("--move, --fact and --depends are separate calls")
    if card_op:
        if a.kind or a.title or a.source or a.bullet or a.new_round or a.option:
            if a.lookup:
                die("--lookup takes only a Q id and on or off")
            die("--move, --fact and --depends take only a Q id and a lane or a text")
        if a.lookup and a.lookup[1] not in ("on", "off"):
            die(f"bad --lookup word '{a.lookup[1]}': on or off")
        if a.lookup and a.decider is not None:
            die("--lookup takes no --decider")
        if not SOURCE_RE.match(card_op[0]):
            die(f"bad id '{card_op[0]}', expected like Q3")
        if a.move and C.load("lib/queue").move_status(a.move[1]) is None:
            die(f"bad lane '{a.move[1]}': Open, Later, Dropped or Autofix, or to-do, backlog, archived or done "
                "(Decided only through D --source)")
    else:
        if a.kind not in ("D", "Q"):
            die(f"bad kind '{a.kind}': the kinds are D and Q")
        if a.kind == "Q" and (a.source or a.new_round or a.option):
            die("--source, --option and --new-round are for a D item")
        if a.option is not None and not re.fullmatch(r"[1-9]\d*", a.option):
            die(f"bad option '{a.option}', expected a number like 2")
        if a.option is not None and not a.source:
            die("--option needs --source: it is the option picked on that item")
        if not (a.title or "").strip():
            die("empty title")
        if a.source and not SOURCE_RE.match(a.source):
            die(f"bad source '{a.source}', expected like Q3")
    if a.decider is not None and a.decider not in C.load("lib/queue").DECIDERS:
        die(f"bad decider '{a.decider}': you, lead or agent")
    title = (a.title or "").strip()
    fact = a.fact[1] if a.fact else ""
    for label, val in (("title", title), ("bullet", a.bullet or ""), ("fact", fact)):
        if "\n" in val:
            die(f"{label} must be one line")
        if "\u2014" in val:
            die(f"{label} contains an em dash")

    root, folder = C.find_folder(a.release, a.owner, a.root)
    items(a, root, folder, C.load("lib/queue"), C.load("lib/decisions"), card_op, title, fact)


def items(a, root, folder, Q, dc, card_op, title, fact):
    """The commands (item files, lib/queue.py; decision files, lib/decisions.py)."""
    closes = None  # the status a --move closes the item with, which needs --decider
    if a.move:
        word = Q.move_status(a.move[1])
        closes = word if word in Q.CLOSERS else None
        want = Q.CLOSERS.get(closes, ())
        if closes and a.decider is None:
            die(f"--move {a.move[0]} {a.move[1]} needs --decider {' or --decider '.join(want)}")
        if closes and a.decider not in want:
            die(f"--decider {a.decider} cannot close {a.move[0]} as {closes}: "
                f"{'an archived item is closed by you or lead' if closes == 'archived' else 'a done item with no decision is closed by agent'}")
    if a.kind == "D" and a.decider is None:
        die("D needs --decider you, lead or agent: who made the call (nothing was written)")
    if a.source and a.decider is None:
        die(f"D --source {a.source} needs --decider you or lead")
    if a.source and a.decider not in Q.DECISION_DECIDERS:
        die(f"--decider {a.decider} cannot close {a.source} with a decision: a decided item is closed by you or lead")
    deps = Q.split_ids(a.depends[1]) if a.depends else []
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        written = []
        if card_op:
            ident = card_op[0]
            item = Q.find(folder, int(ident[1:]))
            if item is None:
                die(f"{ident} is not in {folder / Q.QUEUE_DIR}")
            if a.depends:
                why = Q.check_depends(folder, int(ident[1:]), deps)
                if why:
                    die(why)
                new = Q.set_front(item["text"], depends_on=", ".join(deps))
            elif a.lookup:
                if item["status"] in Q.LOOKUP_CLOSED:
                    die(f"{ident}: {item['status']}, closed: a lookup is marked only on an open item; nothing written")
                new = Q.set_front(item["text"], **{Q.LOOKUP_KEY: Q.LOOKUP_VALUE if a.lookup[1] == "on" else None})
            elif a.move:
                word = Q.move_status(a.move[1])
                gone = None if word in Q.LOOKUP_CLOSED else item["lookup"]
                new = Q.set_front(item["text"], status=word, decision=None, option=None,
                                  decider=a.decider if closes else None, **{Q.LOOKUP_KEY: gone})
            else:
                new = Q.add_note(item["text"], fact)
            if new != item["text"]:
                Q.write_item(item["path"], new)
                written.append(item["path"])
        elif a.kind == "Q":
            ident = f"Q{Q.next_number(folder)}"
            path = Q.item_path(folder, int(ident[1:]), title)
            if path.exists():
                die(f"refusing to overwrite {path}")
            Q.write_item(path, Q.new_item(int(ident[1:]), title, a.bullet))
            written.append(path)
        else:
            item = Q.find(folder, int(a.source[1:])) if a.source else None
            if a.source and item is None:
                die(f"{a.source} is not in {folder / Q.QUEUE_DIR}")
            if a.option is not None:
                keys = [o["key"] for o in Q.options(item["text"])]
                if a.option not in keys:
                    die(f"{a.source} has no option {a.option}: its options are "
                        f"{', '.join(keys) if keys else 'not written yet (no ## Options: section)'}")
            cards = dc.file_cards(folder)
            ident = f"D{dc.highest(cards) + 1}"
            path = dc.new_path(folder, int(ident[1:]), title)
            if path.exists():
                die(f"refusing to overwrite {path}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(dc.new_text(int(ident[1:]), title, a.decider, a.source, a.bullet), encoding="utf-8")
            written += [path, C.load("lib/status").set_decision(
                folder, ident, round=dc.next_round(cards, a.new_round))]
            if item is not None:
                closed = "done"
                m = re.match(r"^D(\d+)$", item["decision"]) if item["status"] == closed else None
                old = int(m.group(1)) if m else None
                if old and old > int(ident[1:]):
                    print(f"{a.source} keeps D{old}", file=sys.stderr)
                    new = Q.set_front(item["text"], status=closed, decider=item["decider"] or a.decider,
                                      **{Q.LOOKUP_KEY: None})
                else:
                    new = Q.set_front(item["text"], status=closed, decision=ident, option=a.option,
                                      decider=a.decider, **{Q.LOOKUP_KEY: None})
                if new != item["text"]:
                    Q.write_item(item["path"], new)
                    written.append(item["path"])

        written += [p for p in Q.settle(folder) if p not in written]
        moved = dc.sync_file(folder)
        if moved:
            print(f"decisions.md lanes synced: {dc.moved_text(moved)}", file=sys.stderr)
        queue = folder / C.QUEUE_MD
        if not Q.list_in_step(folder):
            Q.write_list(folder)
            written.append(queue)
        if a.kind == "D":  # status.data.js gets the round
            C.load("lib/status").write_page_data(folder)
        else:
            Q.write_data(folder)
        fcntl.flock(lock, fcntl.LOCK_UN)
    print(ident)


if __name__ == "__main__":
    main()
