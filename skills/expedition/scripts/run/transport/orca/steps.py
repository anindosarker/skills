"""Orca steps of run/name.py and of the live page job of run/nudge-watch.sh: the same public
steps as transport/tmux/steps.py (__all__, see there), for the terminal tabs of the Orca app
(D62). transport/pick.py loads this file by its path; it loads orca_term.py of its own folder,
which makes every orca call. A window and its pane are one terminal handle (term_...).

Orca only: rename_caller stops with one line when Orca refuses the send (no traceback); working
judges an entry with no stored login pid ("orca_pid") by what Orca says about the agent in its
tab (reference/transport/orca.md).

Env (tests): EXPEDITION_ORCA_CMD (the orca command).
"""
import importlib.util
import os
import sys
from pathlib import Path

__all__ = ["inside", "caller_folder", "live_windows", "rename_caller", "snapshot", "working"]

_OT = []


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


def rename_caller(name):
    OT = _ot()
    pane = os.environ.get("ORCA_TERMINAL_HANDLE", "")
    if OT.show(pane) is None:
        die(f"no Orca terminal found for ORCA_TERMINAL_HANDLE='{pane}'; nothing typed. Type /rename {name} yourself")
    if OT.orca("terminal", "send", "--terminal", pane, "--text", f"/rename {name}", "--enter") is None:
        die(f"could not type into '{pane}': {OT.orca.last_error}; nothing typed. Type /rename {name} yourself")
    return pane, pane


def snapshot():
    return set(_ot().live())  # every connected terminal handle, one orca call


def working(snap, e, registry):
    if e.get("tmux") not in snap:
        return False
    return _ot().typable(e.get("pane") or e.get("tmux"), str(registry))
