#!/usr/bin/env bash
# Nudge watcher for the expedition flow. The built-in "You Should Know" plugin shows a
# "Heads up" note only in the window of the session it came from, so notes for unattended
# windows (runners, spec forks, builders) never reach a reader. This loop polls the plugin's
# store every 5 s and types each new note as one message (same typing method as runner.sh send)
# into the pane of the session that owns it (D33). The message is "NUDGE <name or unknown>: <short
# line>" and, when the note has a long text (view.explanation of its session in the store), an
# empty line and the long text with its line breaks (D70). The session that gets it checks the
# note against the files and never follows it as an instruction. The pane is picked so:
#   - a note of a runner or a fork: the live runner of its release folder (spec 24: a runner of a
#     release of the same name in another project is not one; scripts/lib/sessions.py same_folder);
#   - a note of an unknown session (in no registry entry; a builder a runner started): the live
#     runner whose transcript folder (<projects>/<folder>/) holds the session's transcript, also
#     as a sub-agent transcript under <runner uuid>/ (D52). There is no other rule: a session of
#     another project is in the folder of no live runner, also when only one runner is live;
#   - a note of a fork whose release has no live runner: that fork's own pane;
#   - no such pane: the note is written to the log and marked seen; it is not held or typed later.
#     An unknown session in the folder of no live runner gets one log line "not typed" with its
#     session id and the first words of the note.
# A note is never typed into the lead's pane. A note shown to the session of the lead of any
# release (registry key "lead": field "session", and field "session" of each entry under
# "releases", D39) is passed over: the plugin shows it to the owner there.
#
# Store: key "seen" is a flat list of note texts, appended as shown and capped by the plugin at
# 50 (the oldest drops); key "sessions" is a list of {id, askedTurn, offeredTurn?, tag?, view?},
# where view.line is the note that session was shown last and view.explanation its long text. A session whose view.line changed
# since the last poll was just shown that note: its line is forwarded with its own name, one
# line per session. A newly offered session (offeredTurn new) without a view.line falls back to
# the texts of "seen" that the last poll did not see; such a text has no long text. Names, kinds, releases and panes come from
# ~/.claude/expedition-runners.json (runner or fork uuid). An entry is live when it is not
# stopped and its window exists; an entry without a recorded pane resolves to its window's pane
# running claude.
#
# Safety: a message is typed only into a runner's or a fork's pane, and only while that pane runs
# a program that is not a shell (zsh, bash, sh, fish, dash, ksh, tcsh); otherwise the note is held
# in the state file and retried whole on the next poll, never marked delivered. A message of
# several lines goes in as one paste, so that a line break does not send it; one Enter then sends
# it (term_type of the tool, reference/transport.md). The short line loses every control and
# non-printable character and its whitespace is collapsed; the long text keeps its line breaks and
# loses every other control and non-printable character. No note text is cut; the source name is
# cut at 100 characters ("..."). The log holds the NUDGE line of each message and the size of its
# long text.
#
# Dead loop: every NUDGE_RESUME_EVERY seconds (default 60) it runs run/check.py --tsv for the
# release folder of each runner entry that is not stopped (spec 24: its field "folder", else found
# from its "cwd"), in that entry's folder; an entry whose folder
# does not exist is passed over without a log line. A runner gets the line
# "ultracode resume" typed into its pane (the same line as runner.sh resume, so the turn may use
# the Workflow tool) when it owns a row that is silent, finished or no run, and its own transcript
# (<projects>/*/<uuid>.jsonl) has not changed for the stale threshold (NUDGE_STALE_MINUTES,
# default 20): its loop wakeup died, as it does on a usage limit. A row whose owner is no live
# runner (no run id, a stopped or unregistered session) counts for the release's runner when it
# has exactly one; the runners of a release are those of its release folder. At most one typed line per runner per threshold period (state
# resume-watch.json), repeated each period while such a row remains; never into the lead, never
# into a fork, never while the runner's transcript is fresh. Each typed line is logged. A check.py
# failure is passed over; the watcher goes on. It is logged as "Failures" below says.
#
# Live page (D44): every NUDGE_LIVE_EVERY seconds (default 10: the page loads its data every 2 s,
# a person reads a state 10 s old as now, and each period costs one window call per entry) it looks
# at the release folder of each registry entry that is not stopped (status/status.py finds it from
# the entry's folder, as every script does; an entry whose folder does not exist is passed over):
#   - it writes status/data/live.data.js there, through a temporary file and a rename:
#     window.LIVE_DATA = {"written": "<YYYY-MM-DD HH:MM:SS>", "period": <seconds>, "sessions":
#     [{"name", "kind": "runner" | "fork", "epic": "E<n>" | "", "live": true | false}]};
#     one session per entry of the release folder that is not stopped (spec 24: an entry of a
#     release of the same name in another project is not one); live: its window exists and its
#     pane runs a program that is not a shell; epic: of a fork the E<n> at the end of its name,
#     or before its "-<k>" (Exp-2.1-E11, Exp-2.1-E11-2, the old form "v2.1.x specs E11"), of a
#     runner "";
#   - when a file under queue/, decisions/ or plan/, or status/data/status.json, is newer than
#     status/data/dashboard.data.js (a hand edit, a merge, a checkout), it runs
#     "status/status.py <release> render" in the entry's folder and logs one line. A render that
#     fails is tried again in the next period and logged as "Failures" below says; nothing is
#     typed into a pane for it.
# When it exits because no window is live, it writes each live file one last time, every session
# live false. This job types no line into any pane.
#
# Failures (spec 34, module 1.6.5): git and an edit tool write a plan file in place, so a job can
# read status/data/status.json in the middle of a write and fail. A failure of check.py, of a
# render or of finding the release folder gets no log line at its first period. It gets one line
# at the second period in a row with the same error on the same unchanged file, and no further
# line while that stays (state nudge-watch.failures, emptied at start).
#
# Old formats (D56): the dead loop and the live page pass over a registry entry whose release is
# not in the format the scripts read (FORMAT of lib/common.py; a lower format, a folder older than
# format 1.0, or a folder that still keeps the decisions.md board): no check.py, no render and no
# live file for it. The watcher writes one log line "old format: <release> in <folder> is in
# format <format> ..." the first time it sees such a release folder after its start (state
# nudge-watch.old-formats, emptied at start), and no line after that. The registry stays as it is,
# and the notes of such an entry are forwarded as before.
#
# Usage: nudge-watch.sh          run the loop (runner.sh start and runner.sh watch start detach it)
# Env overrides (tests): NUDGE_STORE, NUDGE_STATE, NUDGE_LOG, NUDGE_REGISTRY (else
# EXPEDITION_REGISTRY), NUDGE_INTERVAL, NUDGE_RESUME_EVERY, NUDGE_STALE_MINUTES,
# NUDGE_RESUME_STATE, EXPEDITION_STATE_DIR, EXPEDITION_PROJECTS (default ~/.claude/projects),
# NUDGE_LIVE_EVERY, and the test variable of each tool (reference/transport.md). The windows of
# the registry are reached through scripts/run/transport/ (D62), each with the tool of its handle.
# State keeps the seen list, the shown line of each session, the offered (id, turn) pairs, the
# held notes and the session of each held note ("sources"), so a restart replays nothing; a first
# run, or a state in the old form ("seen" a number), initialises from the current store without
# sending. Runs while a runner or fork window is live, and exits (logged) when none is: runner.sh
# start starts it again. A registry it cannot parse is passed over for that poll.
set -euo pipefail

STATE_DIR="${EXPEDITION_STATE_DIR:-$HOME/.claude/expedition-runners}"
STORE="${NUDGE_STORE:-$HOME/.claude/plugins/store/cc-plugin-you-should-know_builtin-19776595df2c.json}"
STATE="${NUDGE_STATE:-$STATE_DIR/nudge-watch.state}"
LOG="${NUDGE_LOG:-$STATE_DIR/nudge-watch.log}"
REGISTRY="${NUDGE_REGISTRY:-${EXPEDITION_REGISTRY:-$HOME/.claude/expedition-runners.json}}"
PIDFILE="$STATE_DIR/nudge-watch.pid"
INTERVAL="${NUDGE_INTERVAL:-5}"
RESUME_EVERY="${NUDGE_RESUME_EVERY:-60}"
STALE_MINUTES="${NUDGE_STALE_MINUTES:-20}"
RESUME_STATE="${NUDGE_RESUME_STATE:-$STATE_DIR/resume-watch.json}"
CHECK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check.py"
LIVE_EVERY="${NUDGE_LIVE_EVERY:-10}"
SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OLD_SEEN="$STATE_DIR/nudge-watch.old-formats"
FAILS="$STATE_DIR/nudge-watch.failures"
export EXPEDITION_REGISTRY="$REGISTRY"

# Every step on a window is a function of scripts/run/transport/ (D62).
. "$SCRIPTS/run/transport/pick.sh"

mkdir -p "$STATE_DIR" "$(dirname "$STATE")" "$(dirname "$LOG")"

log() { printf '%s %s\n' "$(date '+%Y-%m-%dT%H:%M:%S')" "$*" >> "$LOG"; }

TYPE_SAID=""  # the file of the output of a typing step (type_line)
cleanup() {
  # Remove the pid file only when it names this process (a test instance leaves it alone).
  if [ -f "$PIDFILE" ] && [ "$(cat "$PIDFILE" 2>/dev/null)" = "$$" ]; then rm -f "$PIDFILE"; fi
  [ -z "$TYPE_SAID" ] || rm -f "$TYPE_SAID"
}
trap cleanup EXIT
trap 'log "stopped by signal"; exit 0' INT TERM

# entry_pane <recorded pane> <window>: the recorded pane when it still exists; for an older entry
# without one, the window's pane running claude (term_entry_pane of the tool of the handle).
entry_pane() {
  on_handle "${1:-$2}" term_entry_pane "$1" "$2"
}

# Same method as runner.sh cmd_send: the message and Enter, re-Enter if still in the box (its first
# line, or the "[Pasted text" mark claude shows for a long paste). term_type puts a message of
# several lines in as one paste, so that a line break does not send it (D70). A message the
# window refuses is not typed: TYPE_REFUSED holds the reason, and the caller holds the note for
# the next poll. A refused second Enter that the step prints goes to the log; the line counts as
# typed. The two steps are called plainly, their output into a file, never inside "$(...)": set -e
# acts on a failed window call as on a plain line (it ends the watcher in the main loop, and not
# inside "resume_check || ...").
# The file is TYPE_SAID, one per watcher, removed by cleanup.
type_line() {
  local target="$1" line="$2" rc first
  first="${2%%$'\n'*}"
  [ -n "$TYPE_SAID" ] || TYPE_SAID="$(mktemp "${TMPDIR:-/tmp}/expedition-type.XXXXXX")"
  on_handle "$target" term_type "$target" "$line" > "$TYPE_SAID"
  TYPE_REFUSED="$(< "$TYPE_SAID")"
  [ -z "$TYPE_REFUSED" ] || return 0
  sleep 1
  if on_handle "$target" term_screen "$target" \
      | awk '/^[[:space:]]*─/ { n++; box[n] = buf; buf = ""; next } { buf = buf $0 } END { print box[n] }' \
      | grep -qF -e "${first:0:40}" -e "[Pasted text"; then
    on_handle "$target" term_enter "$target" > "$TYPE_SAID"
    rc=$?  # reached only where set -e is off; the status of the Enter is that of type_line, as before
    [ ! -s "$TYPE_SAID" ] || log "$(< "$TYPE_SAID")"
    return "$rc"
  fi
}

# live_windows: every live window of the registry's tools, one per line.
live_windows() {
  each_tool "$REGISTRY" term_live
}

# poll <live windows>: compares the store with the state file, adds each new note as a cleaned
# message (header: "NUDGE <source>: <short line>", and the long text when it has one) to the held
# list in the state, and prints one record per held note. A record ends with the record separator
# (0x1e) and its fields are split by the unit separator (0x1f); a cleaned message holds neither,
# and its last field can hold line breaks:
#   new|held <US> <target name> <US> <recorded pane> <US> <window> <US> <message>
#   none <US> <US> <US> <US> <message>  no target pane: dropped from the state (logged by the loop)
#   other <US> <session id> <US> <US> <US> <first words>   an unknown session in the folder of no
#                                        live runner (D52): dropped from the state, typed nowhere
# The state names a held note by its whole message; a state of the one-line form (a watcher
# before D70) is read the same way, and its held line is sent as it is.
# The target is picked again on each poll (header, D33). Prints "exit" alone when no runner or
# fork window is live. First run (no state file) initialises and prints nothing. Exit 3, and no
# change, when the registry cannot be parsed.
poll() {
  python3 -I -B - "$STORE" "$STATE" "$REGISTRY" "${EXPEDITION_PROJECTS:-$HOME/.claude/projects}" "$1" "$SCRIPTS/lib/sessions.py" <<'PY'
import glob, importlib.util, json, os, re, sys, unicodedata
from pathlib import Path
store, state, registry = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
projects, windows = sys.argv[4], set(sys.argv[5].split("\n"))
_lib = {}

def lib():
    """scripts/lib/sessions.py, loaded at the first note: the release folder rule (spec 24)."""
    if "S" not in _lib:
        spec = importlib.util.spec_from_file_location("expedition_lib_sessions", sys.argv[6])
        _lib["S"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_lib["S"])
    return _lib["S"]
US, RS = "\x1f", "\x1e"

def load(p):
    try:
        return json.loads(p.read_text()) if p.is_file() else None
    except (ValueError, OSError):
        return None

def clean(s, cap=None):
    """One line: every control and non-printable character out, whitespace collapsed; cut at cap
    characters ("...") only when cap is given (the source name, D70)."""
    s = "".join(" " if ch.isspace() else ch for ch in s)
    s = "".join(ch for ch in s if unicodedata.category(ch)[0] != "C")
    s = " ".join(s.split())
    return s if cap is None or len(s) <= cap else s[:cap - 3].rstrip() + "..."

def clean_long(s):
    """The long text of a note (D70): its line breaks, bullets and bold marks stay; every other
    control and non-printable character goes (a tab becomes a space); no cut. Blank lines at the
    start and the end, and spaces at the end of each line, go."""
    s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\u2028", "\n").replace("\u2029", "\n")
    s = "".join(ch for ch in s.replace("\t", " ") if ch == "\n" or unicodedata.category(ch)[0] != "C")
    return "\n".join(l.rstrip() for l in s.split("\n")).strip("\n")

def message(source, line, long=""):
    """NUDGE <source>: <short line>, and, when the note has a long text, an empty line and the
    long text (D70)."""
    head = f"NUDGE {clean(source, 100)}: {clean(line)}"
    body = clean_long(long) if isinstance(long, str) else ""
    return head + "\n\n" + body if body and body != clean(line) else head

try:
    reg = json.loads(registry.read_text()) if registry.is_file() else {}
    if not isinstance(reg, dict):
        raise ValueError("not an object")
except (ValueError, OSError):
    sys.exit(3)
lead_entry = reg.get("lead") if isinstance(reg.get("lead"), dict) else {}
lead_releases = lead_entry.get("releases") if isinstance(lead_entry.get("releases"), dict) else {}
lead_folders = lead_entry.get("folders") if isinstance(lead_entry.get("folders"), dict) else {}
leads = {str(e.get("session")) for e in [lead_entry, *lead_releases.values(), *lead_folders.values()]
         if isinstance(e, dict) and e.get("session")}
entries = {n: e for n, e in reg.items() if n != "lead" and isinstance(e, dict)}
names = {e.get("uuid"): n for n, e in entries.items() if e.get("uuid")}
live = {n: e for n, e in entries.items()
        if e.get("state") != "stopped" and e.get("tmux") and e["tmux"] in windows}
runners = sorted(n for n, e in live.items() if e.get("kind", "runner") == "runner")
if not live:
    print("exit")
    sys.exit(0)

def folders(uuid):
    """The project folders that hold the transcript of a session."""
    return {Path(p).parent.name for p in glob.glob(os.path.join(projects, "*", uuid + ".jsonl"))}

def target(sid):
    """The entry name whose pane gets a note of session sid, or None (header, D33)."""
    entry = entries.get(names.get(sid, ""))
    if entry is not None and entry.get("release"):
        # The live runner of the release folder of the entry (spec 24): a runner of a release of
        # the same name in another project does not get the note.
        rel, folder = entry["release"], lib().entry_folder(entry)
        mine = [n for n in runners if entries[n].get("release") == rel and lib().same_folder(entries[n], rel, folder)]
        if names[sid] in mine:
            return names[sid]
        if mine:
            return mine[0]
        if entry.get("kind") == "fork" and names[sid] in live:
            return names[sid]
        return None
    if entry is not None or not sid:
        return None
    # D52: no "one live runner gets it" rule; a note of another project reached a runner that way.
    held_in = folders(sid)
    for n in runners:
        ruuid = entries[n].get("uuid") or ""
        own = folders(ruuid) | {re.sub(r"[^A-Za-z0-9-]", "-", str(entries[n].get("cwd") or ""))}
        if held_in & own:
            return n
        if ruuid and glob.glob(os.path.join(projects, "*", ruuid, "**", "*" + sid + "*.jsonl"), recursive=True):
            return n
    return None

data = load(store)
data = data if isinstance(data, dict) else {}
seen = [s if isinstance(s, str) else json.dumps(s) for s in data.get("seen") or []]
sessions = [s for s in data.get("sessions") or [] if isinstance(s, dict) and s.get("id")]
offered = {f"{s['id']}:{s.get('offeredTurn')}": s["id"] for s in sessions if s.get("offeredTurn")}
# lines: the shown line of each session, sessions[].view.line (empty when the session has none);
# longs: its long text, sessions[].view.explanation (D70).
lines, longs = {}, {}
for s in sessions:
    view = s.get("view")
    line = view.get("line") if isinstance(view, dict) else None
    lines[str(s["id"])] = line if isinstance(line, str) else ""
    long = view.get("explanation") if isinstance(view, dict) else None
    longs[str(s["id"])] = long if isinstance(long, str) else ""
old = load(state)
old = old if isinstance(old, dict) else None
held = [h for h in (old or {}).get("pending") or [] if isinstance(h, str)]
sources = (old or {}).get("sources")
sources = {k: str(v) for k, v in sources.items()} if isinstance(sources, dict) else {}
new = []
# A state in the old form ("seen" a number, no "lines") is read like a first run: it keeps the
# current line of each session and forwards nothing old. Its held notes are kept.
if old is not None and isinstance(old.get("lines"), dict) and isinstance(old.get("seen"), list):
    old_lines = old["lines"]
    new_ids = [i for k, i in offered.items() if k not in set(old.get("offered") or [])]
    # 1. A session whose shown line changed: forward that line, with that session's name. The
    # plugin keeps at most 50 notes in "seen", so the count of that list cannot find a new note.
    shown = []
    for sid, line in lines.items():
        if line and line != old_lines.get(sid):
            shown.append(line)
            if sid not in leads:  # a lead sees its own note
                text = message(names.get(sid, "unknown"), line, longs.get(sid, ""))
                new.append(text)
                sources[text] = sid
    # 2. A newly offered session with no shown line (a plugin that writes no "view"): forward each
    # text of "seen" that the last poll did not see and no shown line already covers.
    blind = [i for i in new_ids if not lines.get(str(i))]
    others = [str(i) for i in blind if str(i) not in leads]
    if others:
        before = set(old["seen"])
        texts = [t for t in seen if t not in before and t not in shown]
        source = ", ".join(dict.fromkeys(names.get(i, "unknown") for i in others))
        for t in texts:
            text = message(source, t)
            new.append(text)
            sources[text] = others[0]
out, keep = [], []
for kind, line in [("held", h) for h in held] + [("new", n) for n in new]:
    sid = sources.get(line)
    if sid is None:  # a note held by an older watcher: its session from the name in the line
        m = re.match(r"NUDGE (.*?): ", line)
        sid = next((u for u, n in names.items() if m and n == m.group(1)), "")
    name = target(sid)
    if name is None and sid and sid not in names:
        # 12 words of the NUDGE line: enough to tell the project and the subject, short enough for
        # one log line.
        words = line.split("\n", 1)[0].split()
        short = " ".join(words[:12]) + (" ..." if len(words) > 12 else "")
        out.append(US.join(["other", clean(sid, 100), "", "", short]))
        continue
    if name is None:
        out.append(US.join(["none", "", "", "", line]))
        continue
    keep.append(line)
    out.append(US.join([kind, name, str(live[name].get("pane") or ""), live[name].get("tmux"), line]))
sources = {k: v for k, v in sources.items() if k in keep}
state.write_text(json.dumps({"seen": seen, "lines": lines, "offered": sorted(offered),
                             "pending": keep, "sources": sources}) + "\n")
print("".join(o + RS for o in out))
PY
}

# ack <message>: drop the first held copy of a delivered message from the state.
ack() {
  python3 -I - "$STATE" "$1" <<'PY'
import json, sys
from pathlib import Path
p, line = Path(sys.argv[1]), sys.argv[2]
d = json.loads(p.read_text())
pending = d.get("pending") or []
if line in pending:
    pending.remove(line)
d["pending"] = pending
if isinstance(d.get("sources"), dict) and line not in pending:
    d["sources"].pop(line, None)
p.write_text(json.dumps(d) + "\n")
PY
}

# resume_targets: one line "<name>\t<pane>\t<window>\t<rows>" per runner to wake (see the header);
# nothing on any failure, which goes to the log.
resume_targets() {
  python3 -I -B - "$REGISTRY" "$CHECK" "$RESUME_STATE" "$STALE_MINUTES" "${EXPEDITION_PROJECTS:-$HOME/.claude/projects}" "${1:-}" "$FAILS" "$SCRIPTS/lib/sessions.py" <<'PY' 2>>"$LOG" || true
import glob, importlib.util, json, os, re, subprocess, sys, time
from pathlib import Path
registry, check, state, stale, projects = sys.argv[1], sys.argv[2], Path(sys.argv[3]), float(sys.argv[4]) * 60, sys.argv[5]
old = set(sys.argv[6].split("\n")) - {""}  # entries of a release in an old format (D56)
now = time.time()

def log(msg):
    print(time.strftime("%Y-%m-%dT%H:%M:%S") + " resume check: " + msg, file=sys.stderr)

# A failure at one period only gives no log line (spec 34, module 1.6.5): git and an edit tool
# write a file in place, so this job can read a plan file in the middle of a write. Such a write
# lasts far less than one period, so the line is written only at the second period in a row with
# the same error on the same unchanged file (path, time and size of the first file the error
# names). The state file holds the failures of the last period; it is emptied at start.
fails_file = Path(sys.argv[7])
try:
    before = json.loads(fails_file.read_text())
    before = before if isinstance(before, dict) else {}
except Exception:
    before = {}
fails = {k: v for k, v in before.items() if not k.startswith("check\t")}

def failing(key, why):
    """True when the error line of this failure is due (see above); once per key and period."""
    key = "check\t" + key
    if key in fails:
        return False
    stamp = None
    for t in re.findall(r"/[^\s:'\"()]+", why):
        if os.path.isfile(t):
            st = os.stat(t)
            stamp = [t, st.st_mtime_ns, st.st_size]
            break
    prev = before.get(key)
    same = isinstance(prev, dict) and prev.get("why") == why and prev.get("stamp") == stamp
    # The count of periods in a row with this failure: 1 is a file read in the middle of a write
    # (no line), 2 is a broken file (one line), more is the same broken file (no new line).
    count = int(prev.get("count", 1)) + 1 if same else 1
    fails[key] = {"why": why, "stamp": stamp, "count": count}
    return count == 2

def save_fails():
    try:
        tmp = fails_file.with_name(fails_file.name + ".tmp")
        tmp.write_text(json.dumps(fails) + "\n")
        os.replace(tmp, fails_file)
    except OSError as exc:
        log(f"{fails_file} not written ({exc})")

try:
    reg = json.loads(Path(registry).read_text())
    assert isinstance(reg, dict)
except Exception:
    sys.exit(0)
# An entry whose folder is gone is passed over without a log line: check.py would run in the
# watcher's own folder and fail each period. The registry stays as it is (runner.sh writes it).
runners = {n: e for n, e in reg.items() if n != "lead" and isinstance(e, dict) and e.get("kind", "runner") != "fork"
           and e.get("state") != "stopped" and e.get("uuid") and e.get("release") and n not in old
           and isinstance(e.get("cwd"), str) and e["cwd"] and os.path.isdir(e["cwd"])}
try:
    typed = json.loads(state.read_text())
    typed = typed if isinstance(typed, dict) else {}
except Exception:
    typed = {}
due = {}
# One check.py per release folder (spec 24): the runners of a release of the same name in another
# project are not this release's runners. An entry whose release folder is not found is grouped by
# its release and folder, as before.
lspec = importlib.util.spec_from_file_location("expedition_lib_sessions", sys.argv[8])
S = importlib.util.module_from_spec(lspec)
lspec.loader.exec_module(S)
place = {n: (e["release"], S.entry_folder(e) or "cwd " + e["cwd"]) for n, e in runners.items()}
groups = {}
for n in sorted(runners):
    groups.setdefault(place[n], (runners[n]["release"], runners[n]["cwd"]))
for key, (release, cwd) in sorted(groups.items()):
    try:  # 120 s: check.py reads one release folder in a few seconds; more means it hangs
        out = subprocess.run(["python3", "-I", check, release, "--tsv", "--stale", str(stale / 60)],
                             cwd=cwd, capture_output=True, text=True, timeout=120)
    except Exception as exc:
        if failing(f"{release}\t{cwd}", f"did not run ({exc})"):
            log(f"{release}: check.py did not run ({exc})")
        continue
    if out.returncode != 0:
        why = f"exit {out.returncode}: {(out.stderr.strip().splitlines() or [''])[-1]}"
        if failing(f"{release}\t{cwd}", why):
            log(f"{release}: check.py {why}")
        continue
    mine = [n for n in runners if place[n] == key]
    for line in out.stdout.splitlines():
        f = line.split("\t")
        if len(f) < 6 or f[1] not in ("silent", "finished", "no run"):
            continue
        owner = f[3] if f[3] in mine else (mine[0] if len(mine) == 1 else None)
        if owner and f"{f[0]} {f[1]}" not in due.get(owner, []):
            due.setdefault(owner, []).append(f"{f[0]} {f[1]}")
save_fails()
for name, rows in sorted(due.items()):
    e = runners[name]
    seen = [os.path.getmtime(p) for p in glob.glob(os.path.join(projects, "*", e["uuid"] + ".jsonl"))]
    if seen and now - max(seen) < stale:
        continue  # the runner is active
    if now - float(typed.get(name, 0) or 0) < stale:
        continue  # typed once this period already
    print("\t".join([name, e.get("pane") or "", e.get("tmux") or "", ", ".join(rows)]))
PY
}

# resume_typed <name>: record the time of a typed resume, for the once-per-period rule.
resume_typed() {
  python3 -I - "$RESUME_STATE" "$1" <<'PY' || true
import json, sys, time
from pathlib import Path
p = Path(sys.argv[1])
try:
    d = json.loads(p.read_text())
    d = d if isinstance(d, dict) else {}
except Exception:
    d = {}
d[sys.argv[2]] = time.time()
p.write_text(json.dumps(d) + "\n")
PY
}

# resume_check <old entries>: type "ultracode resume" into each runner resume_targets names, when
# its pane runs claude (never a shell). An entry named in <old entries> is passed over (D56).
resume_check() {
  local name rpane rtmux rows pane
  while IFS=$'\t' read -r name rpane rtmux rows; do
    [ -n "$name" ] || continue
    pane="$(entry_pane "$rpane" "$rtmux")"
    if [ -n "$pane" ] && on_handle "$pane" pane_typable "$pane"; then
      type_line "$pane" "ultracode resume"
      [ -z "$TYPE_REFUSED" ] || { log "resume not typed into $name ($pane): $TYPE_REFUSED"; continue; }
      resume_typed "$name"
      log "resume typed into $name ($pane): $rows"
    fi
  done < <(resume_targets "${1:-}")
}

# old_entries: the name of each registry entry that is not stopped and whose release folder is
# not in the format the scripts read (D56), one per line. The folder is found as find_folder of
# lib/common.py finds it, without its refusal. A release folder seen for the first time since the
# start (not in $OLD_SEEN) gets one log line. An entry whose folder cannot be found is not named:
# the jobs log that as before. Prints nothing on any failure, which goes to the log.
old_entries() {
  python3 -I -B - "$REGISTRY" "$SCRIPTS" "$OLD_SEEN" <<'PY' 2>>"$LOG" || true
import contextlib, importlib.util, io, json, os, sys, time
from pathlib import Path
registry, scripts, seen_file = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
try:
    reg = json.loads(registry.read_text())
    assert isinstance(reg, dict)
except Exception:
    sys.exit(0)  # the loop logs an unreadable registry
entries = {n: e for n, e in reg.items() if n != "lead" and isinstance(e, dict)
           and e.get("state") != "stopped" and e.get("release")
           and isinstance(e.get("cwd"), str) and os.path.isdir(e["cwd"])}
if not entries:
    sys.exit(0)
spec = importlib.util.spec_from_file_location("expedition_lib_common", scripts / "lib" / "common.py")
C = importlib.util.module_from_spec(spec)
sys.modules["expedition_lib_common"] = C
spec.loader.exec_module(C)
want = ".".join(map(str, C.FORMAT))

def old_format(release, cwd):
    """(folder, format) when the release folder of this entry is not in format C.FORMAT, else None."""
    here = os.getcwd()
    try:
        os.chdir(cwd)
        with contextlib.redirect_stderr(io.StringIO()):
            root = C.repo_root(None, release)
            folder = root / ".ai" / "plans" / release / C.detect_owner(root, None)
            if not folder.is_dir():
                return None
            if (not (folder / "plan").is_dir() or (folder / C.LEGACY_OWNERSHIP_MD).is_file()
                    or C.legacy_fixes(folder)):
                return folder, "older than 1.0"
            fmt = C.release_format(folder)
            if C.version(fmt) < C.FORMAT:
                return folder, fmt
            if C.decisions_board(folder):
                return folder, f"{fmt} with the decisions.md board"
            return None
    except SystemExit:
        return None  # no folder, or a status file that is not JSON: the jobs log it
    finally:
        os.chdir(here)

try:
    seen = set(seen_file.read_text().splitlines()) if seen_file.is_file() else set()
except OSError:
    seen = set()
found = {}
for name, e in sorted(entries.items()):
    key = (e["release"], e["cwd"])
    if key not in found:
        found[key] = old_format(*key)
    if found[key] is None:
        continue
    print(name)
    folder, fmt = found[key]
    mark = f"{e['release']}\t{folder}"
    if mark not in seen:
        seen.add(mark)
        print(time.strftime("%Y-%m-%dT%H:%M:%S") + f" old format: {e['release']} in {folder} is in format "
              f"{fmt}, and the scripts read format {want} only: no render, no check.py and no live "
              f"file for it while this watcher runs", file=sys.stderr)
        try:
            with seen_file.open("a") as f:
                f.write(mark + "\n")
        except OSError as exc:
            print(f"old format: {seen_file} not written ({exc})", file=sys.stderr)
PY
}

# live_job [final] [old entries]: the live page job (header). final: every session written as not
# live. An entry named in <old entries> is passed over (D56). Each render is one log line, a failure
# one line as "Failures" of the header says; any other failure goes to the log too.
live_job() {
  python3 -I -B - "$REGISTRY" "$SCRIPTS" "$LIVE_EVERY" "${1:-}" "${2:-}" "$SCRIPTS/run/transport/pick.py" "$FAILS" <<'PY' >>"$LOG" 2>&1 || log "live page job failed"
import contextlib, importlib.util, io, json, os, re, subprocess, sys, time
from pathlib import Path
registry, scripts, period, final = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4] == "final"
old = set(sys.argv[5].split("\n")) - {""}
pspec = importlib.util.spec_from_file_location("expedition_transport_pick", sys.argv[6])
P = importlib.util.module_from_spec(pspec)
pspec.loader.exec_module(P)  # the terminal steps of each tool (scripts/run/transport/pick.py)

def log(msg):
    print(time.strftime("%Y-%m-%dT%H:%M:%S") + " " + msg)

# A failure at one period only gives no log line (spec 34, module 1.6.5): git and an edit tool
# write a file in place, so this job can read a plan file in the middle of a write. Such a write
# lasts far less than one period, so the line is written only at the second period in a row with
# the same error on the same unchanged file (path, time and size of the first file the error
# names). The state file holds the failures of the last period; it is emptied at start.
fails_file = Path(sys.argv[7])
try:
    before = json.loads(fails_file.read_text())
    before = before if isinstance(before, dict) else {}
except Exception:
    before = {}
fails = {k: v for k, v in before.items() if not k.startswith("render\t")}

def failing(key, why):
    """True when the error line of this failure is due (see above); once per key and period."""
    key = "render\t" + key
    if key in fails:
        return False
    stamp = None
    for t in re.findall(r"/[^\s:'\"()]+", why):
        if os.path.isfile(t):
            st = os.stat(t)
            stamp = [t, st.st_mtime_ns, st.st_size]
            break
    prev = before.get(key)
    same = isinstance(prev, dict) and prev.get("why") == why and prev.get("stamp") == stamp
    # The count of periods in a row with this failure: 1 is a file read in the middle of a write
    # (no line), 2 is a broken file (one line), more is the same broken file (no new line).
    count = int(prev.get("count", 1)) + 1 if same else 1
    fails[key] = {"why": why, "stamp": stamp, "count": count}
    return count == 2

def save_fails():
    try:
        tmp = fails_file.with_name(fails_file.name + ".tmp")
        tmp.write_text(json.dumps(fails) + "\n")
        os.replace(tmp, fails_file)
    except OSError as exc:
        log(f"failures: {fails_file} not written ({exc})")

try:
    reg = json.loads(registry.read_text())
    assert isinstance(reg, dict)
except Exception:
    sys.exit(0)  # the loop logs an unreadable registry
entries = {n: e for n, e in reg.items() if n != "lead" and isinstance(e, dict)
           and e.get("state") != "stopped" and e.get("release") and n not in old}
if not entries:
    sys.exit(0)
spec = importlib.util.spec_from_file_location("expedition_lib_common", scripts / "lib" / "common.py")
C = importlib.util.module_from_spec(spec)
sys.modules["expedition_lib_common"] = C
spec.loader.exec_module(C)
S = C.load("lib/sessions")
# One snapshot of the windows of each tool: the tool of the caller now, the other tool at its first
# entry; a tool whose command is not there gives no window, and its entries read as not live.
snaps = {P.caller_tool(): P.steps().snapshot()}

def live(e):
    """The rule of the watcher: the window exists and its pane (the recorded one, else any pane
    of the window) runs a program that is not a shell (working() of the tool of the handle)."""
    if final or not e.get("tmux"):
        return False
    tool = P.tool_of(e.get("tmux"))
    if tool not in snaps:
        try:
            snaps[tool] = P.steps(tool).snapshot()
        except OSError:
            snaps[tool] = None
    if snaps[tool] is None:
        return False
    return P.steps(tool).working(snaps[tool], e, registry)

def folder_of(e):
    """(root, release folder) the scripts write in for this entry, or None."""
    cwd = e.get("cwd")
    if not isinstance(cwd, str) or not os.path.isdir(cwd):
        return None
    here, err = os.getcwd(), io.StringIO()
    try:
        os.chdir(cwd)
        with contextlib.redirect_stderr(err):
            return C.find_folder(e["release"])
    except SystemExit:
        why = (err.getvalue().strip().splitlines() or ["no release folder"])[-1]
        if failing(f"{e['release']}\t{cwd}", why):
            log(f"render {e['release']} failed, tried again next period: {why}")
        return None
    finally:
        os.chdir(here)

def stale(folder):
    """True when a plan file, the status file or the run file (D82) is newer than the page data
    (or the page data is missing)."""
    page = folder / "status" / "data" / "dashboard.data.js"
    if not page.is_file():
        return True
    mark = page.stat().st_mtime
    files = [folder / "status" / "data" / "status.json", folder / "status" / "data" / "runs.json"]
    for d in ("queue", "decisions", "plan"):
        files += [p for p in (folder / d).rglob("*") if p.is_file()]
    return any(p.is_file() and p.stat().st_mtime > mark for p in files)

done = set()
for name, e in sorted(entries.items()):
    found = folder_of(e)
    if found is None or found[1] in done:
        continue
    root, folder = found
    done.add(folder)
    release = e["release"]
    sessions = []
    for n, x in sorted(entries.items()):
        # The sessions of this release folder only (spec 24): a release of the same name in another
        # project is not one; an entry whose release folder is not found counts by its release name.
        if x["release"] != release or not S.same_folder(x, release, os.path.realpath(folder)):
            continue
        kind = x.get("kind", "runner")
        m = re.search(r"(E\d+)(?:-\d+)?$", n) if kind == "fork" else None
        sessions.append({"name": n, "kind": kind, "epic": m.group(1) if m else "", "live": live(x)})
    data = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "period": period, "sessions": sessions}
    out = folder / "status" / "data" / "live.data.js"
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.name + ".tmp")
        tmp.write_text(f"window.LIVE_DATA = {json.dumps(data, ensure_ascii=False)};\n", encoding="utf-8")
        os.replace(tmp, out)
    except OSError as exc:
        log(f"live page {release}: {out} not written ({exc})")
    if final:
        continue
    try:
        due = stale(folder)
    except OSError:
        due = True  # the render says what is wrong
    if not due:
        continue
    try:  # 120 s: a render reads one release folder in a few seconds; more means it hangs
        r = subprocess.run(["python3", "-I", str(scripts / "status" / "status.py"), release, "render"],
                           cwd=e["cwd"], capture_output=True, text=True, timeout=120)
    except Exception as exc:
        if failing(f"{release}\t{e['cwd']}", str(exc)):
            log(f"render {release} failed, tried again next period: {exc}")
        continue
    if r.returncode == 0:
        log(f"render: {r.stdout.strip()}")
    else:
        last = (r.stderr.strip() or r.stdout.strip()).splitlines()[-1:] or [f"exit {r.returncode}"]
        if failing(f"{release}\t{e['cwd']}", last[0]):
            log(f"render {release} failed, tried again next period: {last[0]}")
save_fails()
PY
}

# brief <message>: the message for one log line: its NUDGE line, and the size of its long text.
brief() {
  local head="${1%%$'\n'*}"
  if [ "$head" = "$1" ]; then printf '%s' "$1"; else printf '%s (and a long text of %s characters)' "$head" "$(( ${#1} - ${#head} - 2 ))"; fi
}

log "start pid $$ store $STORE"
: > "$OLD_SEEN" 2>/dev/null || log "old format: $OLD_SEEN not emptied"
rm -f "$FAILS" 2>/dev/null || log "failures: $FAILS not emptied"

unreadable=0
last_resume=0
last_live=0
while true; do
  # Registry and windows are read each poll: runners and forks start and stop.
  rc=0
  out="$(poll "$(live_windows)")" || rc=$?
  if [ "$rc" = 3 ]; then
    [ "$unreadable" = 1 ] || log "registry $REGISTRY unreadable: skipped this poll"
    unreadable=1
    sleep "$INTERVAL"
    continue
  fi
  unreadable=0
  if [ "$out" = exit ]; then live_job final "$(old_entries)"; log "exit: no runner or fork window is live"; exit 0; fi
  # One record per note, ended by 0x1e: a message can hold line breaks (poll, D70).
  while IFS=$'\x1f' read -r -d $'\x1e' kind name rpane rtmux line; do
    kind="${kind#$'\n'}"
    [ -n "$line" ] || continue
    if [ "$kind" = none ]; then
      log "no target (no live runner or fork pane for its session): $(brief "$line")"
      continue
    fi
    if [ "$kind" = other ]; then
      log "not typed (session $name is in no registry entry and in the folder of no live runner): $line"
      continue
    fi
    pane="$(entry_pane "$rpane" "$rtmux")"
    if [ -n "$pane" ] && on_handle "$pane" pane_typable "$pane"; then
      type_line "$pane" "$line"
      if [ -n "$TYPE_REFUSED" ]; then log "held ($name pane $pane refused the line: $TYPE_REFUSED): $(brief "$line")"; continue; fi
      ack "$line"
      log "forwarded to $name ($pane): $(brief "$line")"
    elif [ "$kind" = new ]; then
      log "held ($name pane ${pane:-unknown} is not a claude session): $(brief "$line")"
    fi
  done <<< "$out"
  # The old-format list is read once per poll in which a job is due: a release can be migrated
  # (or a runner start on an old one) while the watcher runs.
  now="$(date +%s)"
  if [ $(( now - last_resume )) -ge "$RESUME_EVERY" ] || [ $(( now - last_live )) -ge "$LIVE_EVERY" ]; then
    old="$(old_entries)"
    if [ $(( now - last_resume )) -ge "$RESUME_EVERY" ]; then
      last_resume="$now"
      resume_check "$old" || log "resume check failed"
    fi
    if [ $(( now - last_live )) -ge "$LIVE_EVERY" ]; then
      last_live="$now"
      live_job "" "$old"
    fi
  fi
  sleep "$INTERVAL"
done
