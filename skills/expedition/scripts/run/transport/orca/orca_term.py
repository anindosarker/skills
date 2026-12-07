#!/usr/bin/env python3
"""Every orca call of the expedition scripts (D62): the Orca steps of run/runner.sh,
run/nudge-watch.sh and run/name.py (transport/orca/steps.sh and steps.py) run their terminal
steps through this file, by the `orca` CLI of the Orca app. A "window" and a "pane" of the
registry are one Orca terminal handle (term_...): the fields "tmux" and "pane" of an entry both
hold it. "orca_pid" holds the pid of the terminal's login process, the parent of the program the
terminal runs, so the scripts can tell a claude from a shell.

Usage: python3 -I orca_term.py <op> [args]
  create <worktree selector> <title> <command>   new terminal tab; prints "<handle> <pid>"
  alive <handle>                 exit 0 when the terminal exists and is connected
  exists <handle>                exit 0 when Orca knows the handle (connected or exited)
  typable <handle> <registry>    exit 0 when connected, writable, and its foreground program is
                                 not a shell (pid known and live) or Orca detects an agent in it
                                 (no pid, or the process of the pid is gone: agentIdentity of
                                 `terminal show`, no `terminal list` call)
  screen <handle>                the rendered screen, one line per row
  send <handle> <text>           type the text and Enter
  paste <handle> <text>          the text as one bracketed paste, so that a line break in it does not
                                 send it, then Enter (D70); a refused Enter is one line on stderr,
                                 exit 0: the text is in the input box
  enter <handle>                 Enter only
  close <handle>                 close the terminal
  rename <handle> <title>        set the tab title
  live [registry]                the handles of every connected terminal, one per line; with the
                                 registry, an entry whose handle is not among them is healed first
                                 and the handles are those of the list of that heal
  heal <registry>                re-find entries whose handle went stale (after an Orca restart)
                                 or that have none (a rolled-over runner adopted by expedition's
                                 runner.sh): the one connected terminal in a tab titled with the
                                 entry name; the registry gets the handle (lock and rename, as
                                 runner.sh), and orca_pid: the login pid of the new terminal, or
                                 no orca_pid when that pid is not found
  self                           "<handle>\t<login pid>\t<folder>" of the calling terminal: the
                                 folder its foreground program (the claude session) runs in
  login <handle>                 "<login pid>\t<folder>" of any terminal: the folder its foreground
                                 program runs in; exit 1 when the login process is not found
  retire <registry> <name>       close the terminal of the registry entry <name> when its program
                                 has ended and Orca still shows the tab (connected false, orphaned
                                 false); a terminal in which a program still runs is kept
  worktree                       the workspace selector of the caller's Orca workspace

A handle that changes: Orca 1.4.286 gives some tabs a new handle at each `terminal list` call, and
the handle before it is then unknown (terminal_handle_stale); show, read and send keep a handle
valid. Each op on a handle (alive, exists, typable, screen, send, paste, enter, close, rename,
login, retire) that Orca answers with terminal_handle_stale, for a handle of a registry entry,
heals the registry (one `terminal list` call) and runs again on the handle of now of that entry,
up to STALE_TRIES times. Orca has no key of a tab that `orca terminal` takes in place of a handle.

Env: EXPEDITION_ORCA_CMD (the orca command; tests point it at a stub), EXPEDITION_REGISTRY (the
registry of the ops on a handle, else ~/.claude/expedition-runners.json; typable and heal take it
as an argument), ORCA_TERMINAL_HANDLE and ORCA_WORKTREE_ID (set by Orca in its terminals).
"""
import fcntl
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SHELLS = {"zsh", "bash", "sh", "fish", "dash", "ksh", "tcsh"}
# Seconds between a paste and its Enter: the same wait as the tmux step (term_type); the program
# needs a moment to take the paste in before Enter, or the Enter goes in before the paste ends.
PASTE_SETTLE = 0.3
# The answer of Orca for a handle it no longer knows.
STALE = "terminal_handle_stale"
# Tries of an op on a stale handle, each after a heal: a `terminal list` call of another process
# (the note watcher makes one each poll, 5 s) between the heal and the op makes the new handle
# stale again; an op takes well under a second, so a third such call in a row means something else
# lists without a stop, and the op fails as before.
STALE_TRIES = 3
# The old handles heal keeps for each move, in the file "<registry>.handles" beside the registry
# ({old handle: entry name}): a command holds the handle it read at its start and runs several ops
# on it, so an op must find the entry of a handle that an op before it, or another process, moved
# on. A handle is needed for the seconds of one command; 100 is far more than the moves of a tab
# in that time (one per `terminal list` call), and keeps the file small.
OLD_HANDLES = 100


def orca(*args):
    """The "result" of an orca --json call, or None when it fails."""
    cmd = [os.environ.get("EXPEDITION_ORCA_CMD") or "orca", *args, "--json"]
    orca.last_error = ""  # the error of this call only: on_entry reads it after the op
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        d = json.loads(r.stdout or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    if not isinstance(d, dict) or not d.get("ok"):
        err = (d.get("error") or {}) if isinstance(d, dict) else {}
        orca.last_error = err.get("code") or err.get("message") or (r.stderr.strip() if r else "") or "orca failed"
        return None
    return d.get("result") or {}


orca.last_error = ""


def show(handle):
    if not handle or not handle.startswith("term_"):
        return None
    r = orca("terminal", "show", "--terminal", handle)
    return (r or {}).get("terminal") if r is not None else None


def alive(handle):
    t = show(handle)
    return bool(t and t.get("connected"))


def terminals(layouts=False):
    args = ["terminal", "list"] + (["--include-visual-layouts"] if layouts else [])
    return orca(*args) or {}


def live():
    return [t["handle"] for t in terminals().get("terminals", []) if t.get("connected") and t.get("handle")]


def procs():
    """pid: (ppid, command name without path and login dash)."""
    out = subprocess.run(["ps", "-ax", "-o", "pid=,ppid=,comm="], capture_output=True, text=True).stdout
    table = {}
    for row in out.splitlines():
        f = row.split(None, 2)
        if len(f) == 3 and f[0].isdigit() and f[1].isdigit():
            table[int(f[0])] = (int(f[1]), os.path.basename(f[2].strip().lstrip("-")))
    return table


def foreground(pid, table=None):
    """(pid, name) of the program the terminal of login pid runs: the login's child, or, when that
    child is a shell with a program under it, that program (as tmux #{pane_current_command})."""
    table = table or procs()
    kids = sorted(p for p, (pp, _) in table.items() if pp == pid)
    if not kids:
        return None, ""
    c = kids[0]
    if table[c][1] in SHELLS:
        under = sorted(p for p, (pp, _) in table.items() if pp == c)
        if under:
            return under[0], table[under[0]][1]
    return c, table[c][1]


def entry_pid(handle, registry):
    try:
        data = json.loads(Path(registry).read_text())
    except (OSError, ValueError):
        return ""
    for n, e in data.items():
        if n != "lead" and isinstance(e, dict) and e.get("pane") == handle:
            return str(e.get("orca_pid") or "")
    return ""


def typable(handle, registry):
    t = show(handle)
    if not t or not t.get("connected") or not t.get("writable"):
        return False
    pid = entry_pid(handle, registry)
    table = procs() if pid.isdigit() else {}
    if not pid.isdigit() or int(pid) not in table:
        # No pid known (an entry adopted from another terminal), or its process is gone (the login
        # of a terminal the session left): Orca's own agent detection, which `terminal show` holds.
        # No `terminal list` call: it can give the tab a new handle and make this one unknown.
        return bool(t.get("agentIdentity"))
    _, name = foreground(int(pid), table)
    return bool(name) and name not in SHELLS


def screen(handle):
    r = orca("terminal", "read", "--terminal", handle, "--screen")
    if r is None:
        return None
    return "\n".join((r.get("terminal") or {}).get("tail") or [])


def write_registry(path, change):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path) + ".lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = json.loads(path.read_text()) if path.is_file() else {}
        changed = change(data)
        if not changed:
            return
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps(data, indent=2) + "\n")
        os.replace(tmp, path)


def tab_handles(node, out):
    """Every terminal handle under a tab's pane tree."""
    if isinstance(node, dict):
        if node.get("type") == "terminal" and node.get("handle"):
            out.append(node["handle"])
        for k in ("first", "second", "panes", "children"):
            if k in node:
                tab_handles(node[k], out)
    elif isinstance(node, list):
        for x in node:
            tab_handles(x, out)
    return out


def tabs(node, out):
    """Every tab of a visual layout tree: (title, [handles])."""
    if isinstance(node, dict):
        for tab in node.get("tabs") or []:
            out.append((tab.get("title") or "", tab_handles(tab.get("panes"), [])))
        for k, v in node.items():
            if k != "tabs" and isinstance(v, (dict, list)):
                tabs(v, out)
    elif isinstance(node, list):
        for x in node:
            tabs(x, out)
    return out


PANE_KEY = "ORCA_PANE_KEY="


def key_of(line):
    """The ORCA_PANE_KEY value in a `ps eww` line (command, then environment); "" if none. The last
    one: the environment comes after the arguments, so a key in an argument (a grep) is passed over."""
    keys = [w[len(PANE_KEY):] for w in line.split() if w.startswith(PANE_KEY)]
    return keys[-1] if keys else ""


def pane_keys():
    """{pid: ORCA_PANE_KEY value} of every process whose environment ps shows, from one ps call for
    the whole process table (heal runs each poll of the note watcher); None when that call shows no
    key, so the caller reads each process alone."""
    try:
        out = subprocess.run(["ps", "eww", "-A", "-o", "pid=,command="],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    keys = {}
    for row in out.splitlines():
        f = row.split(None, 1)
        if len(f) == 2 and f[0].isdigit():
            k = key_of(f[1])
            if k:
                keys[int(f[0])] = k
    return keys or None


def login_above(pid, table):
    """The pid of the nearest login process above pid; None when there is none."""
    seen = set()
    p = table.get(pid, (0, ""))[0]
    while p in table and p > 1 and p not in seen:
        if table[p][1] == "login":
            return p
        seen.add(p)
        p = table[p][0]
    return None


def login_pid(row, table=None, keys=None):
    """The login pid of a terminal row of `terminal list`: the login process above the processes
    whose environment carries ORCA_PANE_KEY=<tabId>:<leafId> (Orca sets it in each terminal); "" if
    none. macOS shows no environment for the login shell, the direct child of login, so the key is
    read from any process below login: the program the shell runs and its children. keys: the
    result of pane_keys(), read once by a caller that finds several terminals."""
    if not row.get("tabId") or not row.get("leafId"):
        return ""
    key = f"{row['tabId']}:{row['leafId']}"
    table = table or procs()
    if keys is None:
        keys = pane_keys()
    if keys is None:
        # ps shows no environment for the whole table: read each process below a login alone.
        keys = {}
        for p in table:
            if login_above(p, table) is not None:
                env = subprocess.run(["ps", "eww", "-o", "command=", "-p", str(p)],
                                     capture_output=True, text=True).stdout
                if key_of(env):
                    keys[p] = key_of(env)
    logins = {}
    for p, k in keys.items():
        if k == key:
            lp = login_above(p, table)
            if lp is not None:
                logins[lp] = logins.get(lp, 0) + 1
    # More than one login with the key: a program started from one terminal in another one keeps
    # the key of the first; the login with the most such processes is the terminal of the key.
    return str(max(logins, key=logins.get)) if logins else ""


def heal(registry):
    """({name: new handle}, the `terminal list` result it read, or None when it made no call).
    An entry follows its terminal, found by the tab title (the entry name, set at create, and by
    the roll-over skill) when exactly one connected terminal is in such a tab:
    - a stale handle (after an Orca restart, or a session that moved to a new terminal): the new
      handle and its login pid ("orca_pid"); when that pid is not found, no "orca_pid", since the
      old one is the login of the terminal the session left and typable reads it;
    - no handle (a runner that rolled over and registered with expedition's runner.sh adopt, which
      records no window or pane): the handle and its login pid ("orca_pid")."""
    try:
        data = json.loads(Path(registry).read_text())
    except (OSError, ValueError):
        return {}, None
    live = {n: e for n, e in data.items() if n != "lead" and isinstance(e, dict) and e.get("state") != "stopped"}
    stale = {n: e for n, e in live.items() if str(e.get("tmux") or "").startswith("term_")}
    # An entry with no handle, or an Orca handle and no pane; a tmux entry of the older form (a
    # window and no pane) is not of this tool and is left alone.
    empty = {n: e for n, e in live.items()
             if not e.get("tmux") or (str(e.get("tmux")).startswith("term_") and not e.get("pane"))}
    if not stale and not empty:
        return {}, None
    res = terminals(layouts=True)
    if not res:
        return {}, None
    rows = {t["handle"]: t for t in res.get("terminals", []) if t.get("handle")}
    connected = {h for h, t in rows.items() if t.get("connected")}
    stale = {n: e for n, e in stale.items() if e.get("tmux") not in connected and n not in empty}
    want = {**stale, **empty}
    if not want:
        return {}, res
    found = {}
    for title, handles in tabs(res.get("visualLayouts") or [], []):
        if title in want:
            found.setdefault(title, []).extend(h for h in handles if h in connected)
    moves = {n: hs[0] for n, hs in found.items() if len(hs) == 1}
    if not moves:
        return {}, res
    table, keys = procs(), pane_keys()
    pids = {n: login_pid(rows.get(h, {}), table, keys) for n, h in moves.items()}

    def change(d):
        done = False
        for n, h in moves.items():
            e = d.get(n)
            if not isinstance(e, dict):
                continue
            if n in empty and (not e.get("tmux") or not e.get("pane")):
                e.update(tmux=h, pane=h)
                if pids.get(n):
                    e["orca_pid"] = pids[n]
                done = True
            elif n in stale and e.get("tmux") == stale[n].get("tmux"):
                e.update(tmux=h, pane=h)
                if pids.get(n):
                    e["orca_pid"] = pids[n]
                else:
                    e.pop("orca_pid", None)
                done = True
        return done
    write_registry(registry, change)
    old = {str(want[n].get("pane") or want[n].get("tmux") or ""): n for n in moves}
    old.pop("", None)
    if old:
        def keep(d):
            d.update(old)
            for h in list(d)[:-OLD_HANDLES]:
                del d[h]
            return True
        write_registry(str(registry) + ".handles", keep)
    return moves, res


def registry_path():
    return os.environ.get("EXPEDITION_REGISTRY") or str(Path.home() / ".claude" / "expedition-runners.json")


def entry_of(handle, registry):
    """The name of the registry entry (not "lead") whose pane or window is handle, or was before a
    heal moved it (OLD_HANDLES); "" if none."""
    try:
        data = json.loads(Path(registry).read_text())
    except (OSError, ValueError):
        return ""
    if not isinstance(data, dict):
        return ""
    for n, e in data.items():
        if n != "lead" and isinstance(e, dict) and handle in (e.get("pane"), e.get("tmux")):
            return n
    try:  # a handle the entry had before a heal moved it on
        name = json.loads(Path(str(registry) + ".handles").read_text()).get(handle, "")
    except (OSError, ValueError, AttributeError):
        return ""
    return name if isinstance(data.get(name), dict) else ""


def follow(handle, registry):
    """The handle of now of the registry entry whose terminal had handle, after one heal; "" when
    the handle is of no entry or the heal finds no other handle for it."""
    name = entry_of(handle, registry)
    if not name:
        return ""
    moves, _ = heal(registry)
    if moves.get(name):
        return moves[name]
    # Another process healed the entry first: its handle in the registry.
    try:
        e = json.loads(Path(registry).read_text()).get(name) or {}
    except (OSError, ValueError, AttributeError):
        return ""
    new = str(e.get("pane") or e.get("tmux") or "") if isinstance(e, dict) else ""
    return new if new and new != handle else ""


def on_entry(handle, op, registry=None):
    """(op(handle), the handle it ran on). When Orca no longer knows the handle (STALE) and it is
    the handle of a registry entry, the registry is healed and op runs on the handle of now, up to
    STALE_TRIES times (the module doc: a handle that changes)."""
    registry = registry or registry_path()
    orca.last_error = ""
    r = op(handle)
    for _ in range(STALE_TRIES):
        if orca.last_error != STALE:
            break
        new = follow(handle, registry)
        if not new:
            break
        handle = new
        r = op(handle)
    return r, handle


def live_healed(registry):
    """The handles of every connected terminal, after a heal when an entry of the registry that is
    not stopped has an Orca handle that is not among them: then the handles of the list of that
    heal, so that each healed handle is among them (a second list call can change it again)."""
    rows = terminals().get("terminals", [])
    handles = [t["handle"] for t in rows if t.get("connected") and t.get("handle")]
    try:
        data = json.loads(Path(registry).read_text())
    except (OSError, ValueError):
        return handles
    if not isinstance(data, dict):
        return handles
    if any(n != "lead" and isinstance(e, dict) and e.get("state") != "stopped"
           and str(e.get("tmux") or "").startswith("term_") and e.get("tmux") not in handles
           for n, e in data.items()):
        _, res = heal(registry)
        if res:
            handles = [t["handle"] for t in res.get("terminals", []) if t.get("connected") and t.get("handle")]
    return handles


def self_info():
    """(handle, login pid, folder) of the calling terminal; "" each when not in an Orca terminal."""
    handle = os.environ.get("ORCA_TERMINAL_HANDLE", "")
    if not handle:
        return "", "", ""
    table = procs()
    p, login = os.getpid(), None
    while p in table and p > 1:
        pp = table[p][0]
        if pp in table and table[pp][1] == "login":
            login = pp
            break
        p = pp
    if login is None:
        return handle, "", ""
    return handle, str(login), folder_of(login, table)


def folder_of(login, table=None):
    """The folder the foreground program of the terminal of login pid runs in; "" if unknown."""
    fg, _ = foreground(login, table)
    folder = ""
    if fg:
        r = subprocess.run(["lsof", "-a", "-p", str(fg), "-d", "cwd", "-Fn"], capture_output=True, text=True)
        folder = next((l[1:] for l in r.stdout.splitlines() if l.startswith("n")), "")
    return folder if folder and os.path.isdir(folder) else ""


def login_info(handle):
    """(login pid, folder) of the terminal handle: the calling terminal through self_info(), any
    other through its tab and leaf ids (login_pid); ("", "") when not found."""
    if handle and handle == os.environ.get("ORCA_TERMINAL_HANDLE", ""):
        _, pid, folder = self_info()
        return pid, folder
    t, _ = on_entry(handle, show)
    if not t:
        return "", ""
    table = procs()
    pid = login_pid(t, table)
    return pid, folder_of(int(pid), table) if pid else ""


def retire(registry, name):
    """Close the terminal of the registry entry name when its program has ended and Orca still
    shows the tab (connected false, orphaned false). A terminal that is still connected (a session
    runs in it) is kept, and so is one that Orca closed (orphaned)."""
    try:
        e = json.loads(Path(registry).read_text()).get(name)
    except (OSError, ValueError, AttributeError):
        return
    handle = str((e or {}).get("tmux") or "") if isinstance(e, dict) else ""
    t, handle = on_entry(handle, show, registry)
    if t and not t.get("connected") and not t.get("orphaned"):
        orca("terminal", "close", "--terminal", handle)


def worktree():
    wt = os.environ.get("ORCA_WORKTREE_ID", "")
    if not wt:
        return "active"
    return wt if wt.split(":", 1)[0] in ("id", "folder", "path", "identity") else f"id:{wt}"


def main(argv):
    if not argv:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    op, a = argv[0], argv[1:]
    if op == "create":
        r = orca("terminal", "create", "--worktree", a[0], "--title", a[1], "--command", a[2])
        t = (r or {}).get("terminal") or {}
        if not t.get("handle"):
            print(f"orca terminal create failed: {orca.last_error}", file=sys.stderr)
            return 1
        print(t["handle"], t.get("processId") or "")
        return 0
    if op == "alive":
        return 0 if on_entry(a[0], alive)[0] else 1
    if op == "exists":
        return 0 if on_entry(a[0], show)[0] is not None else 1
    if op == "typable":
        return 0 if on_entry(a[0], lambda h: typable(h, a[1]), a[1])[0] else 1
    if op == "screen":
        s, _ = on_entry(a[0], screen)
        if s is None:
            return 1
        print(s)
        return 0
    if op in ("send", "enter"):
        extra = (["--text", a[1]] if op == "send" else []) + ["--enter"]
        if on_entry(a[0], lambda h: orca("terminal", "send", "--terminal", h, *extra))[0] is None:
            print(f"orca terminal send to {a[0]} failed: {orca.last_error}", file=sys.stderr)
            return 1
        return 0
    if op == "paste":
        # Without --enter, orca writes the text to the terminal as it is: the paste marks go with
        # it, and the program reads the text as one paste. A text has no escape byte of its own
        # here: the note watcher takes every control character but the line break out of it.
        text = "\x1b[200~" + a[1] + "\x1b[201~"
        r, handle = on_entry(a[0], lambda h: orca("terminal", "send", "--terminal", h, "--text", text))
        if r is None:
            print(f"orca terminal send to {a[0]} failed: {orca.last_error}", file=sys.stderr)
            return 1
        time.sleep(PASTE_SETTLE)
        if on_entry(handle, lambda h: orca("terminal", "send", "--terminal", h, "--enter"))[0] is None:
            print(f"{a[0]}: the Enter after the paste was refused ({orca.last_error})", file=sys.stderr)
        return 0
    if op == "close":
        return 0 if on_entry(a[0], lambda h: orca("terminal", "close", "--terminal", h))[0] is not None else 1
    if op == "rename":
        return 0 if on_entry(a[0], lambda h: orca("terminal", "rename", "--terminal", h, "--title", a[1]))[0] is not None else 1
    if op == "live":
        print("\n".join(live_healed(a[0]) if a else live()))
        return 0
    if op == "heal":
        moves, _ = heal(a[0])
        for n, h in moves.items():
            print(f"{n}\t{h}")
        return 0
    if op == "self":
        print("\t".join(self_info()))
        return 0
    if op == "login":
        pid, folder = login_info(a[0])
        if not pid:
            return 1
        print(f"{pid}\t{folder}")
        return 0
    if op == "retire":
        retire(a[0], a[1])
        return 0
    if op == "worktree":
        print(worktree())
        return 0
    print(f"unknown op {op}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
