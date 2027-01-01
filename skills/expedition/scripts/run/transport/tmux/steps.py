"""tmux steps of run/name.py and of the live page job of run/nudge-watch.sh: the tmux lines of
those two, moved here as they were (D62). transport/pick.py loads this file by its path.

The public steps (__all__) have the same names, arguments and results in the steps.py of each
tool:
  inside()                     the caller is inside tmux
  caller_folder()              the folder of the calling pane ($TMUX_PANE, #{pane_current_path}):
                               the folder its session was started in, whatever folder its shell
                               is in now; "" outside tmux, or when the pane is not found
  live_windows()               every "<session>:<window id>" of the server
  caller_screen()              the rendered screen of the calling pane, "" when it cannot be read
  rename_caller(name, typed)   type "/rename <name>" into the calling pane; (window, pane). typed
                               True: the line is in the input box already, only Enter goes in
  snapshot()                   the windows and panes of the server, two tmux calls in all
  working(snap, entry, registry)  the live page: the window of the entry exists and its pane (the
                               recorded one, else any pane of the window) runs a program that is
                               not a shell

Env (tests): EXPEDITION_TMUX_SOCKET (tmux -L <socket>).
"""
import os
import subprocess
import sys
import time

__all__ = ["inside", "caller_folder", "caller_screen", "live_windows", "rename_caller", "snapshot", "working"]

SHELLS = {"zsh", "bash", "sh", "fish", "dash", "ksh", "tcsh"}


def die(msg, code=1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def tmux(*args, check=False):
    sock = os.environ.get("EXPEDITION_TMUX_SOCKET")
    cmd = ["tmux", "-L", sock, *args] if sock else ["tmux", *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def tmux_out(*args):
    sock = os.environ.get("EXPEDITION_TMUX_SOCKET")
    cmd = ["tmux", "-L", sock] if sock else ["tmux"]
    r = subprocess.run(cmd + list(args), capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def inside():
    return bool(os.environ.get("TMUX"))


def caller_folder():
    pane = os.environ.get("TMUX_PANE", "")
    if not os.environ.get("TMUX") or not pane:
        return ""
    r = tmux("display-message", "-p", "-t", pane, "#{pane_current_path}")
    folder = r.stdout.strip() if r.returncode == 0 else ""
    return folder


def live_windows():
    return tmux("list-windows", "-a", "-F", "#{session_name}:#{window_id}").stdout.split()


def caller_screen():
    return tmux("capture-pane", "-p", "-t", os.environ.get("TMUX_PANE", "")).stdout


def rename_caller(name, typed=False):
    pane = os.environ.get("TMUX_PANE", "")
    info = tmux("display-message", "-p", "-t", pane, "#{session_name}:#{window_id} #{pane_id}")
    if not pane or info.returncode or len(info.stdout.split()) != 2:
        die(f"no tmux pane found for TMUX_PANE='{pane}'; nothing typed. Type /rename {name} yourself")
    target, pane_id = info.stdout.split()
    if not typed:
        tmux("send-keys", "-t", pane_id, "-l", "--", f"/rename {name}", check=True)
        time.sleep(0.3)  # tmux needs a moment to draw the typed text before Enter (as runner.sh type_into)
    tmux("send-keys", "-t", pane_id, "Enter", check=True)
    return target, pane_id


def snapshot():
    windows = set(tmux_out("list-windows", "-a", "-F", "#{session_name}:#{window_id}").split())
    panes = {}  # window: [(pane id, dead, command)], one tmux call for every pane of the server
    for row in tmux_out("list-panes", "-a", "-F", "#{session_name}:#{window_id} #{pane_id} #{pane_dead} #{pane_current_command}").splitlines():
        f = row.split(" ", 3) + [""] * 3
        panes.setdefault(f[0], []).append((f[1], f[2], f[3].lstrip("-")))
    return windows, panes


def working(snap, e, registry):
    windows, panes = snap
    if e["tmux"] not in windows:
        return False
    own = [p for p in panes.get(e["tmux"], []) if not e.get("pane") or p[0] == e["pane"]]
    return any(dead == "0" and cmd and cmd not in SHELLS for _, dead, cmd in own)
