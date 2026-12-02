#!/usr/bin/env python3
"""Forwarder: runs scripts/run/transport/orca/orca_term.py of the expedition skill, or gives its
functions to a caller that loads this file by its path (the note watcher of the old copy)."""
import importlib.util, os, sys
from pathlib import Path

skill = Path(os.environ.get("EXPEDITION_SKILL_DIR") or Path.home() / ".claude/skills/expedition")
target = skill / "scripts/run/transport/orca/orca_term.py"
if __name__ == "__main__":
    os.execv(sys.executable, [sys.executable, "-I", str(target), *sys.argv[1:]])
spec = importlib.util.spec_from_file_location("expedition_orca_term_moved", target)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
globals().update({k: v for k, v in vars(module).items() if not k.startswith("__")})
