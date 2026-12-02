#!/usr/bin/env python3
"""A test copy of this skill under its own name (D65): install, remove and list.

  test_skill.py install <name>   copy the skill folder of this script to ~/.claude/skills/<name>/
  test_skill.py remove <name>    stop the note watcher of the copy, delete the copy, its registry
                                 and its state folder
  test_skill.py list             one line for each copy

A test copy is a real folder, not a link: a worktree is removed after its merge, and the copy must
stay. In the copy each place where the skill names itself names the copy (the table NAMES below):
the "name:" line of SKILL.md, the path of the skill folder under ~/.claude/skills, the registry
file and the state folder (<base>-runners), the slash command, "the <base> skill" in prompts and
printed lines, and the skill of each scene of evals.json. So a session that runs
/<name> reads the rules of the copy, and each script of the copy writes ~/.claude/<name>-runners.json
and ~/.claude/<name>-runners/, with no environment variable set, in a tmux window and in an Orca tab.

Left as they are in the copy (KEEP): CHANGELOG.md, scripts/migrate/ and example/ (history and
filled examples), the EXPEDITION_ variables and the default session names. A variable of PATH_VARS
that is set wins over the paths of the copy, so a session of the copy starts in a shell without them;
install warns when its own shell sets one.

The file .test-copy in the copy holds what it was made from (the worktree, the skill folder in it,
the commit, whether it had uncommitted changes) and the time. install, remove and list know a copy
by that file. install writes the copy into a new folder, checks it there, and only then puts it in
place, so a failed install leaves the copy that was there before.

This script never writes a file of the skill it is run from, and never reads or writes the live
skill, its registry or its state folder: every path it writes is ~/.claude/skills/<name>,
~/.claude/<name>-runners.json(.lock) or ~/.claude/<name>-runners, and <name> is never <base>.
Its own text names the live skill only through BASE, so that a copy of this file is not changed
by the names it changes.

Exit: 0 done; 1 refused or a name left in the copy (one line says why and what to do); 2 usage.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # the copy and the worktree get no __pycache__ from this script

BASE = "expedition"  # the name of the skill this script belongs to
SKILL = Path(__file__).resolve().parent.parent.parent  # the skill folder of this script
MARK = ".test-copy"
# Names a test copy cannot take: the skill itself, its old Orca name, and the roll-over skill that
# every copy uses from this machine.
RESERVED = (BASE, BASE + "-orca", "roll-over")
# A skill name: lowercase letters, digits and hyphens, at most 64 characters, no reserved word
# (skill authoring rules); a dot is not allowed, so a version is written v2-3.
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NAME_MAX = 64
NAME_WORDS = ("anthropic", "claude")
# Files and folders of the skill that the copy keeps word for word: history and filled examples.
KEEP = ("CHANGELOG.md", "scripts/migrate/", "example/")
# Files the copy leaves out: caches of the worktree.
SKIP_PARTS = {"__pycache__", ".DS_Store"}
# Variables that win over the paths of the copy: each names the runner.sh, the registry, the state
# folder or a file of the live skill when it is set. A shell that another session of the skill
# started can have one of them.
PATH_VARS = ("EXPEDITION_RUNNER_SH", "EXPEDITION_REGISTRY", "EXPEDITION_STATE_DIR", "EXPEDITION_ROLLOVER_SH",
             "NUDGE_REGISTRY", "NUDGE_STATE", "NUDGE_LOG", "NUDGE_RESUME_STATE")
# Set in each window that runner.sh starts: with it, a session is a runner, so a lead of the copy
# does not record itself in the registry of the copy. Not a path, so not in PATH_VARS.
RUNNER_VAR = "EXPEDITION_RUNNER"
# A note watcher that got SIGTERM ends within a second; five seconds leaves room for a busy machine.
WATCH_STOP_WAIT = 5.0
# Five looks per second: the wait ends soon after the process ends, with no busy loop.
WATCH_STOP_POLL = 0.2

# What a name is followed by when it is the whole name: not a letter, a digit, "-" or "_".
END = r"(?![-a-z0-9_])"
# (what it is, the pattern, the replacement with {name}). Applied in this order to each text file
# of the copy but KEEP; the "name:" line only to the front matter of SKILL.md (front_matter).
NAMES = (
    ("skill folder", re.compile(r"(\.claude/skills/)" + BASE + END), r"\g<1>{name}"),
    ("registry and state folder", re.compile(BASE + r"-runners"), "{name}-runners"),
    ("command", re.compile(r"(?<![\w./~-])/" + BASE + END), "/{name}"),
    # "the <base> skill" in a prompt or a printed line: a session that follows it opens the live skill.
    ("skill in prose", re.compile(r"(?<![\w-])" + BASE + r"( skill)"), r"{name}\g<1>"),
    # The skill of each scene of evals.json, so a replay of the scenes of the copy loads the copy.
    ("eval skill", re.compile(r'("skills":\s*\[[^\]]*")' + BASE + r'(")'), r"\g<1>{name}\g<2>"),
)
# The check after the write: a line of the copy that still names the skill. Wider than NAMES on
# purpose: any "/<base>" path left (a worktree path, a path NAMES does not know) is reported too.
LEFT = re.compile(r"\.claude/skills/" + BASE + r"([^-a-z0-9]|$)|" + BASE + r"-runners|/" + BASE + r"([^-a-z0-9]|$)"
                  r"|(?<![\w-])" + BASE + r" skill|\"skills\":\s*\[[^\]]*\"" + BASE + r"\"")
FRONT_NAME = re.compile(r"^name:\s*" + BASE + r"\s*$", re.M)


def die(msg, code=1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def claude_dir():
    return Path.home() / ".claude"


def copy_dir(name):
    return claude_dir() / "skills" / name


def registry_of(name):
    return claude_dir() / f"{name}-runners.json"


def state_of(name):
    return claude_dir() / f"{name}-runners"


def kept(rel):
    return any(rel == k or (k.endswith("/") and rel.startswith(k)) for k in KEEP)


def check_name(name, verb):
    if name in RESERVED:
        die(f"'{name}' is the name of a skill of this machine, not of a test copy; nothing written. "
            f"Give a name of its own, for example {BASE}-v2-3")
    if len(name) > NAME_MAX or not NAME_RE.match(name) or any(w in name for w in NAME_WORDS):
        die(f"'{name}' is not a skill name: lowercase letters, digits and hyphens only, at most {NAME_MAX}, "
            f"no dot and no word {' or '.join(NAME_WORDS)}; nothing written. For version 2.3 write {BASE}-v2-3")
    target = copy_dir(name)
    if target.is_symlink():
        die(f"{target} is a link, not a test copy; nothing written. Remove the link yourself, or {verb} another name")
    if verb == "remove" and not target.exists():
        die(f"no test copy {name}: {target} does not exist; nothing written. "
            f"test_skill.py list shows the copies")
    if target.exists() and not (target / MARK).is_file():
        die(f"{target} has no {MARK}, so it is not a test copy; nothing written. {verb.capitalize()} another name")
    return target


def git(*args):
    r = subprocess.run(["git", "-C", str(SKILL), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def source_facts():
    top = git("rev-parse", "--show-toplevel")
    commit = git("rev-parse", "--short", "HEAD") if top else None
    dirty = bool(git("status", "--porcelain", "--", ".")) if top else None
    root = Path(top).resolve() if top else SKILL.parent
    # The skill folder as a list of folder names in the worktree: the copy's own check then finds
    # no path of the skill in this file.
    return {"worktree": str(root), "skill_folder": list(SKILL.relative_to(root).parts), "commit": commit,
            "uncommitted_changes": dirty,
            "made": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}


def front_matter(text, name):
    """The "name:" line of the front matter of SKILL.md: the text between the first two "---"."""
    if not text.startswith("---\n"):
        return text
    end = text.find("\n---", 4)
    if end < 0:
        return text
    return FRONT_NAME.sub(f"name: {name}", text[:end], count=1) + text[end:]


def rename(text, name):
    for _, pat, repl in NAMES:
        text = pat.sub(repl.format(name=name), text)
    return text


def write_copy(dest, name):
    """Copy SKILL to dest with the names changed; return the count of changed lines per file."""
    changed = {}
    for src in sorted(SKILL.rglob("*")):
        rel = src.relative_to(SKILL).as_posix()
        if SKIP_PARTS & set(src.relative_to(SKILL).parts) or rel == MARK:
            continue
        out = dest / rel
        if src.is_dir():
            out.mkdir(parents=True, exist_ok=True)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out)  # also the mode: the shell scripts stay executable
        if kept(rel):
            continue
        try:
            text = src.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # not text: no name in it to change
        new = rename(text, name)
        if rel == "SKILL.md":
            new = front_matter(new, name)
        if new != text:
            out.write_text(new, encoding="utf-8")
            shutil.copystat(src, out)
            changed[rel] = sum(a != b for a, b in zip(text.splitlines(), new.splitlines()))
    return changed


def left_names(dest):
    """Each line of the copy (but KEEP and .test-copy) that still names the skill: (file, line, text)."""
    hits = []
    for f in sorted(dest.rglob("*")):
        rel = f.relative_to(dest).as_posix()
        if not f.is_file() or kept(rel) or rel == MARK:
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for i, line in enumerate(lines, 1):
            if LEFT.search(line):
                hits.append((rel, i, line.strip()))
    skill_md = dest / "SKILL.md"
    if skill_md.is_file():
        text = skill_md.read_text(encoding="utf-8")
        head = text[:text.find("\n---", 4)] if text.startswith("---\n") else ""
        for i, line in enumerate(head.splitlines(), 1):
            if FRONT_NAME.match(line):
                hits.append(("SKILL.md", i, line.strip()))
    return hits


def cmd_install(name):
    if (SKILL / MARK).exists():
        die(f"{SKILL} is a test copy itself; nothing written. Run install from the skill folder of a worktree: "
            f"python3 -I <worktree>/skills/<skill>/scripts/dev/test_skill.py install {name}")
    target = check_name(name, "install")
    skill_md = SKILL / "SKILL.md"
    if not skill_md.is_file() or not FRONT_NAME.search(skill_md.read_text(encoding="utf-8")):
        die(f"{skill_md} does not say 'name: {BASE}'; nothing written. Run install from the skill {BASE} of a worktree")
    facts = source_facts()
    tmp = claude_dir() / f".{name}.install-tmp"  # beside ~/.claude/skills, so no session loads it as a skill
    old = claude_dir() / f".{name}.install-old"
    if old.is_dir() and not old.is_symlink() and not target.exists():
        old.rename(target)  # a copy that an install stopped halfway left aside: back in place first
    for d in (tmp, old):
        if d.exists() and not d.is_symlink():
            shutil.rmtree(d)
    tmp.mkdir(parents=True)
    try:
        changed = write_copy(tmp, name)
        hits = left_names(tmp)
        if hits:
            for rel, i, line in hits:
                print(f"{rel}:{i}: {line}", file=sys.stderr)
            die(f"{len(hits)} line(s) above still name the skill {BASE}, so a session of the copy would reach the "
                f"live skill; nothing installed. Add the pattern of each to NAMES in scripts/dev/test_skill.py")
        (tmp / MARK).write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            target.rename(old)
        try:
            tmp.rename(target)
        except BaseException as e:  # also Ctrl-C between the two renames
            if old.exists() and not target.exists():
                old.rename(target)
            back = (" the copy that was there is back;" if target.exists()
                    else f" the copy that was there is in {old};" if old.exists() else "")
            die(f"could not put the new copy in place ({type(e).__name__}: {e});{back} run install {name} again")
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
        if old.exists() and target.exists():  # with no copy in place, the old one stays for the user
            shutil.rmtree(old)
    # A critical step is checked after it ran: the copy is in place and says its name.
    if not (target / MARK).is_file() or f"name: {name}\n" not in (target / "SKILL.md").read_text(encoding="utf-8"):
        die(f"{target} is not complete after the install; run install {name} again")
    dirty = " (with uncommitted changes)" if facts["uncommitted_changes"] else ""
    print(f"installed {name}: {target}, from {facts['worktree']} at {facts['commit'] or 'no commit'}{dirty}")
    print(f"changed {sum(changed.values())} line(s) in {len(changed)} file(s); registry {registry_of(name)}, "
          f"state folder {state_of(name)}")
    print(f"start a session of the copy: /{name} discuss <release>, in a new claude session")
    found = [v for v in PATH_VARS if os.environ.get(v)]
    if found:
        print(f"warning: this shell sets {', '.join(found)}; each wins over the paths of the copy. Start the "
              f"session of the copy in a shell without them (env -u {' -u '.join(found)} claude ...)", file=sys.stderr)
    if os.environ.get(RUNNER_VAR):
        print(f"warning: this shell sets {RUNNER_VAR}, so a session started in it is a runner; start a lead of the "
              f"copy in a shell without it (env -u {RUNNER_VAR} claude ...)", file=sys.stderr)


def read_registry(name):
    try:
        data = json.loads(registry_of(name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def open_entries(reg):
    """The runner and fork entries that are not stopped: [(name, handle)]."""
    return [(n, e.get("tmux") or "") for n, e in reg.items()
            if n != "lead" and isinstance(e, dict) and e.get("state") != "stopped"]


def lead_entries(reg):
    lead = reg.get("lead") if isinstance(reg.get("lead"), dict) else {}
    rels = lead.get("releases") if isinstance(lead.get("releases"), dict) else {}
    return [(f"lead {r}", e.get("tmux") or "") for r, e in rels.items() if isinstance(e, dict)]


def load(path, mod_name):
    spec = importlib.util.spec_from_file_location(mod_name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def windows_of(target, tool):
    """The live windows of a tool by the steps of the copy, or None when they cannot be read. No
    tmux server, or no tmux command, means no live tmux window; for Orca the orca command must answer."""
    run = target / "scripts/run/transport"
    try:
        if tool == "orca":
            ot = load(run / "orca/orca_term.py", "test_copy_orca_term")
            r = ot.orca("terminal", "list")
            if r is None:
                return None
            return {t["handle"] for t in r.get("terminals", []) if t.get("connected") and t.get("handle")}
        steps = load(run / "tmux/steps.py", "test_copy_tmux_steps")
        try:
            r = steps.tmux("list-windows", "-a", "-F", "#{session_name}:#{window_id}")
        except OSError:
            return set()  # no tmux command: no tmux window
        if r.returncode and not re.search(r"no server running|error connecting", r.stderr):
            return None
        return set(r.stdout.split())
    except (Exception, SystemExit):
        return None


def tool_of(handle):
    """The tool of a window handle: an Orca tab handle starts with term_, else it is a tmux window."""
    return "orca" if handle.startswith("term_") else "tmux"


def alive_handles(target, handles):
    """(the handles of the list whose window is alive, the tools whose windows cannot be read)."""
    live, unread = set(), []
    for tool in sorted({tool_of(h) for h in handles}):
        w = windows_of(target, tool)
        if w is None:
            unread.append(tool)
        else:
            live |= w
    return {h for h in handles if h in live}, unread


def watcher_pid(target, state):
    """The pid of the note watcher of the copy: the pid file of its state folder names a process
    that runs nudge-watch.sh of the copy; else None."""
    try:
        pid = int((state / "nudge-watch.pid").read_text().strip())
    except (OSError, ValueError):
        return None
    r = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True)
    own = str(target / "scripts/run/nudge-watch.sh")
    return pid if r.returncode == 0 and own in r.stdout else None


def cmd_remove(name):
    target = check_name(name, "remove")
    reg = read_registry(name)
    runners = open_entries(reg)
    entries = runners + lead_entries(reg)
    live, unread = alive_handles(target, [h for _, h in entries if h])
    if unread:
        parts = [f"{tool} (for {', '.join(n for n, h in entries if h and tool_of(h) == tool)})" for tool in unread]
        stop = (f"; or stop each runner with {target}/scripts/run/runner.sh stop <release>, then remove again"
                if any(h and tool_of(h) in unread for _, h in runners) else ", then remove again")
        die(f"cannot read the windows of {', '.join(parts)} of the copy {name}; nothing written. "
            f"Run remove from a terminal where the command of {' and '.join(unread)} answers{stop}")
    busy = [n for n, h in entries if h and h in live]
    if busy:
        die(f"{', '.join(busy)} of the copy {name} still has a live window; nothing written. Stop each with "
            f"{target}/scripts/run/runner.sh stop <release>, or close the lead, then remove again")
    state = state_of(name)
    pid = watcher_pid(target, state)
    if pid:
        os.kill(pid, signal.SIGTERM)
        end = time.time() + WATCH_STOP_WAIT
        while time.time() < end and watcher_pid(target, state):
            time.sleep(WATCH_STOP_POLL)
        if watcher_pid(target, state):
            die(f"the note watcher of {name} (pid {pid}) did not stop; nothing deleted. Stop it with kill {pid}, "
                f"then remove again")
        print(f"note watcher of {name} stopped (pid {pid})")
    shutil.rmtree(target)
    for f in (registry_of(name), Path(str(registry_of(name)) + ".lock")):
        if f.is_file():
            f.unlink()
    if state.is_dir() and not state.is_symlink():
        shutil.rmtree(state)
    left = [p for p in (target, registry_of(name), state) if p.exists()]
    if left:
        die(f"still there after remove: {', '.join(map(str, left))}; delete it by hand")
    print(f"removed {name}: {target}, {registry_of(name)}, {state}")


def cmd_list():
    root = claude_dir() / "skills"
    rows = []
    for d in sorted(root.iterdir()) if root.is_dir() else ():
        if d.is_symlink() or not (d / MARK).is_file():
            continue
        try:
            f = json.loads((d / MARK).read_text(encoding="utf-8"))
        except ValueError:
            f = {}
        folder = str(Path(f.get("worktree") or "?", *(f.get("skill_folder") or [])))
        commit = (f.get("commit") or "no commit") + ("+uncommitted" if f.get("uncommitted_changes") else "")
        count = len(open_entries(read_registry(d.name)))
        rows.append(f"{d.name}  {folder}  {commit}  {f.get('made') or '?'}  {count} not stopped")
    print("\n".join(rows) if rows else f"no test copy in {root}")


def main():
    p = argparse.ArgumentParser(description="A test copy of this skill under its own name (D65).",
                                epilog=f"Example: python3 -I <worktree>/skills/<skill>/scripts/dev/test_skill.py install {BASE}-v2-3")
    sub = p.add_subparsers(dest="cmd", required=True)
    for verb in ("install", "remove"):
        sub.add_parser(verb).add_argument("name", help=f"the name of the copy, for example {BASE}-v2-3")
    sub.add_parser("list")
    a = p.parse_args()
    if a.cmd == "install":
        cmd_install(a.name)
    elif a.cmd == "remove":
        cmd_remove(a.name)
    else:
        cmd_list()


if __name__ == "__main__":
    main()
