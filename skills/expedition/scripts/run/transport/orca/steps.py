"""Orca steps of run/name.py and of the live page job of run/nudge-watch.sh: the same public
steps as transport/tmux/steps.py (__all__, see there), for the terminal tabs of the Orca app
(D62). transport/pick.py loads this file by its path; it loads orca_term.py of its own folder,
which makes every orca call. A window and its pane are one terminal handle (term_...).

Orca only: rename_caller stops with one line when Orca refuses the send (no traceback); working
judges an entry with no stored login pid ("orca_pid") by what Orca says about the agent in its
tab (reference/transport/orca.md); working finds the terminal of an entry whose handle changes at
each `terminal list` call (orca_term.py, "A handle that changes"): when the handle of the entry is
not in the snapshot, it takes the handle that the registry holds now, else it heals the registry
one time and takes the list of that heal as the snapshot, as `orca_term.py live <registry>` does.

Env (tests): EXPEDITION_ORCA_CMD (the orca command).
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

__all__ = ["inside", "caller_folder", "caller_screen", "live_windows", "rename_caller", "snapshot", "working"]

_OT = []
_HEALED = set()  # id of each snapshot that working() healed (see working)


def _ot():
    """orca_term.py of this folder, loaded once."""
    if not _OT:
        spec = importlib.util.spec_from_file_location("expedition_orca_term", Path(__file__).resolve().parent / "orca_term.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _OT.append(mod)
    return _OT[0]


def die(msg, code=1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def inside():
    return bool(os.environ.get("ORCA_TERMINAL_HANDLE"))


def caller_folder():
    if not inside():
        return ""
    return _ot().self_info()[2]


def live_windows():
    return _ot().live()


def caller_screen():
    return _ot().screen(os.environ.get("ORCA_TERMINAL_HANDLE", "")) or ""


def rename_caller(name, typed=False):
    OT = _ot()
    pane = os.environ.get("ORCA_TERMINAL_HANDLE", "")
    if OT.show(pane) is None:
        die(f"no Orca terminal found for ORCA_TERMINAL_HANDLE='{pane}'; nothing typed. Type /rename {name} yourself")
    text = [] if typed else ["--text", f"/rename {name}"]
    if OT.orca("terminal", "send", "--terminal", pane, *text, "--enter") is None:
        die(f"could not type into '{pane}': {OT.orca.last_error}; nothing typed. Type /rename {name} yourself")
    return pane, pane


def snapshot():
    return set(_ot().live())  # every connected terminal handle, one orca call


def _now(e, registry):
    """(window, pane) of the registry entry of e as the registry holds them now: a heal of this job
    or of another command may have moved the entry to a new handle since the job read it."""
    win, pane = e.get("tmux"), e.get("pane") or e.get("tmux")
    OT = _ot()
    name = OT.entry_of(win, registry)
    try:
        x = json.loads(Path(registry).read_text()).get(name) if name else None
    except (OSError, ValueError, AttributeError):
        x = None
    if isinstance(x, dict) and str(x.get("tmux") or "").startswith("term_"):
        return x["tmux"], x.get("pane") or x["tmux"]
    return win, pane


def working(snap, e, registry):
    registry = str(registry)
    OT = _ot()
    win, pane = e.get("tmux"), e.get("pane") or e.get("tmux")
    if win not in snap:
        win, pane = _now(e, registry)
    if win not in snap and id(snap) not in _HEALED:
        # A tab whose handle changes at each list call: the list of the snapshot gave it a handle the
        # registry does not hold. One heal (one more list call) writes the handle of its own list into
        # the registry; that list becomes the snapshot, so the next entries are compared with it. One
        # heal per snapshot: a second list call would change the handles of that list again.
        _HEALED.add(id(snap))
        _, res = OT.heal(registry)
        if res:
            snap.clear()
            snap.update(t["handle"] for t in res.get("terminals", []) if t.get("connected") and t.get("handle"))
            win, pane = _now(e, registry)
    if win not in snap:
        return False
    # on_entry: when another command's list call makes the handle unknown before the show of
    # typable, heal and ask again on the handle of now.
    return bool(OT.on_entry(pane, lambda h: OT.typable(h, registry), registry)[0])
