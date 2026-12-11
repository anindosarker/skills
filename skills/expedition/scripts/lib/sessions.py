#!/usr/bin/env python3
"""Read a Claude Code session transcript (D51): its path, its model requests, its size and its
name. Library, no CLI; load it with load("lib/sessions") of lib/common.py.

A transcript is <projects>/<project folder>/<session id>.jsonl, one JSON record per line.
<projects> is the environment variable EXPEDITION_PROJECTS (a check points it at a scratch
folder), else ~/.claude/projects. The session writes its transcript while a script reads it, so
the last line may be cut: a line that is not JSON is passed over.

- transcript(session_id): the path of the transcript, or None when there is no such file.
- requests(path): one row for each model request of the main conversation: the "assistant"
  records with isSidechain false (a sidechain is a sub-agent). A request is written up to five
  times (one record for each content block) with the same message.id and the same usage, so each
  id is counted one time. Records of the model "<synthetic>" are no request (a local notice with
  zero usage). A row: {"id", "time", "model", "input_tokens", "cache_read_input_tokens",
  "cache_creation_input_tokens", "output_tokens"}, in the order of the file.
- size(path): the context of the last request, input_tokens + cache_read_input_tokens +
  cache_creation_input_tokens of the last row; 0 when there is no row.
- name(path): the name of the session: the last "custom-title" record (set by /rename or
  claude -n), else the last "agent-name" record; "" when there is none.

The roll over by size (D51, D72), used by lead/step.py and status/report.py:
- caller(): the session that runs the script, the id in CLAUDE_CODE_SESSION_ID; "" when not set.
- size_of(session_id): size() of its transcript; 0 when there is no transcript.
- registry(): the runner registry, the file EXPEDITION_REGISTRY, else
  ~/.claude/expedition-runners.json; {} when it cannot be read or is not a JSON object.
- runner_of(session_id, reg, kinds=("runner",)): the name of the entry with that "uuid" that is
  not the "lead" entry and whose kind is in kinds (no kind is a runner, as in runner.sh list; a
  spec writer is of kind "fork"); "" when none.
- limit(var, default): the number in the environment variable var, else default. A value that is
  not a whole number gives one warning on stderr that names the value and the default.

The release folder of a session (spec 24, module 1.6.4): two projects on one machine can have a
release of the same name, so a session belongs to a release folder, not to a release name. A
release folder is the absolute path of .ai/plans/<release>/<owner> with every link resolved
(os.path.realpath): the plans folder of a code repository can be a link to another folder, and
both paths give the same release folder.
- release_folder(release, cwd=None): the release folder of the release seen from the folder cwd
  (else the current folder), found as the scripts find a release (repo_root and detect_owner of
  lib/common.py; when the owner found is not a folder of this release, its one owner folder);
  "" when none is found. Never stops the caller and prints nothing.
- entry_folder(entry, release=None): the release folder of a registry entry: its field "folder";
  an entry written before that field (no "folder") gives release_folder(its "release", else
  release, its "cwd"); "" when that cannot be found (no "cwd", the folder is gone, no such release
  under it).
- same_folder(entry, release, folder): the entry belongs to a call of the release whose release
  folder is folder. The one rule of every script that picks an entry by release; the caller checks
  the release name itself (a lead entry has no "release").
- lead_of(reg, release, folder, top=False): the lead entry of the release folder: key "lead",
  "folders" -> folder; else "releases" -> release when that entry belongs to folder; else (top
  True, or a registry without "releases", the old form) the top-level fields of key "lead" when
  they belong to folder. {} when none.
"""
import glob
import json
import os
import re
import sys
from pathlib import Path

USAGE_KEYS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")
CONTEXT_KEYS = USAGE_KEYS[:3]  # what the model read for one request: its context
ID_RE = re.compile(r"^[0-9A-Za-z-]+$")  # a session id is a uuid; anything else finds no file


def projects():
    return os.environ.get("EXPEDITION_PROJECTS") or str(Path.home() / ".claude" / "projects")


def transcript(session_id):
    """The path of <projects>/*/<session_id>.jsonl, or None."""
    if not session_id or not ID_RE.match(session_id):
        return None
    hits = sorted(glob.glob(f"{glob.escape(projects())}/*/{session_id}.jsonl"))
    return Path(hits[0]) if hits else None


def records(path):
    """Each JSON object of the file, in order; a line that is not a JSON object is passed over."""
    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return
    with f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                yield rec


def requests(path):
    rows, seen = [], set()
    for rec in records(path):
        if rec.get("type") != "assistant" or rec.get("isSidechain"):
            continue
        msg = rec.get("message")
        if not isinstance(msg, dict) or msg.get("model") == "<synthetic>":
            continue
        usage = msg.get("usage")
        if not isinstance(usage, dict):
            continue
        key = msg.get("id") or rec.get("uuid")
        if key in seen:
            continue
        seen.add(key)
        row = {"id": key, "time": rec.get("timestamp", ""), "model": msg.get("model", "")}
        for k in USAGE_KEYS:
            v = usage.get(k)
            row[k] = v if isinstance(v, int) else 0
        rows.append(row)
    return rows


def size(path):
    rows = requests(path)
    return sum(rows[-1][k] for k in CONTEXT_KEYS) if rows else 0


def name(path):
    title = agent = ""
    for rec in records(path):
        if rec.get("type") == "custom-title":
            title = (rec.get("customTitle") or "").strip() or title
        elif rec.get("type") == "agent-name":
            agent = (rec.get("agentName") or "").strip() or agent
    return title or agent


def caller():
    return os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()


def size_of(session_id):
    path = transcript(session_id)
    return size(path) if path else 0


def registry():
    p = Path(os.environ.get("EXPEDITION_REGISTRY") or Path.home() / ".claude" / "expedition-runners.json")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def runner_of(session_id, reg, kinds=("runner",)):
    if not session_id:
        return ""
    for n, e in reg.items():
        if n == "lead" or not isinstance(e, dict) or e.get("kind", "runner") not in kinds:
            continue
        if e.get("uuid") == session_id:
            return n
    return ""


def limit(var, default):
    raw = os.environ.get(var, "").strip()
    if not raw:
        return default
    if raw.isdigit():
        return int(raw)
    print(f"warning: {var}={raw!r} is not a number of tokens; the limit is {default}", file=sys.stderr)
    return default


# --- the release folder of a session (spec 24, module 1.6.4) ---

_FOLDERS = {}  # (release, real cwd) -> release folder: one lookup per process for each pair


def _common():
    """lib/common.py, loaded once by its path (the name every script gives it)."""
    name = "expedition_lib_common"
    if name not in sys.modules:
        import importlib.util
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / "common.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


def release_folder(release, cwd=None):
    import contextlib
    import io
    try:
        here = os.getcwd()
    except OSError:
        return ""
    cwd = os.path.realpath(cwd or here)
    key = (release, cwd)
    if key in _FOLDERS:
        return _FOLDERS[key]
    found = ""
    if release and os.path.isdir(cwd):
        C = _common()
        try:
            os.chdir(cwd)
            with contextlib.redirect_stderr(io.StringIO()):
                root = C.repo_root(None, release)
                base = root / ".ai" / "plans" / release
                try:
                    owner = C.detect_owner(root, None)
                except SystemExit:
                    owner = ""
                folder = base / owner if owner else None
                if folder is None or not folder.is_dir():
                    owners = [d for d in base.iterdir() if d.is_dir()] if base.is_dir() else []
                    folder = owners[0] if len(owners) == 1 else None
                if folder is not None and folder.is_dir():
                    found = os.path.realpath(folder)
        except (SystemExit, OSError):
            found = ""
        finally:
            os.chdir(here)
    _FOLDERS[key] = found
    return found


def entry_folder(entry, release=None):
    if not isinstance(entry, dict):
        return ""
    f = entry.get("folder")
    if isinstance(f, str) and f:
        return f
    rel, cwd = entry.get("release") or release, entry.get("cwd")
    if not isinstance(rel, str) or not isinstance(cwd, str) or not cwd or not os.path.isdir(cwd):
        return ""
    return release_folder(rel, cwd)


def same_folder(entry, release, folder):
    if not folder:
        return True  # no release folder found from the call: the release name alone, as before
    found = entry_folder(entry, release)
    # An entry whose release folder cannot be found (written before the field "folder", with no
    # "cwd" or a folder that is gone) is matched by the release name as before, so that no live
    # session of this machine is lost by the change.
    return not found or found == folder


def lead_of(reg, release, folder, top=False):
    lead = reg.get("lead") if isinstance(reg, dict) and isinstance(reg.get("lead"), dict) else {}
    folders = lead.get("folders") if isinstance(lead.get("folders"), dict) else {}
    if folder and isinstance(folders.get(folder), dict):
        return folders[folder]
    rels = lead.get("releases")
    if isinstance(rels, dict):
        mine = rels.get(release)
        if isinstance(mine, dict) and same_folder(mine, release, folder):
            return mine
        if not top:
            return {}
    top_fields = {k: v for k, v in lead.items() if k not in ("releases", "folders")}
    return top_fields if top_fields and same_folder(top_fields, release, folder) else {}
