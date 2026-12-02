"""The pick of the terminal tool (D62), for run/name.py and the live page job of
run/nudge-watch.sh, which load this file by its path. It holds the two rules of transport/pick.sh
and the load of the steps of a tool, and no step:
- the tool of the caller: Orca when ORCA_TERMINAL_HANDLE is set (Orca sets it in each of its
  terminals), else tmux, also outside tmux; the name is written here and in pick.sh, not read from
  a file of orca/, so a session in tmux needs no file of the Orca folder (D64);
- the tool of a handle: "term_..." is of Orca, every other handle of tmux, an empty handle of the
  caller.
steps(tool) gives the module <tool>/steps.py (the tool of the caller by default), loaded once by
its path; steps(tool_of(handle)) is the module of the tool of a handle. tools(registry) names the
tools of a job over the whole registry: the tool of the caller, and the other tool when an entry
other than "lead" that is not stopped has a handle of it (the rule of each_tool in pick.sh), so a
registry of one tool loads no file of the other.
"""
import importlib.util
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
_STEPS = {}


def caller_tool():
    return "orca" if os.environ.get("ORCA_TERMINAL_HANDLE") else "tmux"


def tool_of(handle):
    if not handle:
        return caller_tool()
    return "orca" if str(handle).startswith("term_") else "tmux"


def steps(tool=None):
    tool = tool or caller_tool()
    if tool not in _STEPS:
        spec = importlib.util.spec_from_file_location(f"expedition_transport_{tool}", HERE / tool / "steps.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _STEPS[tool] = mod
    return _STEPS[tool]


def tools(registry):
    """The tool of the caller first, then the other tool when an entry other than "lead" that is
    not stopped has a handle of it."""
    mine = caller_tool()
    found = {tool_of(e.get("tmux")) for n, e in (registry or {}).items()
             if n != "lead" and isinstance(e, dict) and e.get("state") != "stopped" and e.get("tmux")}
    return [mine] + sorted(found - {mine})
