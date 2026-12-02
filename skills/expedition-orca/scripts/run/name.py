#!/usr/bin/env python3
"""Forwarder: expedition-orca is a name for the expedition skill; runs scripts/run/name.py of expedition."""
import os, sys
from pathlib import Path

skill = Path(os.environ.get("EXPEDITION_SKILL_DIR") or Path.home() / ".claude/skills/expedition")
target = skill / "scripts/run/name.py"
os.execv(sys.executable, [sys.executable, "-I", str(target), *sys.argv[1:]])
