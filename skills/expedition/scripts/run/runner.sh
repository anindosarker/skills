#!/usr/bin/env bash
# Runner session for the expedition flow: a second Claude Code session in a window of its own,
# opened beside the lead's window (reference/transport.md). It receives "RUN E<n> <release folder> epic <epic file> from <lead>",
# typed into its window by "send", and replies "DONE ..." or "BLOCKED ..." by SendMessage
# (reference/run.md).
#
# Usage: runner.sh start <release> [--model M] [--new [--name NAME]] [--from <lead>] [--cwd PATH]   reuse the live runner, resume a dead one, or open the next number; --new opens another runner beside the live one, named NAME when given
#        runner.sh list [<release>]              registry entries with busy or idle, release, kind and release folder;
#                                                with a release, the entries of the release folder of the call
#        runner.sh stop <release>                close the window, mark the entry stopped
#        runner.sh send [--confirm] [--from <lead>] <release> "<line>"   type "ultracode <line>" into the runner window
#                                                and submit it (typed prompts opt the turn in to
#                                                ultracode; a SendMessage does not); --confirm (the
#                                                two flags in either order) waits until the window
#                                                takes input, types, and exits 0 only when the line
#                                                is in the runner's transcript (see Confirm below)
#        runner.sh fork <release> E<n> "<D ids>" --from <lead> [--model M] [--cwd PATH]
#                                                open window "<code>-<release>-E<n>": a forked session
#                                                of the lead ($CLAUDE_CODE_SESSION_ID) that writes
#                                                the epic's specs and replies "SPECS E<n> ...";
#                                                its own --session-id is in the registry, and a
#                                                fork whose window died is resumed, not forked again;
#                                                a typed "LEAD <name>" line tells it the new name of
#                                                the lead, the target of its SPECS line (D83)
#        runner.sh stop "<window name>"          close a fork window ("Exp-2.1-E7"; the older form
#                                                "<release> specs E<n>" still finds it)
#        runner.sh watch start|stop|status        the nudge watcher (scripts/run/nudge-watch.sh)
#        runner.sh adopt <release> [--uuid UUID] [--pane PANE] [--replaces <name>]
#                                                register a claude session that is already running
#                                                (default: the calling session, $CLAUDE_CODE_SESSION_ID
#                                                in the calling window) as the next runner name (Names below),
#                                                with its own uuid; --replaces marks the entry it
#                                                takes over stopped. Never copy a registry entry by hand
#
# Names (D28): a new runner window is "<code>-<release>-R", then "-R2", "-R3"; a new spec writer
# window "<code>-<release>-E<n>": <code> from the name of the folder the lead of the release works
# in (D45: the "cwd" of the lead entry below; "Expedition": "Exp", "web-template": "wt"), the same
# for the lead, every runner and every spec writer of the release, whatever folder a window opens
# in. A release with no lead folder in the registry yet takes the code of the folder the window
# opens in.
# <release> without "v" and ".x" (scripts/run/name.py). adopt registers the name that
# run/name.py <release> runner prints. start --new --name wins. Entries of the older forms ("<release> runner<n>", "<release> specs E<n>") keep their names
# and keep working; every command finds a session by its registry entry and pane, so a window
# renamed by hand still works.
#
# Folder: start and fork open a new window in --cwd, else in the folder the script is called
# from. A resumed runner or fork reopens in the folder stored in its registry entry.
#
# Release folder (spec 24, module 1.6.4): two projects on one machine can have a release of the
# same name, so a session belongs to a release folder, not to a release name. The release folder of
# a call is found from the folder the script is called from, as every script finds a release, with
# every link resolved (release_folder of scripts/lib/sessions.py); --cwd does not change it. start,
# send, stop, resume, fork, adopt and list <release> act only on the entries of that release folder
# (same_folder of scripts/lib/sessions.py): an entry with the field "folder" belongs to that folder;
# an entry with no field "folder" belongs to the release folder found from its "cwd", and, when
# none is found there, to its release name. A command that finds no runner of its release
# folder stops with one line that names the folder, and types into no window. A new runner or fork
# entry, and the lead entry, get the field "folder". A window name is still used one time only: the
# next runner number counts every entry of the release, of every project.
#
# Lead (D39): start, send and fork run inside a window record the calling window under registry key
# "lead", unless called from a runner window (EXPEDITION_RUNNER set): a runner never takes the lead
# entry. The entry is {"tmux": "<window>", "pane": "<pane>", "session":
# $CLAUDE_CODE_SESSION_ID, "name": --from, the "from <name>" of the sent line, or the name of a
# "LEAD <name>" line, "cwd": the folder of the calling pane (the folder the
# lead's session was started in), the folder that gives the code of the release's names}. It is written twice in the key: under "releases" -> "<release>" for the
# release of the call, and as the top-level fields (the lead that wrote last, the old form). No
# name given: the name of the release's entry, else the top-level name. A reader of the lead of a
# release takes its entry under "releases", else the top-level fields. The entry also holds
# "folder", the release folder of the call, and is written a third time under "folders" -> that
# folder, so the lead of each release folder keeps its own entry; "releases" -> "<release>" stays the
# lead that wrote last for that name, as an older copy of the scripts reads it.
#
# LEAD line (D39): send refuses a "LEAD <name>" line whose name is not the name of the calling
# session (its title, or the name run/name.py <release> lead --apply gave it), before anything is
# typed or stored; scripts/run/name.py --check does the check. Called with no
# CLAUDE_CODE_SESSION_ID, send types a LEAD line and stores no lead entry.
#
# start --new called from a runner window, without --model, runs the new runner on the calling
# runner's model (the last model of its transcript). start and fork also start the nudge watcher
# (pid file ~/.claude/expedition-runners/nudge-watch.pid) when none runs. It types
# "NUDGE <source>: <short line>" for each You Should Know note shown to a runner, a fork or an
# unknown session, and, for a note with a long text, an empty line and the long text in the same
# message (D70), into the pane of the live runner of that release, or of the fork when its
# release has no live runner; never into the lead pane (D33). stop stops it once no runner or fork
# window is live.
#
# Typing: send and resume type into the entry's pane (recorded at start or fork; an older entry
# without one: the window's pane running claude), literal text then Enter as a separate key, and
# only while that pane runs a program that is not a shell; otherwise nothing is typed and the
# command fails with one line.
#
# Confirm (send --confirm, D19): the window takes input when the entry's pane runs claude and
# shows the input box (the text between the last two rule lines of the pane); a runner that is
# busy on its start prompt takes input as soon as the box is there. The line is in the transcript
# when <projects>/*/<uuid>.jsonl of the entry holds it, written after the call started, as a user
# message (an idle runner) or as a "queue-operation" entry with operation "enqueue" (a busy one).
# A line that is not there is typed once more; still not there: exit 1 with one line. Waits, in
# seconds: EXPEDITION_SEND_READY (default 40) for the input box, EXPEDITION_SEND_WAIT (default
# 20) for the transcript after each typing; the reasons are at the two values below.
#
# Voice (D26): a session cannot load the skill caveman:ultracave by itself, a typed slash command
# sets it. start, fork, and a resume that starts a dead session open the window without a prompt,
# wait until it takes input (as send --confirm does), type the voice line, then type the start
# prompt and check that it is in the transcript (typed once more when it is not). The voice line is
# EXPEDITION_VOICE, default /caveman:ultracave; set it empty and the prompt goes on the claude
# command line as before, nothing typed. A session without the caveman plugin answers the voice line
# with an unknown-command reply and takes the prompt. A live window never gets the voice line.
#
# Registry: ~/.claude/expedition-runners.json, one entry per runner name
# (name, uuid, window in field "tmux", pane, cwd, release, folder, started, state; "folder" since
# spec 24, Release folder above); every write takes a lock and
# replaces the file by rename. A put that would give a session uuid to a second entry that is not
# stopped is refused (exit 4): one session is one entry. Env overrides (tests): EXPEDITION_REGISTRY,
# EXPEDITION_STATE_DIR, EXPEDITION_PROJECTS (session transcripts, default ~/.claude/projects),
# EXPEDITION_CLAUDE (the claude command), and the test variable of each tool (reference/transport.md). Status files:
# ~/.claude/expedition-runners/<name>.status, written by the hooks in
# templates/runner-settings.json ("idle" on Stop, "busy" on UserPromptSubmit); the hooks find
# the name in EXPEDITION_RUNNER, exported here before exec.
# Model: --model, else (--new from a runner window) the calling runner's model, else $EXPEDITION_RUNNER_MODEL, else opus. Fork model: --model, else
# $EXPEDITION_FORK_MODEL, else fable. Forks are registry entries of kind "fork", no status file.
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
REGISTRY="${EXPEDITION_REGISTRY:-$HOME/.claude/expedition-runners.json}"
STATE_DIR="${EXPEDITION_STATE_DIR:-$HOME/.claude/expedition-runners}"
SETTINGS_TEMPLATE="$SKILL_DIR/templates/runner-settings.json"
BRIEF_TEMPLATE="$SKILL_DIR/templates/runner-brief.md"
WATCHER="$SKILL_DIR/scripts/run/nudge-watch.sh"
SESSIONS_PY="$SKILL_DIR/scripts/lib/sessions.py"
# The release folder of the call (Release folder above): set by find_release_folder.
RELEASE_FOLDER=""
WATCH_PID="$STATE_DIR/nudge-watch.pid"
PROJECTS="${EXPEDITION_PROJECTS:-$HOME/.claude/projects}"
CLAUDE_BIN="${EXPEDITION_CLAUDE:-claude}"
# Set by resume "<window name>" of a runner entry (D30): the entry cmd_start resumes.
RESUME_NAME=""

# Every step on a window (open, type, read, close, rename, is it alive) is a function of
# scripts/run/transport/: the tool of the caller and of each handle is picked there (D62).
. "$SKILL_DIR/scripts/run/transport/pick.sh"

# transcript_exists <uuid>: a session transcript <projects>/<project folder>/<uuid>.jsonl exists,
# so "claude --resume <uuid>" can resume it.
transcript_exists() {
  [[ "$1" =~ ^[0-9a-f-]+$ ]] || return 1
  compgen -G "$PROJECTS/*/$1.jsonl" >/dev/null
}

die() { echo "error: $*" >&2; exit 1; }

# usage: the usage of the command typed wrong ($sub, set before the dispatch) and one example, to
# stderr, exit 2 (D49), so the lead does not open the skill text for it. With no command, or a
# command with no own line here (list, watch, an unknown word), the line of every command.
usage() {
  local u="" e=""
  case "${sub:-}" in
    start) u='runner.sh start <release> [--model M] [--new [--name NAME]] [--from <lead>] [--cwd PATH]'
           e='runner.sh start v0.9.x --from Exp-0.9-L1' ;;
    stop) u='runner.sh stop <release or window name>'
          e='runner.sh stop "v0.9.x specs E3"' ;;
    send) u='runner.sh send [--confirm] [--from <lead>] <release> "<line>"'
          e='runner.sh send --confirm v0.9.x "RULES: reference/run.md, the runner sends no ack"' ;;
    resume) u='runner.sh resume <release or window name>'
            e='runner.sh resume v0.9.x' ;;
    fork) u='runner.sh fork <release> E<n> "<D ids>" --from <lead> [--model M] [--cwd PATH]'
          e='runner.sh fork v0.9.x E3 "D14 D15" --from Exp-0.9-L1' ;;
    adopt) u='runner.sh adopt <release> [--uuid UUID] [--pane PANE] [--replaces <name>]'
           e='runner.sh adopt v0.9.x --replaces "v0.9.x runner1"' ;;
  esac
  if [ -n "$u" ]; then
    echo "usage: $u" >&2
    echo "Example: $e" >&2
    exit 2
  fi
  echo "usage: runner.sh start <release> [--model M] [--new [--name NAME]] [--from <lead>] [--cwd PATH] | list [<release>] | stop <release or window name> | send [--confirm] [--from <lead>] <release> \"<line>\" | resume <release or window name> | fork <release> E<n> \"<D ids>\" --from <lead> [--model M] [--cwd PATH] | adopt <release> [--uuid UUID] [--pane PANE] [--replaces <name>] | watch start|stop|status" >&2
  exit 2
}

# Registry access through stdlib python: reg get <name> | reg put <name> <json> | reg all.
# put and set read, change and write under an exclusive lock on "<registry>.lock" and replace
# the file through a temp file in the same folder, so two writers never lose an entry.
reg() {
  EXPEDITION_SESSIONS_PY="$SESSIONS_PY" python3 -I - "$REGISTRY" "$@" <<'PY'
import fcntl, json, os, sys, tempfile
from pathlib import Path
path, op = Path(sys.argv[1]), sys.argv[2]

def lib():
    """scripts/lib/sessions.py: the release folder rule of every reader (same_folder)."""
    import importlib.util
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("expedition_lib_sessions", os.environ["EXPEDITION_SESSIONS_PY"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def read():
    return json.loads(path.read_text()) if path.is_file() else {}

def write(change):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path) + ".lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = read()
        change(data)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps(data, indent=2) + "\n")
        os.replace(tmp, path)

data = read() if op in ("get", "field", "all", "uuid", "newest", "fork", "owner", "list", "leadname") else {}
if op == "get":
    e = data.get(sys.argv[3])
    print(json.dumps(e) if e else "")
elif op == "field":
    e = data.get(sys.argv[3]) or {}
    print(e.get(sys.argv[4], ""))
elif op == "put":
    def change(d):
        new = json.loads(sys.argv[4])
        uuid = new.get("uuid")
        clash = [n for n, o in d.items() if uuid and n not in (sys.argv[3], "lead") and isinstance(o, dict)
                 and o.get("uuid") == uuid and o.get("state") != "stopped"]
        if clash:
            print(f"error: session {uuid} is already the registry entry '{clash[0]}'; one session is one entry", file=sys.stderr)
            sys.exit(4)
        e = d.get(sys.argv[3], {})
        # A new window given with no pid drops the pid of the old window.
        if "tmux" in new and "orca_pid" not in new and new["tmux"] != e.get("tmux"):
            e.pop("orca_pid", None)
        e.update(new)
        d[sys.argv[3]] = e
    write(change)
elif op == "set":
    write(lambda d: d.__setitem__(sys.argv[3], json.loads(sys.argv[4])))
elif op == "lead":
    # lead <release or ""> <name or ""> <json of tmux, pane, session, cwd, folder>: write the lead
    # entry of the release under "releases", as the top-level fields, and under "folders" -> the
    # release folder of the call when it is known; the other releases and folders keep their entries.
    rel, name, new = sys.argv[3], sys.argv[4], json.loads(sys.argv[5])
    folder = new.get("folder") or ""
    def change(d):
        old = d.get("lead") if isinstance(d.get("lead"), dict) else {}
        rels = dict(old.get("releases")) if isinstance(old.get("releases"), dict) else {}
        folders = dict(old.get("folders")) if isinstance(old.get("folders"), dict) else {}
        n = name
        if not n:
            # No name given: the recorded name of this release folder only (same_folder of
            # lib/sessions.py); the lead of a release of the same name in another release folder
            # never gives its name; none: an empty name.
            mine = folders.get(folder) if folder else None
            if not isinstance(mine, dict):
                S = lib()
                cand = rels.get(rel) if rel else None
                if not isinstance(cand, dict):
                    cand = {k: v for k, v in old.items() if k not in ("releases", "folders")}
                mine = cand if cand and S.same_folder(cand, rel, folder) else None
            n = mine.get("name", "") if isinstance(mine, dict) else ""
        entry = {"tmux": new.get("tmux", ""), "pane": new.get("pane", ""), "session": new.get("session", ""), "name": n}
        if new.get("cwd"):
            entry["cwd"] = new["cwd"]
        if folder:
            entry["folder"] = folder
        lead = dict(old)
        lead.update(entry)
        for k in ("cwd", "folder"):
            if k not in entry:
                lead.pop(k, None)  # a top-level field of another release must not stay with this entry
        if rel:
            rels[rel] = entry
        if rels:
            lead["releases"] = rels
        if folder:
            folders[folder] = entry
        if folders:
            lead["folders"] = folders
        d["lead"] = lead
    write(change)
elif op == "uuid":
    print(next((n for n, e in data.items() if n != "lead" and isinstance(e, dict)
                and e.get("uuid") == sys.argv[3] and e.get("state") != "stopped"), ""))
elif op == "newest":
    # newest <release> <release folder or "">: the newest runner entry of the release folder that
    # is not stopped (same_folder of lib/sessions.py): a live entry under the oldest key
    # "runner-<release>" first, then the latest "started", then the highest number
    # ("<release> runner<n>" or "<code>-<release>-R<n>"), so a registry of default names answers
    # as before.
    import re
    rel, folder = sys.argv[3], sys.argv[4]
    S = lib()
    pat = re.compile(re.escape(rel) + r" runner(\d+)$")
    def key(n):
        m = pat.match(n) or re.search(r"-R(\d*)$", n)
        return (n == "runner-" + rel, data[n].get("started") or "", int(m.group(1) or 1) if m else 0, n)
    live = [n for n, e in data.items() if n != "lead" and isinstance(e, dict) and e.get("uuid")
            and e.get("state") != "stopped" and e.get("kind", "runner") == "runner"
            and (e.get("release") == rel or pat.match(n) or n == "runner-" + rel)
            and S.same_folder(e, rel, folder)]
    print(max(live, key=key) if live else "")
elif op == "fork":
    # fork <release> <E<n>> <release folder or "">: the fork entry of a release folder and epic under
    # a default name ("<code>-<release>-E<n>", "-E<n>-<k>" after a name of another project), for a
    # window name of the older form "<release> specs E<n>": one not stopped first, then the newest.
    import re
    rel, epic, folder = sys.argv[3], sys.argv[4], sys.argv[5]
    S = lib()
    hits = [n for n, e in data.items() if n != "lead" and isinstance(e, dict) and e.get("kind") == "fork"
            and e.get("release") == rel and re.search("-" + re.escape(epic) + r"(-\d+)?$", n)
            and S.same_folder(e, rel, folder)]
    hits.sort(key=lambda n: (data[n].get("state") != "stopped", data[n].get("started") or ""))
    print(hits[-1] if hits else "")
elif op == "owner":
    # owner <name> <release> <release folder or "">: "" when there is no entry <name>, "mine" when
    # it belongs to the release folder, else "other <its release folder>".
    e = data.get(sys.argv[3])
    if not isinstance(e, dict) or sys.argv[3] == "lead":
        print("")
    else:
        S = lib()
        rel = e.get("release") or sys.argv[4]
        mine = rel == sys.argv[4] and S.same_folder(e, sys.argv[4], sys.argv[5])
        print("mine" if mine else "other " + (S.entry_folder(e) or rel))
elif op == "leadname":
    # leadname <release> <release folder or "">: the name of the lead of the release folder (key
    # "lead", lead_of of lib/sessions.py, the top-level fields of the old form included), else "".
    e = lib().lead_of(data, sys.argv[3], sys.argv[4], top=True)
    n = e.get("name") if isinstance(e, dict) else ""
    print(n if isinstance(n, str) else "")
elif op in ("all", "list"):
    # all: one line per entry, its field "folder" last ("-" when it has none). list [<release>
    # <release folder or "">]: the same, with the release folder of each entry (the field
    # "folder", else found from its "cwd", else "-"); with a release, the entries of that release
    # folder only.
    rel = sys.argv[3] if op == "list" and len(sys.argv) > 3 else ""
    folder = sys.argv[4] if len(sys.argv) > 4 else ""
    S = lib() if op == "list" else None
    for name, e in data.items():
        if name == "lead" or not isinstance(e, dict):
            continue
        if rel and (e.get("release") != rel or not S.same_folder(e, rel, folder)):
            continue
        where = (S.entry_folder(e) if S else e.get("folder", "")) or "-"
        # fields: name, state, uuid, window, release, started, cwd, kind, release folder
        print("\t".join([name, e.get("state", ""), e.get("uuid", "") or "-", e.get("tmux", "") or "-",
                         e.get("release", "") or "-", e.get("started", "") or "-", e.get("cwd", "") or "-",
                         e.get("kind", "runner"), where]))
PY
}

# entry_pane <name>: the entry's recorded pane when it still exists; for an older entry without
# one, the pane of its window running claude (term_entry_pane of the tool of the handle).
entry_pane() {
  local pane window=""
  pane="$(reg field "$1" pane)"
  [ -n "$pane" ] || window="$(reg field "$1" tmux)"
  on_handle "${pane:-$window}" term_entry_pane "$pane" "$window"
}

# type_into <name> <line>: type the line into the entry's pane and submit it, or fail with one
# line when the pane is gone or runs a shell, or when the window refuses the line (nothing typed).
# The step is called plainly, its output into a file, never inside "$(...)": set -e acts on a
# failed window call as on a plain line (it ends the script, but not inside "cmd || ..."). The file
# is TYPE_SAID, one per run, removed at the exit.
TYPE_SAID=""
type_into() {
  local pane refused
  pane="$(entry_pane "$1")"
  [ -n "$pane" ] || die "$1: no claude pane found in its window; nothing typed"
  on_handle "$pane" pane_typable "$pane" || die "$1: pane $pane is not running claude (a shell or gone); nothing typed"
  if [ -z "$TYPE_SAID" ]; then
    TYPE_SAID="$(mktemp "${TMPDIR:-/tmp}/expedition-type.XXXXXX")"
    trap 'rm -f "$TYPE_SAID"' EXIT
  fi
  on_handle "$pane" term_type "$pane" "$2" "$SEND_READY" > "$TYPE_SAID"
  refused="$(< "$TYPE_SAID")"
  [ -z "$refused" ] || die "$1: the window refused the line ($refused); nothing typed. Type it there yourself:"$'\n'"$2"
  TYPED_PANE="$pane"
}

# Runner names (D28): "<code>-<release>-R<n>" by default (scripts/run/name.py: the code of the
# folder the lead of the release works in (D45), else of the folder the window opens in,
# "Exp-2.1-R", "Exp-2.1-R2"), or the name given to start --new --name. Entries of the older form
# "<release> runner<n>" and "runner-<release>" stay valid and are resumed, listed, sent to and
# stopped under their own names.
# runner_name <release> [folder] returns the newest runner entry of the release that is live or
# resumable (reg newest; a live entry under the older key "runner-<release>" counts first and
# keeps its name); nothing live: the next unused name. A number is never reused within a release.
# next_runner_name <release> [folder] always returns the next unused name (start --new): the
# number after the highest of every runner entry of the release, old names included.
# Only the entries of the release folder of the call count (Release folder above).
runner_name() {
  local best
  find_release_folder "$1"
  best="$(reg newest "$1" "$RELEASE_FOLDER")"
  if [ -n "$best" ]; then echo "$best"; else next_runner_name "$1" "${2:-}"; fi
}

next_runner_name() {
  python3 -I "$SKILL_DIR/scripts/run/name.py" "$1" runner --cwd "${2:-$PWD}"
}

# find_release_folder <release>: set RELEASE_FOLDER to the release folder of the call, found from
# the folder the script is called from as every script finds a release (release_folder of
# scripts/lib/sessions.py, every link resolved); "" when none is found there.
find_release_folder() {
  RELEASE_FOLDER="$(python3 -I -B - "$SESSIONS_PY" "$1" <<'PY' 2>/dev/null || true
import importlib.util, sys
spec = importlib.util.spec_from_file_location("expedition_lib_sessions", sys.argv[1])
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
print(S.release_folder(sys.argv[2]))
PY
)"
}

# no_runner <release>: the one line of a command that finds no runner of the release folder of the
# call. It never takes the runner of another folder; nothing is typed.
no_runner() {
  if [ -n "$RELEASE_FOLDER" ]; then
    die "no runner of $1 in the release folder $RELEASE_FOLDER; nothing typed. Start one from that project: runner.sh start $1"
  fi
  die "no runner of $1, and no release folder of $1 found from $PWD; nothing typed. Run the command from the project of the release"
}

# resolve_name <release | window name>: the registry entry a command acts on. A release: the
# newest runner of the release folder of the call (reg newest); none: no_runner stops the command.
# A window name of the older form "<release> specs E<n>" (the address run/go.py stops a spec writer
# by): its entry when that belongs to the release folder of the call; else the fork entry of that
# release folder and epic under its default name (reg fork); else, when the entry belongs to another
# release folder, one line that names the release folder of the call, and nothing is typed or
# stopped. Any other name: as given.
resolve_name() {
  if [[ "$1" =~ ^v[0-9]+\.[0-9]+\.x$ ]]; then
    local best
    find_release_folder "$1"
    best="$(reg newest "$1" "$RELEASE_FOLDER")"
    [ -n "$best" ] || no_runner "$1"
    echo "$best"; return
  fi
  if [[ "$1" =~ ^(v[0-9]+\.[0-9]+\.x)\ specs\ (E[0-9]+)$ ]]; then
    local hit owner rel="${BASH_REMATCH[1]}" epic="${BASH_REMATCH[2]}"
    find_release_folder "$rel"
    owner="$(reg owner "$1" "$rel" "$RELEASE_FOLDER")"
    if [ -z "$(reg field "$1" uuid)" ] || [ "$owner" != mine ]; then
      hit="$(reg fork "$rel" "$epic" "$RELEASE_FOLDER")"
      if [ -n "$hit" ]; then echo "$hit"; return; fi
      if [ -n "$owner" ] && [ "$owner" != mine ]; then
        die "no spec writer of $rel $epic in the release folder ${RELEASE_FOLDER:-of the call}; \"$1\" is the entry of ${owner#other }, another release folder; nothing typed or stopped. Run the command from the project of the release"
      fi
    fi
  fi
  echo "$1"
}

# record_lead [name] [release]: inside a window, store the calling window as the lead of the release
# under registry key "lead" (Lead above), with the folder of the calling pane as "cwd"; an empty
# name keeps the recorded one of the release.
record_lead() {
  term_inside || return 0
  [ -z "${EXPEDITION_RUNNER:-}" ] || return 0
  local target pane folder pid info name="${1:-}" release="${2:-}" rfolder=""
  info="$(term_caller)"
  IFS=$'\037' read -r target pane folder pid <<< "$info"
  if [ -n "$release" ]; then find_release_folder "$release"; rfolder="$RELEASE_FOLDER"; fi
  reg lead "$release" "$name" "$(python3 -I -c 'import json,sys; print(json.dumps({"tmux": sys.argv[1], "pane": sys.argv[3], "session": sys.argv[2], "cwd": sys.argv[4], "folder": sys.argv[5]}))' "$target" "${CLAUDE_CODE_SESSION_ID:-}" "$pane" "$folder" "$rfolder")"
}

# watch_running: the pid file names a live nudge-watch.sh process; a stale pid file (no such
# process, or a pid reused by another program) is removed.
watch_running() {
  local pid
  pid="$(cat "$WATCH_PID" 2>/dev/null || true)"
  [ -n "$pid" ] || return 1
  if [[ "$pid" =~ ^[0-9]+$ ]] && ps -p "$pid" -o command= 2>/dev/null | grep -qF nudge-watch.sh; then
    return 0
  fi
  rm -f "$WATCH_PID"
  return 1
}

watch_start() {
  if watch_running; then echo "nudge watcher running (pid $(cat "$WATCH_PID"))"; return 0; fi
  mkdir -p "$STATE_DIR"
  nohup "$WATCHER" </dev/null >/dev/null 2>&1 &
  echo $! > "$WATCH_PID"
  disown 2>/dev/null || true
  echo "nudge watcher started (pid $(cat "$WATCH_PID"))"
}

watch_stop() {
  if watch_running; then kill "$(cat "$WATCH_PID")"; echo "nudge watcher stopped"; else echo "nudge watcher not running"; fi
  rm -f "$WATCH_PID"
}

# any_live: a runner or fork entry not stopped whose window is alive.
any_live() {
  local name state uuid target rest
  while IFS=$'\t' read -r name state uuid target rest; do
    [ -n "$name" ] || continue
    [ "$state" != stopped ] && on_handle "$target" window_alive "$target" && return 0
  done <<< "$(reg all)"
  return 1
}

cmd_watch() {
  [ $# -eq 1 ] || usage
  case "$1" in
    start) watch_start ;;
    stop) watch_stop ;;
    status)
      if watch_running; then echo "nudge watcher running (pid $(cat "$WATCH_PID"))"; else echo "nudge watcher not running"; fi ;;
    *) usage ;;
  esac
}

# session_model: the model of the calling session, from the last assistant line of its transcript
# (<projects>/*/$CLAUDE_CODE_SESSION_ID.jsonl, message.model, skipping "<synthetic>"); empty when
# not found.
session_model() {
  local sid="${CLAUDE_CODE_SESSION_ID:-}" f
  [ -n "$sid" ] || return 0
  f="$(ls "$PROJECTS"/*/"$sid".jsonl 2>/dev/null | head -1)"
  [ -n "$f" ] || return 0
  python3 -I - "$f" <<'PY' 2>/dev/null || true
import json, sys
model = ""
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if '"type":"assistant"' not in line:
        continue
    try:
        m = json.loads(line).get("message", {}).get("model", "")
    except Exception:
        continue
    if m and not m.startswith("<"):
        model = m
print(model)
PY
}

# Status and brief files: the name with spaces replaced by "-".
file_of() { echo "$STATE_DIR/${1// /-}"; }

# The settings of a runner or spec writer window: templates/runner-settings.json with {{skill}}
# set to this skill folder, written to the state folder, so its PreToolUse hook finds guard.py
# wherever the skill is installed (~/.claude/skills/, or .claude/skills/ of a project). Prints
# the path; a missing hook script would block every Bash call (exit 2 of python3).
settings_file() {
  local out="$STATE_DIR/runner-settings.json"
  mkdir -p "$STATE_DIR"
  python3 -I - "$SETTINGS_TEMPLATE" "$SKILL_DIR" "$out" <<'PY' || die "cannot write $out from $SETTINGS_TEMPLATE"
import json, os, sys
template, skill, out = sys.argv[1:4]
text = open(template, encoding="utf-8").read().replace("{{skill}}", json.dumps(skill)[1:-1])
json.loads(text)  # the filled file must stay valid JSON
tmp = out + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    fh.write(text)
os.replace(tmp, out)
PY
  [ -f "$SKILL_DIR/scripts/run/guard.py" ] || die "no $SKILL_DIR/scripts/run/guard.py: install the skill again"
  echo "$out"
}

check_release() {
  [[ "$1" =~ ^v[0-9]+\.[0-9]+\.x$ ]] || die "bad release '$1', expected like v0.9.x"
}

# new_cwd [PATH]: the absolute folder a new window opens in: PATH, else the caller's folder.
new_cwd() {
  if [ -n "${1:-}" ]; then
    [ -d "$1" ] || die "--cwd not a folder: $1"
    (cd "$1" && pwd)
  else
    pwd
  fi
}

cmd_start() {
  local release="" model="" new=0 from="" cwd_flag="" given=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --model) [ $# -ge 2 ] || usage; model="$2"; shift 2 ;;
      --name) [ $# -ge 2 ] || usage; given="$2"; shift 2 ;;
      --from) [ $# -ge 2 ] || usage; from="$2"; shift 2 ;;
      --cwd) [ $# -ge 2 ] || usage; cwd_flag="$2"; shift 2 ;;
      --new) new=1; shift ;;
      -*) usage ;;
      *) [ -z "$release" ] || usage; release="$1"; shift ;;
    esac
  done
  [ -n "$release" ] || usage
  check_release "$release"
  local cwd
  cwd="$(new_cwd "$cwd_flag")"
  find_release_folder "$release"
  local name rfolder="$RELEASE_FOLDER"
  if [ -n "$RESUME_NAME" ]; then
    # resume "<window name>" of a runner entry (D30): that entry, not the newest of the release.
    name="$RESUME_NAME"
  elif [ -n "$given" ]; then
    # A name of the owner's, used exactly as given.
    [ "$new" = 1 ] || die "--name needs --new"
    [[ "$given" != *[/\\\|\&$'\t\n']* ]] && [ "$given" != lead ] && ! [[ "$given" =~ ^v[0-9]+\.[0-9]+\.x$ ]] \
      || die "bad runner name '$given'"
    [ -z "$(reg field "$given" uuid)" ] || [ "$(reg field "$given" state)" = stopped ] \
      || die "'$given' is already a registry entry that is not stopped"
    name="$given"
  elif [ "$new" = 1 ]; then name="$(next_runner_name "$release" "$cwd")"; else name="$(runner_name "$release" "$cwd")"; fi
  # Model: --model; --new from a runner window keeps the calling runner's model;
  # else $EXPEDITION_RUNNER_MODEL, else opus.
  [ -n "$model" ] || [ "$new" != 1 ] || [ -z "${EXPEDITION_RUNNER:-}" ] || model="$(session_model)"
  [ -n "$model" ] || model="${EXPEDITION_RUNNER_MODEL:-opus}"
  mkdir -p "$STATE_DIR"

  local state uuid target resume=0
  state="$(reg field "$name" state)"
  uuid="$(reg field "$name" uuid)"
  target="$(reg field "$name" tmux)"
  record_lead "$from" "$release"
  if [ -n "$uuid" ] && [ "$state" != "stopped" ]; then
    if on_handle "$target" window_alive "$target"; then
      echo "$name already running in $target (session $uuid)"
      watch_start
      exit 0
    fi
    resume=1
    cwd="$(reg field "$name" cwd)"
    rfolder=""  # a resumed entry keeps the fields it has
  else
    uuid="$(python3 -I -c 'import uuid; print(uuid.uuid4())')"
  fi

  local brief
  brief="$(file_of "$name").brief.md"
  sed -e "s|{{release}}|$release|g" -e "s|{{name}}|$name|g" -e "s|{{brief}}|$brief|g" -e "s|{{skill}}|$SKILL_DIR|g" "$BRIEF_TEMPLATE" > "$brief"

  local prompt="ultracode. You are $name, the expedition runner for $release. Follow the appended brief. Reply with one line: ready."
  local settings
  settings="$(settings_file)" || exit 1
  local -a cmd=("$CLAUDE_BIN" -n "$name" --dangerously-skip-permissions --model "$model"
                --settings "$settings" --append-system-prompt-file "$brief")
  if [ "$resume" = 1 ]; then
    cmd+=(--resume "$uuid")
    prompt="ultracode. You are $name, resumed. Re-read the appended brief, then continue every epic that has a milestone in progress."
  else
    cmd+=(--session-id "$uuid")
  fi
  local typed
  typed="$(start_prompt "$prompt")" || cmd+=("$prompt")

  local line
  line="export EXPEDITION_RUNNER=$(printf '%q' "${name// /-}"); cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")"

  if ! term_inside; then
    term_text run_elsewhere
    echo "$line"
    exit 0
  fi

  [ -z "$typed" ] || check_waits
  local pane pid opened
  opened="$(term_open "$name" "$cwd" "$line")"
  IFS=$'\037' read -r target pane pid <<< "$opened"
  printf 'busy' > "$(file_of "$name").status"
  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "kind": "runner", "uuid": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[6], **({"orca_pid": sys.argv[7]} if sys.argv[7] else {}), "cwd": sys.argv[4], "release": sys.argv[5], **({"folder": sys.argv[8]} if sys.argv[8] else {}), "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$uuid" "$target" "$cwd" "$release" "$pane" "$pid" "$rfolder")"
  [ -z "$typed" ] || type_start "$name" "$typed"
  if [ "$resume" = 1 ]; then
    echo "$name resumed in $target (session $uuid)"
  else
    echo "$name started in $target (session $uuid)"
  fi
  watch_start
}

# list [<release>]: every entry, its release folder last; with a release, the entries of the
# release folder of the call only (Release folder above).
cmd_list() {
  local rows
  if [ -n "${1:-}" ]; then
    find_release_folder "$1"
    rows="$(reg list "$1" "$RELEASE_FOLDER")"
    if [ -z "$rows" ]; then
      echo "no runners of $1 in the release folder ${RELEASE_FOLDER:-(none found from $PWD)}"
      return 0
    fi
  else
    rows="$(reg list)"
  fi
  if [ -z "$rows" ]; then
    echo "no runners"
    return 0
  fi
  local name state uuid target release started cwd kind where status
  while IFS=$'\t' read -r name state uuid target release started cwd kind where; do
    status="-"
    if [ "$state" != "stopped" ]; then
      if on_handle "$target" window_alive "$target"; then
        [ "$kind" = fork ] || status="$(cat "$(file_of "$name").status" 2>/dev/null || echo unknown)"
      elif [ "$kind" = fork ]; then
        status="dead (fork resumes it)"
      else
        status="dead (start resumes it)"
      fi
    fi
    printf '%s\t%s\t%s\t%s\t%s\tstarted %s\t%s\t%s\t%s\n' "$name" "$state" "$status" "$target" "$uuid" "$started" "$release" "$kind" "$where"
  done <<< "$rows"
  # One session on several entries that are not stopped: resume would revive the wrong session.
  awk -F'\t' '$2 != "stopped" && $3 != "-" { if ($3 in seen) printf "warning: %s and %s share session %s; fix the entry that is not that session (runner.sh adopt registers a session with its own uuid)\n", seen[$3], $1, $3; else seen[$3] = $1 }' <<< "$rows" >&2
}

cmd_stop() {
  [ $# -eq 1 ] || usage
  local name target
  name="$(resolve_name "$1")"
  [ -n "$(reg field "$name" state)" ] || die "no registry entry for $name"
  target="$(reg field "$name" tmux)"
  if on_handle "$target" window_alive "$target"; then
    on_handle "$target" term_close "$target"
  fi
  reg put "$name" '{"state": "stopped"}'
  if [ "$(reg field "$name" kind)" != fork ]; then
    printf 'stopped' > "$(file_of "$name").status"
  fi
  echo "$name stopped"
  if ! any_live && watch_running; then watch_stop; fi
}

cmd_fork() {
  local release="" epic="" ids="" from="" prompt="" model="${EXPEDITION_FORK_MODEL:-fable}" cwd_flag=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --model) [ $# -ge 2 ] || usage; model="$2"; shift 2 ;;
      --from) [ $# -ge 2 ] || usage; from="$2"; shift 2 ;;
      --cwd) [ $# -ge 2 ] || usage; cwd_flag="$2"; shift 2 ;;
      --prompt) [ $# -ge 2 ] || usage; prompt="$2"; shift 2 ;;  # tests only: replaces the prompt
      -*) usage ;;
      *)
        if [ -z "$release" ]; then release="$1"
        elif [ -z "$epic" ]; then epic="$1"
        elif [ -z "$ids" ]; then ids="$1"
        else usage
        fi
        shift ;;
    esac
  done
  [ -n "$release" ] && [ -n "$epic" ] && [ -n "$ids" ] || usage
  check_release "$release"
  [[ "$epic" =~ ^E[0-9]+$ ]] || die "bad epic '$epic', expected like E3"
  [ -n "$from" ] || die "--from <lead session name> is required"
  record_lead "$from" "$release"
  local name="$release specs $epic" cwd target uuid resume=0 parent="${CLAUDE_CODE_SESSION_ID:-}" rfolder
  cwd="$(new_cwd "$cwd_flag")"
  find_release_folder "$release"
  rfolder="$RELEASE_FOLDER"
  # Window name (D28): "<code>-<release>-E<n>" (scripts/run/name.py, which never gives the name of
  # an entry of another release folder); a live or resumable entry of the older form
  # "<release> specs E<n>" of this release folder keeps its name.
  if [ -z "$(reg field "$name" uuid)" ] || [ "$(reg field "$name" state)" = stopped ] \
      || [ "$(reg owner "$name" "$release" "$rfolder")" != mine ]; then
    name="$(python3 -I "$SKILL_DIR/scripts/run/name.py" "$release" "$epic" --cwd "$cwd")"
  fi
  local owner
  owner="$(reg owner "$name" "$release" "$rfolder")"
  [ -z "$owner" ] || [ "$owner" = mine ] || die "$name is the entry of ${owner#other }, another release folder; nothing started. Run fork from the project of the release"
  uuid="$(reg field "$name" uuid)"
  if [ -n "$uuid" ] && [ "$(reg field "$name" state)" != stopped ]; then
    target="$(reg field "$name" tmux)"
    if on_handle "$target" window_alive "$target"; then
      echo "$name already running in $(reg field "$name" tmux)"
      exit 0
    fi
    # A live entry whose window is gone: resume the fork's own session, never fork again.
    resume=1
    cwd="$(reg field "$name" cwd)"
    parent="$(reg field "$name" parent)"
    rfolder=""  # a resumed entry keeps the fields it has
  else
    [ -n "$parent" ] || die "CLAUDE_CODE_SESSION_ID is unset: run fork from the lead session"
    uuid="$(python3 -I -c 'import uuid; print(uuid.uuid4())')"
  fi
  if [ "$resume" = 1 ]; then
    prompt="Resumed. Finish the task of the first prompt of this session, then stop. The lead is now $from: send the SPECS line to $from, unless you sent it already."
  elif [ -z "$prompt" ]; then
    prompt="You are the spec writer for epic $epic of $release, decisions $ids. You hold the lead's full context. First read the epic file plan/epics/$epic.md in the release folder and every file its Notes name. Then read reference/plan.md of the expedition skill whole and follow Writing the specs of an epic: fill the Files column of the epic's Ownership table (the files each decision changes, as the project writes the paths); cut the epic into specs weighing the three aims; write the specs with plan/new_spec.py; run epics/table.py $release $epic <spec numbers> to complete the table; check the plan with that output and your own judgment and regroup the specs if a clearly better cut exists; then reply by SendMessage to $from with one line: SPECS $epic <spec numbers>. A typed line LEAD <name> means the lead has a new name: send the SPECS line to that name, send no reply to the LEAD line, and go on with your work. A SPECS line that you sent already is not sent again. Do nothing else."
  fi
  local -a cmd
  local settings
  settings="$(settings_file)" || exit 1
  if [ "$resume" = 1 ]; then
    cmd=("$CLAUDE_BIN" --resume "$uuid" -n "$name" --dangerously-skip-permissions --model "$model"
         --settings "$settings")
  else
    cmd=("$CLAUDE_BIN" --resume "$parent" --fork-session --session-id "$uuid" -n "$name"
         --dangerously-skip-permissions --model "$model" --settings "$settings")
  fi
  local typed
  typed="$(start_prompt "$prompt")" || cmd+=("$prompt")
  local line
  line="cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")"
  if ! term_inside; then
    term_text run_elsewhere
    echo "$line"
    exit 0
  fi
  [ -z "$typed" ] || check_waits
  local pane pid opened
  opened="$(term_open "$name" "$cwd" "$line" started inline)"
  IFS=$'\037' read -r target pane pid <<< "$opened"
  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "kind": "fork", "uuid": sys.argv[6], "parent": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[7], **({"orca_pid": sys.argv[8]} if sys.argv[8] else {}), "cwd": sys.argv[4], "release": sys.argv[5], **({"folder": sys.argv[9]} if sys.argv[9] else {}), "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$parent" "$target" "$cwd" "$release" "$uuid" "$pane" "$pid" "$rfolder")"
  [ -z "$typed" ] || type_start "$name" "$typed"
  if [ "$resume" = 1 ]; then
    echo "$name resumed in $target (session $uuid, model $model)"
  else
    echo "$name started in $target (session $uuid, fork of $parent, model $model)"
  fi
  # A spec writer can work before the first runner starts: it needs the note watcher too (D33).
  watch_start
}

# resume <release | "<window name>">: the kind of the registry entry picks the path (D30), not the
# form of the argument; an entry with no kind is a runner, as in list. A runner, found by its
# release or by its window name ("Exp-2.1-R", "v2.1.x runner3"): a live window gets "ultracode
# resume" typed in; a dead one is started again as start resumes it (the runner's model, the brief,
# the voice line), and it is the session of the named entry that comes back. A fork: a live window
# gets "resume" typed in, or, when the registry holds the name of the lead of its release folder
# (key "lead"), a prompt that names that lead as the target of the SPECS line (D83); a dead fork
# whose session transcript exists is resumed in a new window, with the same word or prompt
# beside the lead's with its name ("claude --resume <uuid>", the voice line typed first, Voice
# above); otherwise (entry stopped, no transcript, not inside a window) its claude --resume line is
# printed with the reason. Never stop a window on a usage limit.
cmd_resume() {
  [ $# -eq 1 ] || usage
  local name target uuid state line release=""
  name="$(resolve_name "$1")"
  uuid="$(reg field "$name" uuid)"
  [ -n "$uuid" ] || die "no registry entry for $name"
  if [[ "$1" =~ ^v[0-9]+\.[0-9]+\.x$ ]]; then
    release="$1"
  elif [ "$(reg field "$name" kind)" != fork ]; then
    # A runner named by its window name: its release from the entry, else from an older name
    # ("<release> runner<n>", "runner-<release>"). None found: the fork path, as before D30.
    release="$(reg field "$name" release)"
    if ! [[ "$release" =~ ^v[0-9]+\.[0-9]+\.x$ ]]; then
      release=""
      if [[ "$name" =~ ^(v[0-9]+\.[0-9]+\.x)\ runner[0-9]+$ ]] || [[ "$name" =~ ^runner-(v[0-9]+\.[0-9]+\.x)$ ]]; then
        release="${BASH_REMATCH[1]}"
      fi
    fi
  fi
  if [ -n "$release" ]; then line="ultracode resume"; else line="resume"; fi
  # A spec writer (D83): a prompt that names the lead of its release folder of today as the target
  # of the SPECS line; no lead name in the registry: the word resume, as before.
  if [ -z "$release" ] && [ "$(reg field "$name" kind)" = fork ]; then
    local frel lead=""
    frel="$(reg field "$name" release)"
    if [[ "$frel" =~ ^v[0-9]+\.[0-9]+\.x$ ]]; then
      find_release_folder "$frel"
      lead="$(reg leadname "$frel" "$RELEASE_FOLDER")"
    fi
    [ -z "$lead" ] || line="Resumed. Finish the task of the first prompt of this session, then stop. The lead is now $lead: send the SPECS line to $lead, unless you sent it already."
  fi
  state="$(reg field "$name" state)"
  target="$(reg field "$name" tmux)"
  if on_handle "$target" window_alive "$target"; then
    type_into "$name" "$line"
    echo "typed into $target ($TYPED_PANE): $line"
  elif [ -n "$release" ]; then
    [ "$state" != "stopped" ] || reg put "$name" '{"state": "running"}'
    [[ "$1" =~ ^v[0-9]+\.[0-9]+\.x$ ]] || RESUME_NAME="$name"
    cmd_start "$release"
  else
    local cwd why="" pane settings
    cwd="$(reg field "$name" cwd)"
    settings="$(settings_file)" || exit 1
    local -a cmd=("$CLAUDE_BIN" --resume "$uuid" -n "$name" --dangerously-skip-permissions
                  --model "${EXPEDITION_FORK_MODEL:-fable}" --settings "$settings")
    local typed=""
    if [ "$state" = stopped ]; then why="the entry is stopped"
    elif ! transcript_exists "$uuid"; then why="no transcript $uuid.jsonl under $PROJECTS"
    elif ! term_inside; then why="$(term_text not_inside)"
    elif [ ! -d "$cwd" ]; then why="its folder $cwd is gone"
    fi
    if [ -n "$why" ]; then
      cmd+=("$line")
      echo "$name window is gone and is not reopened ($why). Resume it in a terminal of its own:"
      echo "cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")"
      return 0
    fi
    typed="$(start_prompt "$line")" || cmd+=("$line")
    [ -z "$typed" ] || check_waits
    local pid opened
    opened="$(term_open "$name" "$cwd" "cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")" resumed inline)"
    IFS=$'\037' read -r target pane pid <<< "$opened"
    reg put "$name" "$(python3 -I -c 'import json,sys; print(json.dumps({"tmux": sys.argv[1], "pane": sys.argv[2], **({"orca_pid": sys.argv[3]} if sys.argv[3] else {}), "state": "running"}))' "$target" "$pane" "$pid")"
    [ -z "$typed" ] || type_start "$name" "$typed"
    echo "$name resumed in $target (session $uuid)"
  fi
}

# adopt <release> [--uuid UUID] [--pane PANE] [--replaces <name>]: a claude session that runs
# already (a runner opened by hand from a handoff, a session that takes the runner role over) gets
# its own entry under the next unused runner name (Names above; "Exp-2.1-R3" after "Exp-2.1-R2",
# "Exp-2.1-R4" after "v2.1.x runner3"), with its own session uuid, its pane
# and window and the pane's folder; the window is renamed to that name and the brief file written.
# Defaults: the calling session ($CLAUDE_CODE_SESSION_ID, the calling pane). --replaces marks the entry
# it takes over stopped (its window is left alone). Refuses a uuid with no transcript, and a uuid
# another entry that is not stopped holds. The session keeps the settings it started with, so its
# busy or idle status file is written only when it was started with templates/runner-settings.json.
cmd_adopt() {
  local release="" uuid="${CLAUDE_CODE_SESSION_ID:-}" pane="$(term_caller_pane)" replaces=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --uuid) [ $# -ge 2 ] || usage; uuid="$2"; shift 2 ;;
      --pane) [ $# -ge 2 ] || usage; pane="$2"; shift 2 ;;
      --replaces) [ $# -ge 2 ] || usage; replaces="$2"; shift 2 ;;
      -*) usage ;;
      *) [ -z "$release" ] || usage; release="$1"; shift ;;
    esac
  done
  [ -n "$release" ] || usage
  check_release "$release"
  [ -n "$uuid" ] || die "no session id: run adopt inside the session, or pass --uuid"
  transcript_exists "$uuid" || die "no transcript $uuid.jsonl under $PROJECTS: not a session id"
  local held
  held="$(reg uuid "$uuid")"
  if [ -n "$held" ]; then
    # The session moved to another window (a restart with claude --resume): the entry follows it.
    if [ -n "$pane" ] && on_handle "$pane" term_pane_exists "$pane"; then
      local now_target now_pane now_pid info
      info="$(on_handle "$pane" term_pane "$pane")"
      IFS=$'\037' read -r now_target now_pane now_pid <<< "$info"
      if [ "$now_target" != "$(reg field "$held" tmux)" ] || [ "$now_pane" != "$(reg field "$held" pane)" ]; then
        reg put "$held" "$(python3 -I -c 'import json,sys; print(json.dumps({"tmux": sys.argv[1], "pane": sys.argv[2], **({"orca_pid": sys.argv[3]} if sys.argv[3] else {}), "state": "running"}))' "$now_target" "$now_pane" "$now_pid")"
        echo "session $uuid is the registry entry '$held': window updated to $now_target"
        return 0
      fi
    fi
    echo "session $uuid is already the registry entry '$held'"
    return 0
  fi
  [ -z "$replaces" ] || [ -n "$(reg field "$replaces" uuid)" ] || die "no registry entry for $replaces"
  local name target="" cwd pid="" info
  cwd="$(pwd)"
  if [ -n "$pane" ] && on_handle "$pane" term_pane_exists "$pane"; then
    info="$(on_handle "$pane" term_pane "$pane")"
    IFS=$'\037' read -r target pane pid <<< "$info"
    cwd="$(on_handle "$pane" term_pane_folder "$pane")"
  else
    pane=""
  fi
  name="$(next_runner_name "$release" "$cwd")"
  find_release_folder "$release"
  [ -z "$target" ] || on_handle "$target" term_rename "$target" "$name"
  mkdir -p "$STATE_DIR"
  sed -e "s|{{release}}|$release|g" -e "s|{{name}}|$name|g" -e "s|{{brief}}|$(file_of "$name").brief.md|g" -e "s|{{skill}}|$SKILL_DIR|g" "$BRIEF_TEMPLATE" > "$(file_of "$name").brief.md"
  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "uuid": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[4], **({"orca_pid": sys.argv[7]} if sys.argv[7] else {}), "cwd": sys.argv[5], "release": sys.argv[6], **({"folder": sys.argv[8]} if sys.argv[8] else {}), "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$uuid" "$target" "$pane" "$cwd" "$release" "$pid" "$RELEASE_FOLDER")"
  [ -z "$replaces" ] || reg put "$replaces" '{"state": "stopped"}'
  echo "$name registered: session $uuid in ${target:-$(term_text no_window)}${replaces:+, $replaces marked stopped}"
}

# send --confirm waits (D19 asks for short waits; a test sets them through the environment):
# - for the input box: a claude session that starts or resumes draws its input box once it has
#   loaded, in seconds on a fresh session and longer with a long transcript to resume; 40 s
#   leaves room for that, and 40 + 20 + 20 = 80 s keeps a whole call, and the go that runs it,
#   inside the 120 s limit of a shell call.
# - for the transcript, after each typing: claude writes a typed line within a second, as a user
#   message when idle or as a queue "enqueue" entry when busy; 20 s leaves room for a slow machine.
SEND_READY="${EXPEDITION_SEND_READY:-40}"
SEND_WAIT="${EXPEDITION_SEND_WAIT:-20}"
# Each wait checks twice a second: often enough that a ready window costs no wait a person sees,
# rare enough that the window and python calls cost nothing.
SEND_POLL=0.5

# input_box <pane>: the input box is the text between the last two rule lines of the pane.
input_box() {
  on_handle "$1" term_screen "$1" \
    | awk '/^[[:space:]]*─/ { n++; box[n] = buf; buf = ""; next } { buf = buf $0 } END { print box[n] }'
}

# box_shown <pane>: the pane shows the input box, two rule lines or more.
box_shown() {
  [ "$(on_handle "$1" term_screen "$1" 2>/dev/null | grep -c '^[[:space:]]*─')" -ge 2 ]
}

# wait_ready <name> [<what to do>]: wait up to SEND_READY seconds until the entry's pane runs claude
# and shows the input box; fail with one line, nothing typed, that ends with <what to do>.
wait_ready() {
  local pane end=$((SECONDS + SEND_READY))
  while :; do
    pane="$(entry_pane "$1")"
    if [ -n "$pane" ] && on_handle "$pane" pane_typable "$pane" && box_shown "$pane"; then return 0; fi
    [ "$SECONDS" -lt "$end" ] || die "$1: the window takes no input after $SEND_READY s; nothing typed. ${2:-Look at its window, then send again}"
    sleep "$SEND_POLL"
  done
}

# transcript_size <uuid>: the byte size of the session transcript now, 0 when it has none yet.
transcript_size() {
  local f
  f="$(ls "$PROJECTS"/*/"$1".jsonl 2>/dev/null | head -1)"
  if [ -n "$f" ]; then wc -c < "$f" | tr -d ' '; else echo 0; fi
}

# transcript_has <uuid> <offset> <since> <text>: the transcript holds <text> in a user message or
# a queue "enqueue" entry written after byte <offset> and not before the UTC time <since>, so a
# line of an earlier call never counts.
transcript_has() {
  python3 -I - "$PROJECTS" "$@" <<'PY'
import datetime, glob, json, sys
projects, uuid, offset, since, text = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
files = glob.glob(f"{glob.escape(projects)}/*/{uuid}.jsonl")
if not files:
    sys.exit(1)
since = datetime.datetime.fromisoformat(since)
with open(files[0], "rb") as f:
    data = f.read()
# A transcript that shrank was replaced: read it whole, the time filter keeps old lines out.
data = data[offset:] if len(data) >= offset else data
for raw in data.decode("utf-8", "replace").splitlines():
    try:
        e = json.loads(raw)
    except ValueError:
        continue
    try:
        if datetime.datetime.fromisoformat(e.get("timestamp", "").replace("Z", "+00:00")) < since:
            continue
    except ValueError:
        continue
    if e.get("type") == "queue-operation" and e.get("operation") == "enqueue":
        body = e.get("content")
    elif e.get("type") == "user":
        body = (e.get("message") or {}).get("content")
    else:
        continue
    if isinstance(body, list):
        body = " ".join(b.get("text", "") for b in body if isinstance(b, dict))
    if isinstance(body, str) and text in body:
        sys.exit(0)
sys.exit(1)
PY
}

# type_line <name> <line>: type the line and submit it; a long line can stay in the input box
# after the first Enter: check, send Enter once more. The check looks for the first line of the
# text, cut to 40 characters (enough to know the line in the box, short enough for one row of
# it): grep reads each line of a pattern as a pattern of its own, and an empty one matches always.
type_line() {
  local first="${2%%$'\n'*}"
  type_into "$1" "$2"
  sleep 1
  if input_box "$TYPED_PANE" | grep -qF -- "${first:0:40}" && on_handle "$TYPED_PANE" pane_typable "$TYPED_PANE"; then
    on_handle "$TYPED_PANE" term_enter "$TYPED_PANE" >&2
  fi
}

# confirm_line <name> <uuid> <offset> <since> <text>: wait up to SEND_WAIT seconds for the text in
# the transcript.
confirm_line() {
  local end=$((SECONDS + SEND_WAIT))
  while :; do
    transcript_has "$2" "$3" "$4" "$5" && return 0
    [ "$SECONDS" -lt "$end" ] || return 1
    sleep "$SEND_POLL"
  done
}

# check_waits: the two waits are whole numbers of seconds, else stop before anything is typed.
check_waits() {
  [[ "$SEND_READY" =~ ^[1-9][0-9]*$ ]] || die "EXPEDITION_SEND_READY='$SEND_READY' is not a whole number of seconds; unset it or set it like 40"
  [[ "$SEND_WAIT" =~ ^[1-9][0-9]*$ ]] || die "EXPEDITION_SEND_WAIT='$SEND_WAIT' is not a whole number of seconds; unset it or set it like 20"
}

# The voice line typed first into a new or resumed runner or spec writer window (D26). Unset: the
# default; set empty: no voice line, and the start prompt goes on the claude command line.
VOICE="${EXPEDITION_VOICE-/caveman:ultracave}"

# start_prompt <prompt>: print the prompt and succeed when it is to be typed after the voice line
# (inside a window, a voice line set); fail when it goes on the claude command line.
start_prompt() {
  term_inside && [ -n "$VOICE" ] || return 1
  printf '%s' "$1"
}

# type_start <name> <prompt>: wait until the new window takes input, type the voice line, then type
# the start prompt and wait until it is in the transcript; not there: type it once more; still not
# there: stop with one line. The voice line is not checked: a session without the caveman plugin
# writes nothing for it.
type_start() {
  local uuid offset since try
  uuid="$(reg field "$1" uuid)"
  offset="$(transcript_size "$uuid")"
  since="$(python3 -I -c 'import datetime; print(datetime.datetime.now(datetime.timezone.utc).isoformat())')"
  wait_ready "$1" "Look at its window, then type $VOICE and the start prompt there: $2"
  type_line "$1" "$VOICE"
  for try in 1 2; do
    wait_ready "$1" "Look at its window, then type the start prompt there: $2"
    type_line "$1" "$2"
    confirm_line "$1" "$uuid" "$offset" "$since" "$2" && return 0
  done
  die "$1: the start prompt is not in the transcript after 2 tries. Look at its window, then type the prompt there: $2"
}

cmd_send() {
  local from="" confirm=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --confirm) confirm=1; shift ;;
      --from) [ $# -ge 2 ] || usage; from="$2"; shift 2 ;;
      *) break ;;
    esac
  done
  [ $# -eq 2 ] || usage
  [ "$confirm" = 0 ] || check_waits
  local name line="ultracode $2" target i release lead_name
  name="$(resolve_name "$1")"
  # The release of the call: the argument, else the release of the entry it names.
  if [[ "$1" =~ ^v[0-9]+\.[0-9]+\.x$ ]]; then release="$1"; else release="$(reg field "$name" release)"; fi
  [[ "$release" =~ ^v[0-9]+\.[0-9]+\.x$ ]] || release=""
  # A LEAD line holds the session name only (D39): checked before anything is typed or stored.
  lead_name="$(sed -nE 's/^LEAD (.+)$/\1/p' <<< "$2")"
  if [ -n "$lead_name" ] && [ -n "${CLAUDE_CODE_SESSION_ID:-}" ]; then
    [ -n "$release" ] || die "$name has no release in the registry; nothing typed. Send the LEAD line to the release: runner.sh send <release> \"$2\""
    python3 -I "$SKILL_DIR/scripts/run/name.py" "$release" lead --check "$lead_name" || exit 1
  fi
  # The lead name: --from, else the "from <name>" that ends a RUN or HELLO line, else the name
  # of a "LEAD <name>" line. A LEAD line from outside a Claude session stores no lead entry.
  [ -n "$from" ] || from="$(sed -nE 's/.* from ([^ ]+)$/\1/p' <<< "$2")"
  [ -n "$from" ] || from="$lead_name"
  if [ -z "$lead_name" ] || [ -n "${CLAUDE_CODE_SESSION_ID:-}" ]; then record_lead "$from" "$release"; fi
  [ -n "$(reg field "$name" uuid)" ] || die "no registry entry for $name"
  local kind
  kind="$(reg field "$name" kind)"
  if [ "$kind" = fork ]; then
    # A spec writer (D83): a stopped one is done or given up and is not resumed; a gone window is
    # reopened by resume, not by start.
    [ "$(reg field "$name" state)" != "stopped" ] || die "$name is stopped: a stopped spec writer is not resumed; nothing typed"
    target="$(reg field "$name" tmux)"
    on_handle "$target" window_alive "$target" || die "$name window is gone: runner.sh resume \"$name\" resumes it"
  fi
  [ "$(reg field "$name" state)" != "stopped" ] || die "$name is stopped: runner.sh start $1"
  target="$(reg field "$name" tmux)"
  on_handle "$target" window_alive "$target" || die "$name window is gone: runner.sh start $1 resumes it"
  if [ "$confirm" = 0 ]; then
    type_line "$name" "$line"
    echo "typed into $target ($TYPED_PANE): $line"
    return 0
  fi
  local uuid offset since try
  uuid="$(reg field "$name" uuid)"
  # The mark of this call: only an entry written after it counts.
  offset="$(transcript_size "$uuid")"
  since="$(python3 -I -c 'import datetime; print(datetime.datetime.now(datetime.timezone.utc).isoformat())')"
  wait_ready "$name"
  # Two typings: the second covers a line that a window lost although it showed its input box.
  for try in 1 2; do
    type_line "$name" "$line"
    if confirm_line "$name" "$uuid" "$offset" "$since" "$2"; then
      echo "typed into $target ($TYPED_PANE): $line"
      return 0
    fi
  done
  die "$name: the line is not in the transcript after 2 tries. Look at its window, then send again"
}

sub=""
[ $# -ge 1 ] || usage
sub="$1"; shift
# Each entry follows its window (term_heal of the tool of each entry).
case "$sub" in
  start|list|stop|send|resume|fork|adopt) each_tool "$REGISTRY" term_heal "$REGISTRY" >/dev/null 2>&1 || true ;;
esac
case "$sub" in
  start) cmd_start "$@" ;;
  list) [ $# -le 1 ] || usage; cmd_list "${1:-}" ;;
  stop) cmd_stop "$@" ;;
  send) cmd_send "$@" ;;
  resume) cmd_resume "$@" ;;
  fork) cmd_fork "$@" ;;
  adopt) cmd_adopt "$@" ;;
  watch) cmd_watch "$@" ;;
  *) usage ;;
esac
