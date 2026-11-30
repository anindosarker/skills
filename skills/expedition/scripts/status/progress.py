#!/usr/bin/env python3
"""Print the owner's progress reply, in Markdown, on stdout and nothing else.

Usage: python3 -I status/progress.py <release> [--owner X] [--root PATH]

Every status comes from status/data/status.json, never from a tracker; the grid rows are those of
lib/ownership.py grid (one per milestone with a sprint). One block per epic with an unfinished
milestone: "**E<n>** · Specs d/t" (t the epic's specs in the grid, d those that are done or
archived), then "- **Running**" (specs with a milestone in progress) and "- **Blocked**" (specs
with a blocked milestone, each with its reason, or a spec blocked by a task alone, with the
task's reason), each spec as its number and its Deliverables title. An unfinished milestone with
a task started adds " · <milestone> d/t" to its spec's line, its tasks done of total with
archived tasks left out of both, and "(<task number> blocked: <reason>)" for a blocked task. With
nothing unfinished: the last epic's line, then "Nothing running." and "Ready for an epic:
**Q<n>**, ...": the done items whose decision file has the status to-do; a blocked decision,
which waits for a running epic, is not ready. No network, no runner, no tmux: files only.
"""
import collections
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
GRID_ROW_RE = re.compile(r"^E(\d+)\s+(\d{2}(?:\.\d+)?)\s+(.*)$")
CLOSED = ("done", "archived")
# The kind of a milestone row, from its stored status.
KIND = {"to-do": "planned", "in progress": "running", "blocked": "waiting", "done": "done", "archived": "archived"}
num_key = C.spec_key


def print_progress(folder, plan, own):
    """The owner's progress reply on stdout."""
    st = C.load("lib/status")
    data = [[label, *cells] for label, cells in own.grid(folder)[1]]
    epics = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in data:
        m = GRID_ROW_RE.match(r[0]) if r else None
        if m:
            cells = r[1:]
            cell = next((c for c in cells if c), "")
            epics[int(m.group(1))][m.group(2)].append({"name": m.group(3), "cell": cell})
    titles = own.spec_titles(plan)
    blocks = own.new_collect(folder, plan)["blocks"]
    trackers = {(num, b["name"]): b["tracker"] for num, bl in blocks.items() for b in bl}
    by_name = {(num, b["name"]): b for num, bl in blocks.items() for b in bl}
    stored_m, stored_t = st.entries(folder)
    stored_s = {s["id"]: s["status"] for s in (st.load(folder) or {}).get("specs", [])}
    for e in sorted(epics):
        for num in sorted(epics[e], key=num_key):
            for row in epics[e][num]:
                path = trackers.get((num, row["name"]))
                m = stored_m.get(path.name.removesuffix("-tracker.md"), {}) if path else {}
                kind = KIND[m.get("status", st.STATUSES[0])]
                row.update(kind=kind, path=path, reason=(m.get("reason") or "waits") if kind == "waiting" else None)

    def closed(num, rows):
        """A spec is finished: its counted status in status.json (its milestones and its tasks),
        else every row done or archived."""
        if num in stored_s:
            return stored_s[num] in CLOSED
        return all(r["kind"] in CLOSED for r in rows)

    def counts(specs):
        return sum(1 for n, rows in specs.items() if closed(n, rows)), len(specs)

    def waiting(num):
        """The reason of a spec that is blocked by a task alone: its milestone is merged and a
        task still waits (the owner's look)."""
        if stored_s.get(num) != "blocked":
            return None
        return next((f"task {t['number']}: {t['reason']}" for t in stored_t.values()
                     if t["spec"] == num and t["status"] == "blocked"), None)

    def tasks(num, rows):
        """" · <milestone> d/t" for each unfinished milestone of the spec with a task started."""
        out = ""
        for r in rows:
            b = by_name.get((num, r["name"]))
            states = [stored_t.get(f"{num}-{t['id']}", {}) for t in (b["tasks"] if b else [])]
            states = [(s.get("number"), s.get("status"), s.get("reason")) for s in states
                      if s and s.get("status") != "archived"]
            if r["kind"] in CLOSED or all(s[1] == st.STATUSES[0] for s in states):
                continue
            out += f" · {r['name']} {sum(1 for s in states if s[1] == 'done')}/{len(states)}"
            stuck = [f"{n} blocked: {why}" for n, s, why in states if s == "blocked"]
            out += f" ({'; '.join(stuck)})" if stuck else ""
        return out

    def title(num, rows):
        return titles.get(num) or rows[0]["name"]

    def why(rows):
        return next((r["reason"] for r in rows if r["kind"] == "waiting" and r["reason"]), None)

    blocks = []
    for e in sorted(epics):
        specs = epics[e]
        if all(closed(n, rows) for n, rows in specs.items()):
            continue
        d, t = counts(specs)
        lines = [f"**E{e}** · Specs {d}/{t}"]
        nums = sorted(specs, key=num_key)
        running = [n for n in nums if any(r["kind"] == "running" for r in specs[n])]
        blocked = [n for n in nums if any(r["kind"] in ("stopped", "waiting") for r in specs[n]) or waiting(n)]
        if running:
            lines.append("- **Running**")
            lines += [f"  - {n} {title(n, specs[n])}{tasks(n, specs[n])}" for n in running]
        if blocked:
            lines.append("- **Blocked**")
            for n in blocked:
                reason = why([r for r in specs[n] if r["kind"] in ("stopped", "waiting")]) or waiting(n)
                lines.append(f"  - {n} {title(n, specs[n])}" + (f": {reason}" if reason else ""))
        blocks.append("\n".join(lines))
    if blocks:
        print("\n\n".join(blocks))
        return
    # a done item whose decision file is still to-do (a blocked one waits for a running epic)
    tags = own.read_tags(folder)
    ready = [f"**Q{it['file_num']}**" for it in C.load("lib/queue").items(folder) if it["status"] == "done"
             and (m := re.match(r"^D(\d+)$", it["decision"]))
             and tags.get(int(m.group(1)), {}).get("status") == "to-do"]
    tail = "Nothing running." + (f" Ready for an epic: {', '.join(ready)}" if ready else "")
    if epics:
        last = max(epics)
        d, t = counts(epics[last])
        print(f"**E{last}** · Specs {d}/{t}\n\n{tail}")
    else:
        print(tail)


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    "status/progress.py v0.9.x",
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage="status/progress.py <release> [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        C.die(f"bad release '{a.release}', expected like v0.9.x")
    _, folder = C.find_folder(a.release, a.owner, a.root)
    print_progress(folder, folder / f"{a.release}-plan.md", C.load("lib/ownership"))


if __name__ == "__main__":
    main()
