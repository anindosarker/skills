#!/usr/bin/env python3
"""Default session names of a release (D28): "<code>-<release>-<role>".

Usage: python3 -I run/name.py <release> lead|runner|E<n> [--cwd PATH] [--apply] [--current NAME]
       python3 -I run/name.py <release> lead --check NAME

Prints the default name of a session of the release:
- <code>: from the name of the folder the lead of the release works in (D45), so every session
  of one release has the same code. The folder, in this order: for the roles runner and E<n>, the
  "cwd" of the lead entry of the release in the registry (below), else --cwd, else the folder the
  script is called from; for the role lead, the folder of the calling pane inside a window
  (the folder its session was started in), else --cwd, else the folder the script is called from. One
  word: its first 3 letters as written ("Expedition": "Exp"; a shorter word whole). Several words,
  split at "-", "_", "." or a space: the first letter of each, lower case ("web-template": "wt",
  "my_app.v2": "mav").
- <release>: the release without "v" and ".x" ("v2.1.x": "2.1").
- "<code>-<release>" is the short name of the release (D81, short_name): the dashboard page shows
  it in its tab and at its top left.
- role "lead": "L". Role "E<n>": the spec writer of epic n, "E<n>"; when an entry of that name
  belongs to another release folder (below), "E<n>-2", then "E<n>-3": a name is the key of one
  entry and is never used two times. Role "runner": the next
  unused runner name of the release in the registry, "R" for the first, then "R2", "R3": the
  number after the highest one of every runner entry of the release, stopped ones and entries of
  the older form "<release> runner<n>" included (after "v2.1.x runner3" comes "Exp-2.1-R4").

--apply (role lead only): give the calling lead session its default name once. The name is
"<code>-<release>-L", or the next number when the lead entry of the release in the registry is of
another session (a new lead session, not a roll over): "-L2" after "-L", "-L3" after "-L2".
- Does nothing when the session's name already starts with "<code>-<release>-L" (a rolled-over
  lead keeps its number), and nothing when this command renamed the lead of the release in this
  session before and the session has a name (the owner may have chosen another one since). A
  session with no name is named again: the line of the call before was lost. One line says why;
  exit 0.
- Refuses in a session that is not a lead: when a registry entry that is not stopped holds
  CLAUDE_CODE_SESSION_ID (its "uuid") as a spec writer (kind "fork") or a runner, exit 1 with one
  line that names the entry and what to do; nothing typed, nothing written, no LEAD line sent. A
  spec writer is a copy of the lead session and may go on as a lead.
- Not inside a window: prints the line "/rename <name>" for the owner to type; exit 0.
- Inside a window: the owner may be typing his next message while the lead works, and a line typed
  into his text is lost and spoils it. So it types only into an empty input box, and waits up to
  BOX_WAIT seconds for one. After the line it waits up to TITLE_WAIT seconds for the new name in
  the transcript. A box with text, or no new name: one line "not renamed yet: ...", exit 0, and
  nothing is recorded, so the next call tries again (lead/step.py makes it, by itself). A session
  with no transcript cannot be checked: the line counts as typed.
- Then it records the name as
  the lead of the release under registry key "lead" (as runner.sh records the lead: the entry
  "releases" -> "<release>" and the top-level fields, {"tmux", "pane", "session", "name", "cwd"},
  "cwd" the folder of the calling pane), and sends "LEAD <name>" with runner.sh send --confirm
  to the live runner of the release, then to each live spec writer of the release folder by its
  window name (D83, lead_windows), so their replies go to the new name. One line for each window;
  a failed send does not stop the next one, and the command then ends with exit 1. All sends share
  LEAD_BUDGET seconds; a send that gets no time, or runs out of it, gives "no answer in time".
The session's name is --current, else its title, else the name of the lead of the release in the
registry (its entry under "releases", else the top-level name of key "lead", the old form) when the
"session" of that entry is CLAUDE_CODE_SESSION_ID (Q77; with no CLAUDE_CODE_SESSION_ID, any). The
title is the last "custom-title" record of the session transcript
(<projects>/*/$CLAUDE_CODE_SESSION_ID.jsonl, set by /rename or claude -n). What this command
renamed is kept in <state dir>/lead-names.json, one entry per release: {"name", "session"}.

--check NAME (role lead only; runner.sh send runs it on a "LEAD <name>" line, D39): exit 0 when
NAME is the title of the calling session, or the name that --apply gave this session (its entry
for the release in lead-names.json with the same session id: the typed /rename is not in the
transcript yet when --apply sends its LEAD line). Otherwise exit 1 with one line: the session has
a name, "a LEAD line holds the session name only: send "LEAD <title>""; it has none, "this
session has no name: run run/name.py <release> lead --apply". No CLAUDE_CODE_SESSION_ID: exit 0.

Release folder (spec 24, module 1.6.4): two projects on one machine can have a release of the same
name. The lead entry and every runner looked up here are those of the release folder of the call,
found from the folder the script is called from (release_folder and same_folder of
scripts/lib/sessions.py; --cwd does not change it): the lead entry under "folders" -> <release
folder> of key "lead", else the entry under "releases" -> "<release>" when it belongs to that
folder. --apply writes the lead entry with the field "folder" under all three ("folders",
"releases" and the top-level fields). The next runner number counts the runner entries of the
release of every project, so a runner name is never used two times.

The names are a default, not a rule: the owner can rename any session at any time, and the
scripts find a session by its registry entry, not by its name.

Env (tests): EXPEDITION_REGISTRY, EXPEDITION_STATE_DIR, EXPEDITION_PROJECTS, and the test variable
of each tool (reference/transport.md). The terminal steps are those of scripts/run/transport/ (D62).
"""
import argparse
import fcntl
import glob
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RELEASE_RE = re.compile(r"^v(\d+\.\d+)\.x$")
HOME = Path.home()
REGISTRY = Path(os.environ.get("EXPEDITION_REGISTRY") or HOME / ".claude" / "expedition-runners.json")
STATE_DIR = Path(os.environ.get("EXPEDITION_STATE_DIR") or HOME / ".claude" / "expedition-runners")
PROJECTS = os.environ.get("EXPEDITION_PROJECTS") or str(HOME / ".claude" / "projects")
RUNNER_SH = Path(__file__).resolve().parent / "runner.sh"


def sessions():
    """scripts/lib/sessions.py, loaded once by its path: the release folder rule (spec 24)."""
    if "S" not in _TRANSPORT:
        import importlib.util
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("expedition_lib_sessions", Path(__file__).resolve().parent.parent / "lib" / "sessions.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _TRANSPORT["S"] = mod
    return _TRANSPORT["S"]


def call_folder(release):
    """The release folder of the call: found from the folder the script is called from."""
    if "folder" not in _TRANSPORT:
        _TRANSPORT["folder"] = sessions().release_folder(release)
    return _TRANSPORT["folder"]


def die(msg, code=1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def code_of(folder):
    """The short code of a folder name: one word, its first 3 letters; several, their initials."""
    base = Path(os.path.abspath(folder)).name  # the name as the session sees it: no link resolved
    words = [w for w in re.split(r"[-_. ]+", base) if w]
    if not words:
        return "root"  # the folder "/" has no name; a fixed word keeps the name valid
    if len(words) == 1:
        return words[0][:3]
    return "".join(w[0] for w in words).lower()


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, ValueError):
        return {}


def write_json(path, change):
    """Read, change and write a JSON file under an exclusive lock on "<path>.lock", replaced by
    rename (the protocol of runner.sh reg), so two writers never lose an entry."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path) + ".lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = read_json(path)
        change(data)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps(data, indent=2) + "\n")
        os.replace(tmp, path)


def runner_number(name, release):
    """The number of a runner entry name: "<release> runner<n>" and "...-R<n>" give n, "...-R"
    and the oldest key "runner-<release>" give 1, a name of the owner's gives 0."""
    m = re.match(re.escape(release) + r" runner(\d+)$", name)
    if m:
        return int(m.group(1))
    m = re.search(r"-R(\d*)$", name)
    if m:
        return int(m.group(1) or 1)
    return 1 if name == f"runner-{release}" else 0


def next_runner(data, release, prefix):
    rel_entries = [n for n, e in data.items() if n != "lead" and isinstance(e, dict)
                   and e.get("kind", "runner") == "runner"
                   and (e.get("release") == release
                        or re.match(re.escape(release) + r" runner\d+$", n) or n == f"runner-{release}")]
    n = max([runner_number(x, release) for x in rel_entries] + [len(rel_entries)]) + 1
    while True:
        name = f"{prefix}R" if n == 1 else f"{prefix}R{n}"
        if name not in data:
            return name
        n += 1


def transport():
    """scripts/run/transport/pick.py, loaded once by its path: the terminal steps of each tool."""
    if "pick" not in _TRANSPORT:
        import importlib.util
        spec = importlib.util.spec_from_file_location("expedition_transport_pick", Path(__file__).resolve().parent / "transport" / "pick.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _TRANSPORT["pick"] = mod
    return _TRANSPORT["pick"]


_TRANSPORT = {}


def session_title():
    """The title of the calling session: the last "custom-title" record of its transcript."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    title = ""
    if re.fullmatch(r"[0-9a-f-]+", sid or "x"):
        for f in glob.glob(f"{glob.escape(PROJECTS)}/*/{sid}.jsonl")[:1]:
            for line in open(f, encoding="utf-8", errors="replace"):
                if '"custom-title"' not in line:
                    continue
                try:
                    t = (json.loads(line).get("customTitle") or "").strip()
                except ValueError:
                    continue
                title = t or title
    return title


def lead_of(reg, release):
    """The lead entry of the release (D39) of the release folder of the call: its entry under
    "folders" of key "lead", else under "releases" when it belongs to that folder, else the
    top-level fields of key "lead" when they belong to it (lead_of of lib/sessions.py)."""
    return sessions().lead_of(reg, release, call_folder(release), top=True)


def lead_folder(reg, release, folder=""):
    """The folder the lead of the release works in (D45): "cwd" of its entry of the release folder
    (folder, else the release folder of the call; lead_of of lib/sessions.py). The top-level fields
    count only in a registry without "releases" (the old form): with "releases" they are the entry
    of the release that wrote last, maybe another release. "" when there is none (no lead entry, an
    entry written before "cwd" existed)."""
    cwd = sessions().lead_of(reg, release, folder or call_folder(release)).get("cwd")
    return cwd if isinstance(cwd, str) else ""


def prefix_of(release, folder):
    """The start of every session name of the release: "<code>-<release without "v" and ".x">"
    ("Exp-2.1"), the code from folder (code_of). "" for a release name of another form."""
    m = RELEASE_RE.match(release)
    return f"{code_of(folder)}-{m.group(1)}" if m else ""


def short_name(release, cwd="", folder=""):
    """The short name of the release (D81): the start of the names of its runner and spec writer
    sessions, from the folder of its lead (lead_folder), else cwd, else the folder the script is
    called from. folder: the release folder (spec 24), else the release folder of the call. The
    dashboard page shows it (scripts/lib/status.py short_name)."""
    return prefix_of(release, lead_folder(read_json(REGISTRY), release, folder) or cwd or os.getcwd())


def pane_folder():
    """The folder of the calling pane: the folder its session was started in, whatever folder its
    shell is in now. "" outside a window, or when the pane is not found."""
    folder = transport().steps().caller_folder()
    return folder if folder and Path(folder).is_dir() else ""


def put_lead(data, release, entry):
    """Write the lead entry of the release under "releases", as the top-level fields of key
    "lead", and under "folders" -> its field "folder" when it has one; the entries of the other
    releases and release folders stay as they are."""
    old = data.get("lead") if isinstance(data.get("lead"), dict) else {}
    rels = dict(old.get("releases")) if isinstance(old.get("releases"), dict) else {}
    rels[release] = dict(entry)
    lead = dict(old)
    lead.update(entry)
    for k in ("cwd", "folder"):
        if k not in entry:
            lead.pop(k, None)  # a top-level field of another release must not stay with this entry
    lead["releases"] = rels
    if entry.get("folder"):
        folders = dict(old.get("folders")) if isinstance(old.get("folders"), dict) else {}
        folders[entry["folder"]] = dict(entry)
        lead["folders"] = folders
    data["lead"] = lead


# Seconds to wait for an empty input box, and for the name in the transcript after the line: the
# name is there in under a second, also while a command of the session runs.
BOX_WAIT = 5
TITLE_WAIT = 4
# What claude itself shows in an empty input box; the screen does not tell it from typed text.
HINT_RE = re.compile(r'^(Try "|Press up to edit)')


def box_text(screen):
    """The text in the input box of claude: between the last two rule lines of the screen, without
    the prompt sign. "" for an empty box, None when the screen shows no box."""
    lines = screen.splitlines()
    rules = [i for i, ln in enumerate(lines) if ln.strip().startswith("─")]
    if len(rules) < 2:
        return None
    text = " ".join(" ".join(lines[rules[-2] + 1:rules[-1]]).replace("\xa0", " ").split())
    text = text.removeprefix("❯").strip()
    return "" if HINT_RE.match(text) else text


def wait_for(seconds, cond):
    """The first true result of cond within the seconds, else its last result."""
    end = time.monotonic() + seconds
    while True:
        r = cond()
        if r or time.monotonic() >= end:
            return r
        time.sleep(0.3)


def has_transcript():
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    return bool(sid and glob.glob(f"{glob.escape(PROJECTS)}/*/{glob.escape(sid)}.jsonl"))


def current_name(flag, reg, release):
    """--current, else the title of the session, else the name of the lead entry of the release
    when that entry is of the calling session (Q77): the entry of an older lead session is not the
    name of a new one. With no CLAUDE_CODE_SESSION_ID the entry counts, as before."""
    if flag:
        return flag
    title = session_title()
    if title or has_transcript():
        return title  # a transcript with no name: the session has none, whatever the registry says
    entry = lead_of(reg, release)
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if sid and entry.get("session") != sid:
        return ""
    name = entry.get("name", "")
    return name if isinstance(name, str) else ""


def lead_name(reg, release, prefix):
    """The name --apply gives the calling lead session: "<prefix>L", or the number after the name
    of the lead entry of the release when that entry is of another session ("-L2" after "-L").
    An entry with no session, or with a name of another form, leaves "<prefix>L"."""
    entry = lead_of(reg, release)
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    old = entry.get("name") if isinstance(entry.get("name"), str) else ""
    m = re.fullmatch(re.escape(prefix) + r"L(\d*)", old)
    if not m or not sid or not entry.get("session") or entry.get("session") == sid:
        return prefix + "L"
    return f"{prefix}L{int(m.group(1) or 1) + 1}"


def check(release, name):
    """runner.sh send of a LEAD line: the name is the calling session's name, else exit 1."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not sid:
        return
    title = session_title()
    given = read_json(STATE_DIR / "lead-names.json").get(release) or {}
    given = given.get("name", "") if isinstance(given, dict) and given.get("session") == sid else ""
    if name in (title, given) and name:
        return
    if title or given:
        die(f'a LEAD line holds the session name only: send "LEAD {title or given}"')
    die(f"this session has no name: run run/name.py {release} lead --apply")


def live_window_set(reg):
    """The handles of the live windows of every tool the registry uses."""
    P, windows = transport(), set()
    for tool in P.tools(reg):  # the tool of the caller, and the other tool when an entry has a handle of it
        try:
            windows |= set(P.steps(tool).live_windows())
        except OSError:
            if tool == P.caller_tool():
                raise
    return windows


def live_entries(reg, release, kind, windows):
    """The names of the entries of a kind ("runner" or "fork") of the release folder of the call
    that are not stopped and whose window is alive, in registry order. An entry with no kind is a
    runner."""
    names = []
    for n, e in reg.items():
        if n == "lead" or not isinstance(e, dict) or e.get("state") == "stopped":
            continue
        if (e.get("kind", "runner") == kind and e.get("release") == release and e.get("tmux") in windows
                and sessions().same_folder(e, release, call_folder(release))):
            names.append(n)
    return names


def live_runner(reg, release):
    """The name of a runner entry of the release that is not stopped and whose window is alive."""
    return next(iter(live_entries(reg, release, "runner", live_window_set(reg))), "")


def lead_windows(reg, release):
    """The windows a LEAD line goes to (D83), as (entry name, the address runner.sh send takes):
    the live runner of the release (live_runner, addressed by the release), then each live spec
    writer of the release folder (kind fork, not stopped, window alive, same_folder), addressed by
    its window name. The entry of the calling session is not one: a spec writer may go on as a
    lead."""
    windows = live_window_set(reg)
    runner = next(iter(live_entries(reg, release, "runner", windows)), "")
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    writers = [n for n in live_entries(reg, release, "fork", windows) if not sid or reg[n].get("uuid") != sid]
    return ([(runner, release)] if runner else []) + [(n, n) for n in writers]


def fork_name(reg, release, base):
    """base ("<code>-<release>-E<n>"), or "-2", "-3" after it when an entry of that name belongs
    to another release folder: a name is the key of one entry."""
    folder, n, name = call_folder(release), 1, base
    while True:
        e = reg.get(name)
        if not isinstance(e, dict) or (e.get("release") == release and sessions().same_folder(e, release, folder)):
            return name
        n += 1
        name = f"{base}-{n}"


def held_by(reg, sid):
    """The entry that holds the session sid as a spec writer or a runner, not stopped: (name, kind
    word), else ("", "")."""
    if not sid:
        return "", ""
    for n, e in reg.items():
        if n == "lead" or not isinstance(e, dict) or e.get("state") == "stopped" or e.get("uuid") != sid:
            continue
        kind = e.get("kind", "runner")
        if kind == "fork":
            return n, "spec writer"
        if kind == "runner":
            return n, "runner"
    return "", ""


def apply(release, prefix, current_flag, folder):
    if os.environ.get("EXPEDITION_RUNNER"):
        die("called from a runner window (EXPEDITION_RUNNER is set); run --apply in the lead session")
    reg = read_json(REGISTRY)
    # A spec writer is a copy of the lead session and may go on as a lead (E19, 2026-12-10): the
    # registry, not the transcript, says which session is not a lead.
    entry, kind = held_by(reg, os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    if entry:
        die(f"this session is the {kind} {entry}, not the lead: no name given; go on with the work of the {kind}")
    current = current_name(current_flag, reg, release)
    if current.startswith(prefix + "L"):
        print(f"lead already named {current}; nothing typed")
        return
    name = lead_name(reg, release, prefix)
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    done = read_json(STATE_DIR / "lead-names.json").get(release) or {}
    lost = has_transcript() and not session_title()  # renamed before, but the line never ran
    if done and not lost and (not sid or not done.get("session") or done.get("session") == sid):
        print(f"lead of {release} was renamed to {done.get('name')} by name.py before; nothing typed "
              "(the owner may have chosen another name since)")
        return
    S = transport().steps()
    if not S.inside():
        print(f"/rename {name}")
        return
    line, later = f"/rename {name}", "the next lead/step.py call tries again"
    box = [None]

    def free():
        box[0] = box_text(S.caller_screen())
        return box[0] in (None, "", line)  # None: no box on the screen, as in a test; type as before
    if not wait_for(BOX_WAIT, free):
        print(f"not renamed yet: there is text in the input box of this session, so nothing was typed; {later}")
        return
    target, pane_id = S.rename_caller(name, typed=box[0] == line)
    if has_transcript() and not wait_for(TITLE_WAIT, lambda: session_title() == name):
        print(f"not renamed yet: typed {line}, but the session did not take it; {later}")
        return
    entry = {"tmux": target, "pane": pane_id, "session": sid, "name": name, "cwd": os.path.abspath(folder)}
    if call_folder(release):
        entry["folder"] = call_folder(release)
    write_json(REGISTRY, lambda d: put_lead(d, release, entry))
    write_json(STATE_DIR / "lead-names.json", lambda d: d.__setitem__(release, {"name": name, "session": sid}))
    if lead_of(read_json(REGISTRY), release).get("name") != name:
        die(f"typed /rename {name}, but registry key lead does not hold that name for {release}; run --apply again")
    print(f"typed /rename {name} into {pane_id}; registry key lead holds {name}")
    windows = lead_windows(read_json(REGISTRY), release)
    if not windows:
        print(f"no live runner of {release}: no LEAD line sent")
        return
    if windows[0][1] != release:
        print(f"no live runner of {release}: no LEAD line sent to a runner")
    failed = False
    deadline = time.monotonic() + LEAD_BUDGET
    for window, to in windows:
        # send --confirm (D49): the runner and a spec writer send no ACK LEAD, so the confirm shows
        # the lead that the line arrived.
        out, code = send_for(deadline - time.monotonic(), to, f"LEAD {name}")
        if code:
            failed = True
            print(f"error: LEAD {name} not sent to {window}: {out[-1].removeprefix('error: ') if out else 'runner.sh send failed'}. "
                  f"Send it: run/runner.sh send --confirm \"{to}\" \"LEAD {name}\"", file=sys.stderr)
        else:
            print(f"LEAD {name} sent to {window}")
    if failed:
        sys.exit(1)


# All LEAD sends of one --apply share 90 seconds (D83): one send --confirm waits up to 80 seconds
# (run/runner.sh, the waits of send --confirm), and a shell call is cut at 120 seconds.
LEAD_BUDGET = 90
# After a send is ended at the end of its time, its pipes are read this long for its last output.
LEAD_DRAIN = 2


def send_for(seconds, to, line):
    """runner.sh send --confirm <to> <line> with a time limit: (its output lines, exit code). No
    time left, or out of it: (["no answer in time"], 1); the call runs in a process group of its
    own, and the whole group is ended at the limit."""
    late = (["no answer in time"], 1)
    if seconds <= 0:
        return late
    p = subprocess.Popen(["bash", str(RUNNER_SH), "send", "--confirm", to, line], stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, err = p.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass  # the group ended by itself in the meantime
        try:
            p.communicate(timeout=LEAD_DRAIN)
        except subprocess.TimeoutExpired:
            p.stdout.close()  # a process that left the group holds a pipe: its output is lost
            p.stderr.close()
        return late
    return (out + err).strip().splitlines(), p.returncode


def main():
    ap = argparse.ArgumentParser(usage="run/name.py <release> lead|runner|E<n> [--cwd PATH] [--apply] [--current NAME] | <release> lead --check NAME")
    ap.add_argument("release")
    ap.add_argument("role")
    ap.add_argument("--cwd", default="")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--current", default="")
    ap.add_argument("--check", default=None, metavar="NAME")
    a = ap.parse_args()
    m = RELEASE_RE.match(a.release)
    if not m:
        die(f"bad release '{a.release}', expected like v0.9.x", 2)
    if a.role not in ("lead", "runner") and not re.fullmatch(r"E\d+", a.role):
        die(f"bad role '{a.role}', expected lead, runner or E<n> like E7", 2)
    if a.apply and a.role != "lead":
        die("--apply is for the role lead only", 2)
    if a.check is not None:
        if a.role != "lead" or a.apply:
            die("--check is for the role lead only, without --apply", 2)
        check(a.release, a.check)
        return
    if a.cwd and not Path(a.cwd).is_dir():
        die(f"--cwd not a folder: {a.cwd}", 2)
    reg = read_json(REGISTRY)
    # The code of the release (D45): the folder its lead works in, the same for every role.
    if a.role == "lead":
        folder = pane_folder() or a.cwd or os.getcwd()
        prefix = prefix_of(a.release, folder) + "-"
    else:
        prefix = short_name(a.release, a.cwd) + "-"
    if a.role == "lead":
        name = prefix + "L"
    elif a.role == "runner":
        name = next_runner(reg, a.release, prefix)
    else:
        name = fork_name(reg, a.release, prefix + a.role)
    if a.apply:
        apply(a.release, prefix, a.current, folder)
    else:
        print(name)


if __name__ == "__main__":
    main()
