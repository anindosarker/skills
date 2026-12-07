#!/usr/bin/env python3
"""Read-only status report for an expedition release folder.

Usage: python3 -I status/report.py <release> [--owner X] [--root PATH]

The next queue item: queue/next.py. The owner's progress reply: status/progress.py.

Layout: <release>-plan.md (## Goals and ## Deliverables only), plan/specs/NN-<slug>/NN-<slug>.md,
plan/epics/E<n>.md, decisions.md with decisions/, queue.md with queue/, status/index.html
(sprints/refresh.py), run/trackers/ (one per milestone, NN-<slug>-tracker.md). The ownership
facts come from lib/ownership.py compute, in memory.

Decisions (D9 and D16): "Decisions: <n> in decisions/", one row per decision file (id, citing
specs, its status line), "per status:" with the count per status word, and one line that counts
the files with no "decider" line and names decisions/decider.py (no gap: they were recorded
before the decisions were files). Its gaps, one line each with the fix: a status that is none of
the six words or differs from the status rule (sprints/refresh.py); a front matter line that is
none of the five, a decider that is not you, lead or agent, a replaced_by, epic or source that
names no decision file, epic file or queue item file (the line itself; a bad replaced_by or epic
line hides the status gap it causes); a file with no "# D<n>. <title>" line or whose number
differs from its file name (the file); a file the list lacks, a list line with no file, a list
that differs otherwise (sprints/refresh.py); a D id a spec cites and no file has. Two files with
one number end the report with the one line of lib/decisions.py decision_files. Under Epics a
decision is no longer editable in place once its status is archived.

Queue (lib/queue.py): the count per status word (to-do, blocked, done, backlog, archived), one
row per item with its citing specs and status; its gaps: an item file with no "# Q<n>." title or
a number that differs from its file name; a "status" outside those five words; a "decider" that
is not you, lead or agent, or a "decider" on an item that is not done or archived (a closed item
with no "decider" is no gap); a "decision" of a done item with no decision file; a "depends_on"
id that is not like Q14 or has no item file; an item that is not closed and waits for an
archived item; an item whose status differs from what the blocked check gives (fix:
sprints/refresh.py); a queue.md that differs from the list the files give; a duplicate number; a
citation of a missing item.
process.md (## P<n>) must exist with no placeholder left; (P<n>) citations must be defined.

Epics: the "epic" line of a decision file puts the decision in an epic. The summary lists
deciding (to-do and blocked), done with nothing to run (done, no epic line, not archived or
backlog), in E<n> (no milestone of the epic is past to-do), running (one is) and done (every
decision of the epic done). The grid rows come from status/data/status.json (lib/ownership.py
grid): an epic runs while a milestone of it there is not to-do, and a spec counts as built while
a milestone of it is in progress, blocked after a launch, or done. The stage line reports discuss
and run together ("Stage: discuss, run (E2, E3)"); a to-do item counts as discuss, never as a
stage of its own.
Also under Epics: the decisions still editable in place (no citing spec is built, not archived);
an unbuilt spec citing an archived decision; for each epic not done, its plan/epics/E<n>.md
missing or Notes bullets without "[ack HH:MM]" (only when the file has a ## Notes section); an
epic whose milestones have a sprint and no "starts:" value, or a value that is not S<number>;
while an epic runs, the next epic file missing. The epic files' "## Ownership" tables
(lib/ownership.py epic_gaps): an epic with grid rows whose file has no table, an unreadable
table, a spec of the epic with no row, a row file no milestone of its spec owns, a Sprint cell
that disagrees with the grid. Epics without an epic file are not flagged.

Gaps reported for the layout: a plan section other than Goals and Deliverables; a Deliverables
Scope cell over 120 characters; a spec with no milestone block, a task with no file or no
Verification box, no Acceptance line; milestones sprints/check.py would refuse (collision,
cycle); a milestone of an epic with no "sprint" in the status file (fix: sprints/refresh.py); a
"status:" line that differs from the status file. Ownership also prints each tagged epic's
critical path, computed on the fly. A release of a format lower than 2.2, and a folder older
than format 1.0, is refused with one line (lib/common.py release_folder).
After the "Release" line, when the release folder has uncommitted changes (a status change makes
no commit, D22): "Uncommitted: <n> file(s) in the release folder: the next launch or merge of a
milestone commits them"; no such line with a clean folder.

The roll over line of the runner (D72), last in the output, also after a report that stops: when
the session that runs the report (CLAUDE_CODE_SESSION_ID) is the "uuid" of a runner entry of the
registry (not the "lead" entry, not a fork; lib/sessions.py runner_of) and the context of the last
request of its transcript is over the limit: "Roll over due: <size in full thousands>k. Roll over
now." The limit is 300000 tokens, or EXPEDITION_RUNNER_ROLLOVER_AT (a value that is not a number:
one warning on stderr, and the default). The lead and a spec writer get no such line. No session
id, no entry, no transcript, a fault in the read or a size at or under the limit: no line, and the
report and its exit status are as without it.
A sub-agent of a runner (a builder or a reviewer of a Workflow) has the session id of the runner
and gets the same line: only the runner session acts on it, and a check that compares the output
of the report sets EXPEDITION_REGISTRY to a scratch file.
"""
import collections
import importlib.util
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
read, fence_flags, outside_fences, die = C.read, C.fence_flags, C.outside_fences, C.die
SPECS_DIR, EPICS_DIR, TRACKERS_DIR, QUEUE_MD = C.SPECS_DIR, C.EPICS_DIR, C.TRACKERS_DIR, C.QUEUE_MD
INDEX_HTML = C.INDEX_HTML

SPEC_RE = re.compile(r"^(\d{2}(?:\.\d+)?)-.+\.md$")
LIST = r"(\d+(?:\s*(?:,|and|to)\s*\d+)*)"
DEC_PAREN_RE = re.compile(r"\(decisions? " + LIST + r"\)")
DEC_BARE_RE = re.compile(r"\bdecision (\d+)(?![\d-])", re.I)
Q_SOURCE_RE = re.compile(r"Source:\s*(Q\d+(?:\s*(?:,|and)\s*Q\d+)*)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$")
GATES_LINE_RE = re.compile(r"^\s*-\s*Checks:")
PLAN_SECTIONS = ("Goals", "Deliverables")
# The roll over limit of a runner (D72): a session compacts by itself at about 367000 tokens (the
# runner Exp-2.1-R6 did at 367775 on 2026-12-02), and the roll over must come before that.
# EXPEDITION_RUNNER_ROLLOVER_AT sets another limit.
RUNNER_ROLLOVER_AT = 300000


num_key = C.spec_key


def expand(listing):
    nums = set()
    for chunk in re.split(r"\s*(?:,|and)\s*", listing):
        m = re.fullmatch(r"(\d+)\s*to\s*(\d+)", chunk.strip())
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            nums.update(range(min(a, b), max(a, b) + 1))
        elif chunk.strip().isdigit():
            nums.add(int(chunk.strip()))
    return nums


def cites(text, letter, legacy):
    """Numbers cited as (D7) or (D6, D7); legacy adds (decision N) forms."""
    nums = set()
    paren = re.compile(
        r"\(\s*(" + letter + r"\d+(?:\s*(?:,|and)\s*" + letter + r"\d+)*)\s*\)"
    )
    for m in paren.finditer(text):
        nums |= {int(n) for n in re.findall(letter + r"(\d+)", m.group(1))}
    if legacy:
        for m in DEC_PAREN_RE.finditer(text):
            nums |= expand(m.group(1))
        for m in DEC_BARE_RE.finditer(text):
            nums.add(int(m.group(1)))
    return nums


LIST_LINE_RE = re.compile(r"^- \[D(\d+)\]\(([^)]*)\)")
FILE_TITLE_RE = re.compile(r"^#\s+D(\d+)\.\s*\S")


def file_decision_table(folder, docs, extra=()):
    """The Decisions section: one row per decision file (id, citing specs, the status line), the count per status word, the
    decisions with no decider line, then the gaps of the files and of the list. Returns the cards
    (lib/decisions.py file_cards)."""
    dc = C.load("lib/decisions")
    cards = dc.file_cards(folder)
    print(f"Decisions: {len(cards)} in {dc.DECISIONS_DIR}/")
    texts = {num: read(p) for num, p in docs}
    texts.update(dict(extra))
    cited = {num: cites(t, "D", True) for num, t in texts.items()}
    rows = []
    for c in cards:
        citing = sorted((num for num, ci in cited.items() if c["num"] in ci), key=num_key)
        rows.append((f"D{c['num']}", ", ".join(citing) or "-", c["stored"] or "-"))
    if rows:
        w1 = max(len(r[0]) for r in rows) + 2
        w2 = max(len(r[1]) for r in rows) + 2
        for a, b, s in rows:
            print(f"  {a.ljust(w1)}{b.ljust(w2)}{s}")
    counts = collections.Counter(c["stored"] for c in cards)
    print("  per status: " + ", ".join(f"{w} {counts.get(w, 0)}" for w in dc.STATUS_WORDS))
    none = [c["num"] for c in cards if not c["front"].get("decider")]
    if none:
        many = len(none) > 1
        print(f"  {len(none)} decision{'s have' if many else ' has'} no decider line (recorded before the "
              f"file form): {', '.join(f'D{n}' for n in none)}; set it with decisions/decider.py "
              f"{folder.parent.name} D<n> you|lead|agent")
    rule = dc.rule_status(folder, cards)
    have = {c["num"] for c in cards}
    Q = C.load("lib/queue")
    items = {it["file_num"] for it in Q.items(folder)}
    own = C.load("lib/ownership")
    for c in cards:
        n, rel, front = c["num"], c["file"], c["front"]
        first = dc.rest_of(read(c["path"])).split("\n")[0]
        m = FILE_TITLE_RE.match(first)
        if not m:
            print(f"  {rel}: no '# D<n>. <title>' line: write it as the first line after the front matter")
        elif int(m.group(1)) != n:
            print(f"  {rel}: the title says D{m.group(1)}, the file name D{n}: make the two agree")
        # a replaced_by or epic line that names nothing is the gap; the status rule reads that line,
        # so the status it gives is not named as a second gap of the same decision
        bad = []
        v = front.get("replaced_by")
        if v and not ((r := re.fullmatch(r"D(\d+)", v)) and int(r.group(1)) in have):
            bad.append(f"  D{n}: replaced_by '{v}' names no decision file; fix the line")
        v = front.get("epic")
        if v and not ((r := re.fullmatch(r"E(\d+)", v)) and own.epic_path(folder, int(r.group(1))).is_file()):
            bad.append(f"  D{n}: epic '{v}' has no epic file in {EPICS_DIR}/; fix the line")
        if c["stored"] not in dc.STATUS_WORDS:
            print(f"  D{n}: status '{c['stored']}': only {', '.join(dc.STATUS_WORDS)}; run sprints/refresh.py")
        elif c["stored"] != rule[n] and not bad:
            print(f"  D{n}: status '{c['stored']}', the status rule gives '{rule[n]}': run sprints/refresh.py")
        for k, v in front.items():
            if k not in dc.FRONT_KEYS:
                print(f"  D{n}: front matter line '{k}: {v}': only {', '.join(dc.FRONT_KEYS)}; remove the line")
        if front.get("decider") and front["decider"] not in dc.DECIDERS:
            print(f"  D{n}: decider '{front['decider']}': only {', '.join(dc.DECIDERS)}; fix the line")
        for line in bad:
            print(line)
        v = front.get("source")
        if v and not ((r := re.fullmatch(r"Q(\d+)", v)) and int(r.group(1)) in items):
            print(f"  D{n}: source '{v}' names no queue item file; fix the line")
    listed = {}
    path = dc.path_of(folder)
    for line in read(path).split("\n") if path.is_file() else []:
        m = LIST_LINE_RE.match(line)
        if m:
            listed[int(m.group(1))] = m.group(2)
    for c in cards:
        if c["num"] not in listed:
            print(f"  D{c['num']}: {c['file']} has no line in decisions.md: run sprints/refresh.py")
    for n, target in sorted(listed.items()):
        if n not in have or not (folder / target).is_file():
            print(f"  decisions.md: the line of D{n} names {target}, which is no decision file: run sprints/refresh.py")
    if set(listed) == have and all((folder / x).is_file() for x in listed.values()) and not dc.list_in_step(folder):
        print("  decisions.md differs from the decision files: run sprints/refresh.py")
    all_cited = set().union(*cited.values()) if cited else set()
    undefined = sorted(all_cited - have)
    if undefined:
        print(f"  cited but undefined: {', '.join(f'D{n}' for n in undefined)}")
    return cards


def q_cites(text):
    """Queue numbers cited as (Q3), (Q3, Q4) or Source: Q3."""
    nums = cites(text, "Q", False)
    for m in Q_SOURCE_RE.finditer(text):
        nums |= {int(n) for n in re.findall(r"Q(\d+)", m.group(1))}
    return nums


ITEM_WORDS = ("to-do", "blocked", "done", "backlog", "archived")  # the status words of a queue item


def status_items_report(folder, Q, docs, extra, dec_nums):
    """The Queue section: the count per status word, one row per item
    with its citing specs and status, then gaps. Returns the numbers of the items still open
    (to-do or blocked)."""
    its = Q.items(folder)
    counts = collections.Counter(it["status"] for it in its)
    print(f"Queue: {len(its)} items in {Q.QUEUE_DIR}/: "
          + ", ".join(f"{s} {counts.get(s, 0)}" for s in ITEM_WORDS))
    texts = {num: read(p) for num, p in docs}
    texts.update({key: first for key, _, first in extra})
    cited = {num: q_cites(t) for num, t in texts.items()}
    rows = []
    for it in its:
        n = it["file_num"]
        citing = sorted((num for num, ci in cited.items() if n in ci), key=num_key)
        rows.append((f"Q{n}", ", ".join(citing) or "-", it["status"] or "-"))
    if rows:
        w1 = max(len(r[0]) for r in rows) + 2
        w2 = max(len(r[1]) for r in rows) + 2
        for a, b, c in rows:
            print(f"  {a.ljust(w1)}{b.ljust(w2)}{c}")
    status_of = {f"Q{it['file_num']}": it["status"] for it in its}
    dc = C.load("lib/decisions")
    for it in its:
        n, rel, st = it["file_num"], it["path"].relative_to(folder).as_posix(), it["status"]
        if it["num"] is None:
            print(f"  {rel}: no '# Q<n>. <title>' line")
        elif it["num"] != n:
            print(f"  {rel}: the title says Q{it['num']}, the file name Q{n}")
        if st not in ITEM_WORDS:
            print(f"  {rel}: status '{st}': only {', '.join(ITEM_WORDS)}")
        if it["decider"] and it["decider"] not in Q.DECIDERS:
            print(f"  Q{n}: decider '{it['decider']}': only {', '.join(Q.DECIDERS)}")
        elif it["decider"] and st not in ("done", "archived"):
            print(f"  Q{n}: decider '{it['decider']}' on a {st or 'to-do'} item: only a done or archived item "
                  "has a decider; remove the line")
        if st == "done" and it["decision"]:
            m = re.match(r"^D(\d+)$", it["decision"])
            if not m:
                print(f"  Q{n}: decision '{it['decision']}' is not like D<n>")
            elif int(m.group(1)) not in dec_nums:
                print(f"  Q{n}: decision {it['decision']} has no decision file in {dc.DECISIONS_DIR}/")
        dep_gap = False
        for i in it["depends_on"]:
            if not Q.ID_RE.match(i):
                print(f"  Q{n}: depends_on names {i}: only queue item ids like Q14")
                dep_gap = True
            elif i not in status_of:
                print(f"  Q{n}: depends_on names {i}, which has no item file")
                dep_gap = True
        gone = [i for i in it["depends_on"] if status_of.get(i) == "archived"]
        if gone and st not in ("done", "archived"):
            print(f"  Q{n}: waits for {', '.join(gone)}, archived, which never gets done: "
                  f"change its depends_on with queue/item.py --depends")
            dep_gap = True
        want = Q.effective(it, its)
        if st in ("to-do", "blocked") and want != st and not dep_gap:
            print(f"  Q{n}: status '{st}', the blocked check gives '{want}': run sprints/refresh.py")
    if not Q.list_in_step(folder):
        print(f"  {QUEUE_MD} differs from the item files: the next queue/item.py run writes it again")
    have = {it["file_num"] for it in its}
    sources = [folder / "decisions.md", folder / f"{folder.parent.name}-plan.md"]
    sources += sorted((folder / TRACKERS_DIR).glob("*.md")) + sorted((folder / EPICS_DIR).glob("*.md"))
    sources += [p for _, p in docs]
    missing = collections.defaultdict(set)
    for p in sources:
        if p.is_file():
            for n in q_cites(read(p)) - have:
                missing[n].add(p.relative_to(folder).as_posix())
    for n in sorted(missing):
        print(f"  Q{n} cited but undefined: {', '.join(sorted(missing[n]))}")
    dups = sorted(n for n in have if len(list((folder / Q.QUEUE_DIR).glob(f"Q{n}-*.md"))) > 1)
    if dups:
        print(f"  duplicate numbers: {', '.join(f'Q{n}' for n in dups)}")
    return [it["file_num"] for it in its if it["status"] in ("to-do", "blocked", "")]


def stored_sprints(folder, own, owned):
    """The Sprints section: the grid rows come from the status file (lib/ownership.py grid)."""
    n, rows = own.grid(folder)
    if rows:
        print(f"  {len(rows)} rows, {n} columns, {sum(1 for _, c in rows if '[x]' in c)} done")
    if owned is not None:
        in_epic = C.load("lib/grid").epic_rows(folder, own, owned)
        sprint = {m["name"]: m.get("sprint") for m in (C.load("lib/status").load(folder) or {}).get("milestones", [])}
        for m in owned:
            if m["name"] in in_epic and not sprint.get(m["name"]):
                print(f"  milestone with no sprint in the status file: {m['name']} (run sprints/refresh.py)")


def new_print(folder, plan, d, own):
    rows, docs, statuses = d["rows"], d["docs"], d["statuses"]
    print("Specs:")
    text = read(plan) if plan.is_file() else ""
    if not plan.is_file():
        print(f"  {plan.name} missing: plan/new_release.py writes it")
    elif not re.search(r"^## Deliverables\s*$", text, re.M):
        print(f"  {plan.name} has no ## Deliverables section")
    print(f"  {plan.name} rows: {len(rows)}, linked spec files: {len(docs)}")
    for _, line in outside_fences(text):
        h = re.match(r"^##\s+(.+?)\s*$", line)
        if not h:
            continue
        if h.group(1) not in PLAN_SECTIONS:
            print(f"  {plan.name} has extra section ## {h.group(1)}: only Goals, Deliverables")
    for num, n in d["long"]:
        print(f"  row {num}: Scope {n} chars, over {own.SCOPE_MAX}: one outcome sentence")
    for num, f in rows:
        if not f:
            print(f"  row {num}: no linked file")
        elif not f.startswith("plan/specs/"):
            print(f"  row {num}: {f} outside plan/specs/")
        elif not (folder / f).is_file():
            print(f"  row {num}: {f} missing (waiting on decisions)")
    linked = {p.name for _, p in docs}
    if (folder / SPECS_DIR).is_dir():
        for p in sorted((folder / SPECS_DIR).iterdir(), key=lambda p: p.name):
            if p.is_file() and p.suffix == ".md" and p.name not in linked:
                print(f"  supporting: {p.relative_to(folder)}")
    for num, p in docs:
        bl = d["blocks"][num]
        if not bl:
            print(f"  {p.relative_to(folder)}: no '### Milestone:' block")
        for b in bl:
            if b["files"] is None and b["id"] is None:
                print(f"  {p.relative_to(folder)}:{b['line']}: milestone {b['name']}: no Files owned line")
    for line in d["missing"]:
        print(f"  {line}")
    for key, p, _ in d["extra"]:
        if statuses[key] is None:
            print(f"  no Status line: {p.name}")

    print("Ownership:")
    comp = own.compute(folder)
    owned = None
    if not docs:
        print("  no specs yet")
    else:
        for e in comp["errors"]:
            print(f"  sprints/check.py would fail: {e}")
        if not comp["errors"]:
            owned = comp["milestones"]
            by_name = {m["name"]: m for m in owned}
            print(f"  {len(owned)} milestones, {max(comp['col'].values(), default=0)} columns")
            tagged = sorted({e for e, _ in own.spec_epics(folder).values() if e})
            for e in tagged:
                print(f"  E{e} path: {own.path_text(comp['paths'].get(e, []), by_name)}")

    print("Sprints:")
    if owned is None:
        print("  no milestones to compare with" if docs else "  no specs yet")
    stored_sprints(folder, own, owned)

    print("Spec checks:")
    quiet = True
    for num, p in docs:
        text = read(p)
        name = p.relative_to(folder)
        tasks = 0
        for b in d["blocks"][num]:
            for t in b["tasks"]:
                tasks += 1
                if t["path"] is None:
                    if not t["checks"]:
                        print(f"  {name}:{t['line']}: Task line without Checks")
                        quiet = False
                elif not t["path"].is_file():
                    print(f"  {name}:{t['line']}: task {t['id']}: no file {t['plan']}")
                    quiet = False
                elif not re.search(r"^\s*-\s*\[[ xX]\]", read(t["path"]), re.M):
                    print(f"  {t['path'].relative_to(folder)}: no Verification box")
                    quiet = False
        if not tasks and not any(GATES_LINE_RE.match(l) for _, l in outside_fences(text)):
            print(f"  {name}: no checks")
            quiet = False
        if not re.search(r"^\s*-\s*Acceptance:", text, re.M):
            print(f"  {name}: no Acceptance line")
            quiet = False
        for i, line in outside_fences(text):
            if line.rstrip().endswith("?"):
                print(f"  {name}:{i}: open question? {line.strip()[:80]}")
                quiet = False
    for f, have, want in C.load("lib/status").differences(folder):
        print(f"  {f.relative_to(folder)}: status line says {have or 'nothing'}, status.json says {want}: "
              "a status is set with status/status.py, never by hand")
        quiet = False
    if quiet:
        print("  ok")


def grid_table(folder):
    """The grid rows as [label, cell, ...], from the status file (lib/ownership.py grid)."""
    return [[label, *cells] for label, cells in C.load("lib/ownership").grid(folder)[1]]


def epic_marks(data):
    """{epic number: True when a grid row of that epic ("E<n> NN name") holds a run mark}."""
    out = {}
    for r in data:
        m = re.match(r"^E(\d+)\s", r[0]) if r else None
        if m:
            out[int(m.group(1))] = out.get(int(m.group(1)), False) or any(
                c in ("[ ]", "[~]", "[x]", "[!]") for c in r[1:])
    return out


def built_specs(data, held=()):
    """Spec numbers with a grid row ("E<n> NN name") holding "[ ]", "[~]" or "[x]"; a "[~]" row
    of a milestone in held (lib/ownership.py held_unlaunched) does not count."""
    out = set()
    for r in data:
        m = re.match(r"^E\d+\s+(\d{2}(?:\.\d+)?)\s+(.*)$", r[0]) if r else None
        if m and m.group(2) not in held and any(c in ("[ ]", "[~]", "[x]") for c in r[1:]):
            out.add(m.group(1))
    return out


ACK_RE = re.compile(r"\[ack \d{1,2}:\d{2}\]")


def unacked_notes(path):
    """Notes bullets of an epic file without an ack."""
    out, notes = [], False
    for _, line in outside_fences(read(path)):
        if line.startswith("## "):
            notes = line.strip() == "## Notes"
        elif notes and line.startswith("- ") and not ACK_RE.search(line):
            out.append(line[2:].strip())
    return out


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    "status/report.py v0.9.x",
]


def main():
    ap = C.Parser(examples=EXAMPLES,
        usage="status/report.py <release> [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    root = C.repo_root(a.root, a.release)
    owner = C.detect_owner(root, a.owner)
    folder = C.release_folder(root, owner, a.release)
    queue = folder / QUEUE_MD
    rel = folder.relative_to(root)
    rules = C.find_rules(root)
    print(f"Planning rules: {', '.join(rules) if rules else 'none, bundled default'}")
    print(f"Release {a.release} ({rel})")
    # D22, D59: a status change makes no commit; the folder is dirty until the next launch or merge.
    repo, (where,) = C.plan_repo(root, [folder])
    dirty = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=all", "--", where],
                           capture_output=True, text=True).stdout.splitlines()
    if dirty:
        print(f"Uncommitted: {len(dirty)} file(s) in the release folder: the next launch or merge of a "
              "milestone commits them")

    plan = folder / f"{a.release}-plan.md"
    index = plan
    decisions = folder / "decisions.md"
    print("Files:")
    for p in (plan, folder / INDEX_HTML, decisions, queue):
        # git-ignored: a fresh clone has none
        render = p.name == "index.html" and not p.is_file()
        print(f"  {p.relative_to(folder)}: "
              + ("not rendered yet (sprints/swimlanes.py writes it)" if render else 'present' if p.is_file() else 'missing'))

    own = C.load("lib/ownership")
    d = own.new_collect(folder, plan)
    docs, statuses = d["docs"], d["statuses"]

    dec_cards = file_decision_table(folder, docs)
    Q = C.load("lib/queue")
    open_q = status_items_report(folder, Q, docs, d["extra"], {c["num"] for c in dec_cards})

    new_print(folder, plan, d, own)

    print("Process:")
    proc = folder / "process.md"
    if not proc.is_file():
        print("  process.md missing: plan/new_release.py copies it from the previous release")
        p_ids = []
    else:
        lines = [l for _, l in outside_fences(read(proc))]
        p_ids = [int(m.group(1)) for l in lines if (m := re.match(r"^##\s+P(\d+)\b", l))]
        left = [(i, l.strip()[:70]) for i, l in outside_fences(read(proc))
                if re.search(r"\[[^\]`\n]+\]", l) and "[...]" not in l]
        print(f"  process.md: {len(p_ids)} rules" + (f", P{min(p_ids)} to P{max(p_ids)}" if p_ids else ""))
        for i, l in left:
            print(f"  placeholder at line {i}: {l}")
        dups = sorted(n for n, c in collections.Counter(p_ids).items() if c > 1)
        if dups:
            print(f"  duplicate numbers: {', '.join(f'P{n}' for n in dups)}")
    cited_p = set()
    for _, p in docs:
        cited_p |= cites(read(p), "P", False)
    if index.is_file():
        cited_p |= cites(read(index), "P", False)
    undefined_p = sorted(cited_p - set(p_ids))
    if undefined_p:
        print(f"  cited but undefined: {', '.join(f'P{n}' for n in undefined_p)}")


    print("Epics:")
    nums = sorted(c["num"] for c in dec_cards)
    card = {c["num"]: c for c in dec_cards}
    grid_rows = grid_table(folder)
    marks = epic_marks(grid_rows)
    deciding = [n for n in nums if card[n]["lane"] == "To do"]
    done_alone = [n for n in nums if card[n]["lane"] == "Done" and not card[n]["epic"]
                  and not card[n]["sup_by"] and not card[n]["deferred"]]
    groups = collections.defaultdict(list)
    for n in nums:
        if card[n]["epic"]:
            groups[card[n]["epic"]].append(n)
    running = []
    print(f"  deciding: {', '.join(f'D{n}' for n in deciding) or 'none'}")
    if done_alone:
        print(f"  done, nothing to run: {', '.join(f'D{n}' for n in done_alone)}")
    for e in sorted(groups):
        if all(card[n]["lane"] == "Done" for n in groups[e]):
            state = " done"
        else:
            state = " running" if marks.get(e) else ""
            running.append(f"E{e}")
        print(f"  E{e}{state}: {', '.join(f'D{n}' for n in groups[e])}")
    heads, _ = own.supersedes(folder)
    # a decision is gone when its status is archived (replaced_by gives the new one)
    gone = {n: heads.get(n, "?") for n in nums if n in heads or card[n]["stored"] == "archived"}
    cited = {num: own.spec_cites(p) for num, p in docs}
    built = built_specs(grid_rows, own.held_unlaunched(folder))
    for num, c in cited.items():
        bad = sorted(c & set(gone)) if num not in built else []
        if bad:
            print(f"  spec {num} cites superseded {', '.join(f'D{n} (by D{gone[n]})' for n in bad)}")
    editable = [n for n in nums if n not in gone
                and not any(n in c for num, c in cited.items() if num in built)]
    print(f"  editable in place: {', '.join(f'D{n}' for n in editable) or 'none'}; every other decision changes by supersede")
    epics_dir = folder / EPICS_DIR
    for e in running:
        ef = epics_dir / f"{e}.md"
        if not ef.is_file():
            print(f"  {ef.relative_to(folder)} missing")
            continue
        for note in unacked_notes(ef):
            print(f"  {e} note without ack: {note[:90]}")
    starts = own.epic_starts(folder)
    for e in sorted(set(marks) | {n for n, v in starts.items() if v}):
        v = starts.get(e)
        if e in marks and e in starts and not v:
            print(f"  E{e} has milestones with a sprint in the status file and no Starts value: write "
                  f"\"Starts: S<n>\" in plan/epics/E{e}.md, the sprint of its first milestone")
        elif v and not own.SPRINT_VALUE_RE.match(v):
            print(f"  plan/epics/E{e}.md: Starts '{v}' is not S<number>")
    for gap in own.epic_gaps(folder, own.compute(folder)):
        print(f"  {gap}")
    if any(marks.get(int(e[1:])) for e in running):
        nxt = f"E{max(groups) + 1}"
        if not (epics_dir / f"{nxt}.md").is_file():
            print(f"  plan/epics/{nxt}.md missing: epics/new.py {a.release} {nxt}")
    parts = []
    if not dec_cards or deciding or open_q:
        parts.append("discuss")
    if running:
        parts.append(f"run ({', '.join(running)})")
    print(f"Stage: {', '.join(parts) or 'discuss'}")


def runner_roll_line():
    """The roll over line of a runner over its limit, or "". A fault in the read gives no line: the
    report is a read and must not fail on a hint."""
    try:
        S = C.load("lib/sessions")
        sid = S.caller()
        if not S.runner_of(sid, S.registry()):
            return ""
        size = S.size_of(sid)
        if size <= S.limit("EXPEDITION_RUNNER_ROLLOVER_AT", RUNNER_ROLLOVER_AT):
            return ""
    except Exception as e:  # the line is a hint; the report stands without it
        print(f"warning: the size of the runner session is not known ({e}); no roll over line", file=sys.stderr)
        return ""
    return f"Roll over due: {size // 1000}k. Roll over now."


if __name__ == "__main__":
    try:
        main()
    finally:  # the runner gets the line at every tick, also from a report that stops
        line = runner_roll_line()
        if line:
            sys.stdout.flush()
            print(line, flush=True)
