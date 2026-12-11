#!/usr/bin/env python3
"""Print the tokens of each role of a release for each day (spec 28, module 1.6.1, D51).

Usage: python3 -I status/tokens.py <release> [--days <n> | --since <YYYY-MM-DD>] [--sessions]

The sessions of the release, of its release folder only (spec 24): the release folder is found
from the folder the command is called from, as every script finds a release; an entry of a release
of the same name in another project is left out (same_folder and lead_of of lib/sessions.py).
- runner and spec writer: the registry entries with "release": <release>. "kind": "fork" is a
  spec writer; "kind": "runner", and an entry with no kind, is a runner. Its session id is
  "uuid".
- lead: the session of the lead entry of the release (registry key "lead", its entry under
  "folders" -> the release folder, else under "releases", else the top-level fields, the old
  form), and each other transcript in the
  transcript folder of that session whose name is a lead name of this release: the form
  run/name.py writes ("<code>-2.1-L", "<code>-2.1-L2" for v2.1.x) or the old form
  ("v2.1.x lead ...").
- agents of lead, agents of runner, agents of spec writer: the files
  <session id>/subagents/agent-*.jsonl beside the transcript of each of these sessions, and the
  agents of Workflow runs, <session id>/subagents/workflows/<run>/agent-*.jsonl.

Each transcript is read with lib/sessions.py. A request is counted one time, also when the file
holds it up to five times with the same message.id. The tokens of a request are its four usage
numbers added; its context is the first three (what the model read). The day is the local date of
its timestamp.

Prints one line for each day and role, the newest day first, then one "total" line for each
role: the sessions with a request on that day, the requests, the tokens, the largest context.
--days <n>: the last <n> days, today included; the default is 7, one week of work.
--since <YYYY-MM-DD>: the days from that date. --days and --since together are a usage error.
--sessions: one line for each session in place of the roles: the day of its first request, its
role, its name, its requests, its tokens, its largest context.

Last lines: how many sessions of the registry have no transcript, and how many Workflow runs are
not counted because no agent of the run has a transcript with usage.

Reads the usage, the model, the time and the name lines only: never the text of a message. Writes
no file and changes no registry. Gives no price in money.

Env (tests): EXPEDITION_REGISTRY (the registry file), EXPEDITION_PROJECTS (the transcript
folder, read by lib/sessions.py).
"""
import datetime
import importlib.util
import json
import os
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
S = C.load("lib/sessions")

DEFAULT_DAYS = 7  # one week of work: the span the talk on lead tokens compared
LEAD, RUNNER, FORK = "lead", "runner", "spec writer"
ROLES = (LEAD, RUNNER, FORK)
USAGE = "status/tokens.py <release> [--days <n> | --since <YYYY-MM-DD>] [--sessions]"
EXAMPLES = ("python3 -I status/tokens.py v2.1.x",
            "python3 -I status/tokens.py v2.1.x --since 2026-11-28 --sessions")


def agents_of(role):
    return f"agents of {role}"


ROLE_ORDER = [r for role in ROLES for r in (role, agents_of(role))]


def registry_path():
    return Path(os.environ.get("EXPEDITION_REGISTRY") or Path.home() / ".claude" / "expedition-runners.json")


def read_registry():
    """The registry as a dict; {} when there is no file. A file that is not a JSON object stops
    the command: the report would leave out every runner and spec writer."""
    path = registry_path()
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as e:
        C.die(f"cannot read the registry {path}: {e.strerror}")
    try:
        data = json.loads(text)
    except ValueError:
        C.die(f"the registry {path} is not JSON: run run/runner.sh list to see its entries")
    if not isinstance(data, dict):
        C.die(f"the registry {path} is not a JSON object")
    return data


def lead_entry(reg, release, folder):
    """The lead entry of the release folder, as lead_of of run/name.py reads it."""
    return S.lead_of(reg, release, folder, top=True)


def lead_name_re(release):
    """A lead name of the release: "<code>-<x.y>-L<n>" (run/name.py) or "<release> lead ..."."""
    short = release[1:-2] if release.startswith("v") and release.endswith(".x") else release
    return re.compile(rf"^(?:[A-Za-z0-9]+-{re.escape(short)}-L\d*|{re.escape(release)} lead(?:\s.*)?)$")


def find_sessions(reg, release, folder=""):
    """[{"path", "role", "name"}] of the main sessions of the release folder, and the count of
    registry sessions of the release with no transcript. folder "": by the release name alone."""
    found, missing, seen = [], 0, set()

    def add(path, role, name):
        if path in seen:
            return
        seen.add(path)
        found.append({"path": path, "role": role, "name": name or S.name(path) or path.stem})

    lead = lead_entry(reg, release, folder)
    lead_sid = lead.get("session") if isinstance(lead.get("session"), str) else ""
    if lead_sid:
        path = S.transcript(lead_sid)
        if path is None:
            missing += 1
        else:
            add(path, LEAD, S.name(path) or lead.get("name"))
            pattern = lead_name_re(release)
            for other in sorted(path.parent.glob("*.jsonl")):
                if other != path and pattern.match(S.name(other)):
                    add(other, LEAD, None)
    for key, e in sorted(reg.items()):
        if key == "lead" or not isinstance(e, dict) or e.get("release") != release:
            continue
        if not S.same_folder(e, release, folder):
            continue  # a release of the same name in another project
        kind = e.get("kind", "runner")
        if kind not in ("runner", "fork"):
            continue
        sid = e.get("uuid") or e.get("session") or ""
        path = S.transcript(sid) if isinstance(sid, str) else None
        if path is None:
            missing += 1
            continue
        add(path, FORK if kind == "fork" else RUNNER, e.get("name") or key)
    return found, missing


def agent_requests(path):
    """The requests of a sub-agent transcript: as lib/sessions.py requests, with the sidechain
    records kept (every record of a sub-agent is one). One row per message.id."""
    rows, seen = [], set()
    for rec in S.records(path):
        if rec.get("type") != "assistant":
            continue
        msg = rec.get("message")
        if not isinstance(msg, dict) or msg.get("model") == "<synthetic>":
            continue
        usage = msg.get("usage")
        if not isinstance(usage, dict):
            continue
        key = msg.get("id") or rec.get("uuid")
        if key in seen:
            continue
        seen.add(key)
        row = {"id": key, "time": rec.get("timestamp", ""), "model": msg.get("model", "")}
        for k in S.USAGE_KEYS:
            v = usage.get(k)
            row[k] = v if isinstance(v, int) else 0
        rows.append(row)
    return rows


def find_agents(session):
    """[{"path", "role", "name"}] of the sub-agents of a session, and the count of its Workflow
    runs with no agent transcript that holds a request."""
    folder = session["path"].with_suffix("") / "subagents"
    role = agents_of(session["role"])
    agents = [{"path": p, "role": role, "name": S.name(p) or p.stem}
              for p in sorted(folder.glob("agent-*.jsonl"))]
    lost = 0
    for run in sorted(p for p in (folder / "workflows").glob("*") if p.is_dir()):
        files = sorted(run.glob("agent-*.jsonl"))
        if not any(agent_requests(p) for p in files):
            lost += 1
            continue
        agents += [{"path": p, "role": role, "name": S.name(p) or f"{run.name}/{p.stem}"} for p in files]
    return agents, lost


def local_day(stamp):
    """The local date of an ISO timestamp, or None when it is not one."""
    try:
        t = datetime.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (t.astimezone() if t.tzinfo else t).date()


def tokens(row):
    return sum(row[k] for k in S.USAGE_KEYS)


def context(row):
    return sum(row[k] for k in S.CONTEXT_KEYS)


def fmt_tokens(n):
    """One decimal of M or k: enough to compare two roles, short enough for one column."""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def fmt_context(n):
    """Whole k: the context limit is given in k (200k, 1M)."""
    return f"{round(n / 1000)}k" if n >= 1_000 else str(n)


def parse(argv):
    p = C.Parser(prog="status/tokens.py", usage=USAGE, examples=EXAMPLES,
                 description="Print the tokens of each role of a release for each day.")
    p.add_argument("release")
    span = p.add_mutually_exclusive_group()
    span.add_argument("--days", type=int, metavar="<n>", help=f"the last <n> days, today included (default {DEFAULT_DAYS})")
    span.add_argument("--since", metavar="<YYYY-MM-DD>", help="the days from that date")
    p.add_argument("--sessions", action="store_true", help="one line for each session in place of the roles")
    args = p.parse_args(argv)
    if not C.RELEASE_RE.match(args.release):
        p.error(f"{args.release!r} is not a release name like v2.1.x")
    today = datetime.date.today()
    if args.since:
        try:
            args.start = datetime.date.fromisoformat(args.since)
        except ValueError:
            p.error(f"--since {args.since!r} is not a date YYYY-MM-DD")
    else:
        days = DEFAULT_DAYS if args.days is None else args.days
        if days < 1:
            p.error("--days takes a number of 1 or more")
        args.start = today - datetime.timedelta(days=days - 1)
    return args


def main(argv):
    args = parse(argv)
    reg = read_registry()
    sessions, missing = find_sessions(reg, args.release, S.release_folder(args.release))
    lost = 0
    for s in list(sessions):
        agents, n = find_agents(s)
        sessions += agents
        lost += n

    days, per_session = {}, []
    for s in sessions:
        rows = agent_requests(s["path"]) if s["role"].startswith("agents of ") else S.requests(s["path"])
        mine = {"first": None, "requests": 0, "tokens": 0, "context": 0}
        for row in rows:
            day = local_day(row["time"])
            if day is None or day < args.start:
                continue
            cell = days.setdefault((day, s["role"]), {"sessions": set(), "requests": 0, "tokens": 0, "context": 0})
            cell["sessions"].add(s["path"])
            for d in (cell, mine):
                d["requests"] += 1
                d["tokens"] += tokens(row)
                d["context"] = max(d["context"], context(row))
            mine["first"] = day if mine["first"] is None else min(mine["first"], day)
        if mine["requests"]:
            per_session.append({**s, **mine})

    if args.sessions:
        print(f"{'day':<11} {'role':<22} {'name':<30} {'requests':>8} {'tokens':>8}  largest context")
        for s in sorted(per_session, key=lambda x: (x["first"], ROLE_ORDER.index(x["role"]), x["name"])):
            print(f"{s['first'].isoformat():<11} {s['role']:<22} {s['name']:<30} {s['requests']:>8} "
                  f"{fmt_tokens(s['tokens']):>8}  {fmt_context(s['context'])}")
    elif days:
        print(f"{'day':<11} {'role':<22} {'sessions':>8} {'requests':>9} {'tokens':>8}  largest context")
        totals = {}
        for (day, role), c in sorted(days.items(), key=lambda kv: (-kv[0][0].toordinal(), ROLE_ORDER.index(kv[0][1]))):
            print(f"{day.isoformat():<11} {role:<22} {len(c['sessions']):>8} {c['requests']:>9} "
                  f"{fmt_tokens(c['tokens']):>8}  {fmt_context(c['context'])}")
            t = totals.setdefault(role, {"sessions": set(), "requests": 0, "tokens": 0, "context": 0})
            t["sessions"] |= c["sessions"]
            t["requests"] += c["requests"]
            t["tokens"] += c["tokens"]
            t["context"] = max(t["context"], c["context"])
        for role in ROLE_ORDER:
            if role in totals:
                t = totals[role]
                print(f"{'total':<11} {role:<22} {len(t['sessions']):>8} {t['requests']:>9} "
                      f"{fmt_tokens(t['tokens']):>8}  {fmt_context(t['context'])}")
    if not per_session:
        print(f"no request of release {args.release} since {args.start.isoformat()}")
    if missing:
        print(f"{missing} session{'' if missing == 1 else 's'} of the registry "
              f"{'has' if missing == 1 else 'have'} no transcript")
    if lost:
        print(f"{lost} Workflow run{'' if lost == 1 else 's'} not counted: no agent of "
              f"{'it' if lost == 1 else 'them'} has a transcript with usage")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
