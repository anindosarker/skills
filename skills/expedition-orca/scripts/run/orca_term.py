#!/usr/bin/env python3
"""Orca terminal transport for the expedition-orca scripts (runner.sh, nudge-watch.sh, name.py).

It does what the tmux calls of the expedition scripts did, through the `orca` CLI of the Orca
app. A "window" and a "pane" of the registry are one Orca terminal handle (term_...): the fields
"tmux" and "pane" of an entry both hold it. "orca_pid" holds the pid of the terminal's login
process, the parent of the program the terminal runs, so the scripts can tell a claude from a
shell (as tmux #{pane_current_command} did).

Usage: python3 -I orca_term.py <op> [args]
  create <worktree selector> <title> <command>   new terminal tab; prints "<handle> <pid>"
  alive <handle>                 exit 0 when the terminal exists and is connected
  exists <handle>                exit 0 when Orca knows the handle (connected or exited)
  typable <handle> <registry>    exit 0 when connected, writable, and (pid known) its foreground
                                 program is not a shell
  screen <handle>                the rendered screen, one line per row
  send <handle> <text>           type the text and Enter
  enter <handle>                 Enter only
  close <handle>                 close the terminal
  rename <handle> <title>        set the tab title
  live                           the handles of every connected terminal, one per line
  heal <registry>                re-find entries whose handle went stale (after an Orca restart)
                                 or that have none (a rolled-over runner adopted by expedition's
                                 runner.sh): the one connected terminal in a tab titled with the
                                 entry name; the registry gets the handle (lock and rename, as
                                 runner.sh), and orca_pid for an entry that had none
  self                           "<handle>\t<login pid>\t<folder>" of the calling terminal: the
                                 folder its foreground program (the claude session) runs in
  worktree                       the workspace selector of the caller's Orca workspace

Env: EXPEDITION_ORCA_CMD (the orca command; tests point it at a stub), ORCA_TERMINAL_HANDLE and
ORCA_WORKTREE_ID (set by Orca in its terminals).
"""
import fcntl
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SHELLS = {"zsh", "bash", "sh", "fish", "dash", "ksh", "tcsh"}


def orca(*args):
    """The "result" of an orca --json call, or None when it fails."""
    cmd = [os.environ.get("EXPEDITION_ORCA_CMD") or "orca", *args, "--json"]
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
    if not pid.isdigit():
        # No pid known (an entry adopted from another terminal): Orca's own agent detection.
        rows = terminals().get("terminals", [])
        return any(r.get("handle") == handle and r.get("agentIdentity") for r in rows)
    _, name = foreground(int(pid))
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


def login_pid(row, table=None):
    """The login pid of a terminal row of `terminal list`: the login process whose program carries
    ORCA_PANE_KEY=<tabId>:<leafId> in its environment (Orca sets it in each terminal); "" if none."""
    if not row.get("tabId") or not row.get("leafId"):
        return ""
    key = f"ORCA_PANE_KEY={row['tabId']}:{row['leafId']}"
    table = table or procs()
    for c, (pp, _) in table.items():
        if pp in table and table[pp][1] == "login":
            env = subprocess.run(["ps", "eww", "-o", "command=", "-p", str(c)], capture_output=True, text=True).stdout
            if key in env.split():
                return str(pp)
    return ""


def heal(registry):
    """An entry follows its terminal, found by the tab title (the entry name, set at create, and by
    the roll-over skill) when exactly one connected terminal is in such a tab:
    - a stale handle (after an Orca restart): the new handle;
    - no handle (a runner that rolled over and registered with expedition's runner.sh adopt, which
      records no window or pane): the handle and its login pid ("orca_pid")."""
    try:
        data = json.loads(Path(registry).read_text())
    except (OSError, ValueError):
        return
    live = {n: e for n, e in data.items() if n != "lead" and isinstance(e, dict) and e.get("state") != "stopped"}
    stale = {n: e for n, e in live.items() if str(e.get("tmux") or "").startswith("term_")}
    empty = {n: e for n, e in live.items() if not e.get("tmux") or not e.get("pane")}
    if not stale and not empty:
        return
    res = terminals(layouts=True)
    if not res:
        return
    rows = {t["handle"]: t for t in res.get("terminals", []) if t.get("handle")}
    connected = {h for h, t in rows.items() if t.get("connected")}
    stale = {n: e for n, e in stale.items() if e["tmux"] not in connected and n not in empty}
    want = {**stale, **empty}
    if not want:
        return
    found = {}
    for title, handles in tabs(res.get("visualLayouts") or [], []):
        if title in want:
            found.setdefault(title, []).extend(h for h in handles if h in connected)
    moves = {n: hs[0] for n, hs in found.items() if len(hs) == 1}
    if not moves:
        return
    table = procs() if any(n in empty for n in moves) else None
    pids = {n: login_pid(rows.get(h, {}), table) for n, h in moves.items() if n in empty}

    def change(d):
        done = False
        for n, h in moves.items():
            e = d.get(n)
            if not isinstance(e, dict):
                continue
            if n in empty and (not e.get("tmux") or not e.get("pane")):
                e["tmux"], e["pane"] = h, h
                if pids.get(n):
                    e["orca_pid"] = pids[n]
                done = True
            elif n in stale and e.get("tmux") == stale[n]["tmux"]:
                e["tmux"], e["pane"] = h, h
                done = True
        return done
    write_registry(registry, change)
    for n, h in moves.items():
        print(f"{n}\t{h}")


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
    fg, _ = foreground(login, table)
    folder = ""
    if fg:
        r = subprocess.run(["lsof", "-a", "-p", str(fg), "-d", "cwd", "-Fn"], capture_output=True, text=True)
        folder = next((l[1:] for l in r.stdout.splitlines() if l.startswith("n")), "")
    return handle, str(login), folder if folder and os.path.isdir(folder) else ""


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
        return 0 if alive(a[0]) else 1
    if op == "exists":
        return 0 if show(a[0]) is not None else 1
    if op == "typable":
        return 0 if typable(a[0], a[1]) else 1
    if op == "screen":
        s = screen(a[0])
        if s is None:
            return 1
        print(s)
        return 0
    if op in ("send", "enter"):
        args = ["terminal", "send", "--terminal", a[0]] + (["--text", a[1]] if op == "send" else []) + ["--enter"]
        if orca(*args) is None:
            print(f"orca terminal send to {a[0]} failed: {orca.last_error}", file=sys.stderr)
            return 1
        return 0
    if op == "close":
        return 0 if orca("terminal", "close", "--terminal", a[0]) is not None else 1
    if op == "rename":
        return 0 if orca("terminal", "rename", "--terminal", a[0], "--title", a[1]) is not None else 1
    if op == "live":
        print("\n".join(live()))
        return 0
    if op == "heal":
        heal(a[0])
        return 0
    if op == "self":
        print("\t".join(self_info()))
        return 0
    if op == "worktree":
        print(worktree())
        return 0
    print(f"unknown op {op}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
