#!/usr/bin/env python3
"""One small release on a test copy of this skill, with real claude sessions (D65).

Usage: python3 -I test_run.py <name> tmux|orca [--keep]
       python3 -I test_run.py --skill <project>/.claude/skills/<name> --home <folder> tmux [--keep]
Example: python3 -I ~/.claude/skills/expedition-v2-3/scripts/dev/test_run.py expedition-v2-3 tmux

<name> is a test copy that scripts/dev/test_skill.py installed under ~/.claude/skills/<name>/.
The script takes the place of the owner in a release of a new scratch project: it types the
owner's words into a real lead of the copy, and reads each result from the files of the release,
the registry of the copy and the git repository of the project. It runs thirteen steps, each with a
time limit, and prints one line "step <n> <what>: pass|fail|skip (<seconds> s)" as each ends:

  1 project      a new git repository <root>/zzt with hello.txt, the release v9.9.x from
                 plan/new_release.py of the copy, and a process file; status/report.py exits 0
  2 lead         a window with claude in the project; "/<name> discuss v9.9.x" typed; the
                 registry of the copy has the lead entry of that window, named <code>-9.9-L, or
                 the next number (-L2, -L3) when an earlier run left a lead entry (run/name.py)
                 and the transcript of the lead has that name
  3 item         one remark typed (a second line "second" in hello.txt), then "iterate" once the
                 lead posted the item; an item file and a decision file with "decider: you". A fresh
                 install types the words of the README: "A", then "compose delegate"
  4 spec writer  the registry of the copy has the fork entry <code>-9.9-E1, its window is alive
                 in the tool of the run, the voice line is its first typed line, and each reply
                 of its own in its transcript is of the model opus (D68)
  5 specs and go a spec folder with a task file; E1.md has its Ownership table; the fork entry
                 is stopped and its window is closed
  6 runner       the runner entry <code>-9.9-R, its window alive, "RUN E1" in its transcript
  7 build        status.json has every milestone of E1 done; master has a merge commit;
                 hello.txt on master has the line "second"
  8 news         status/data/news.json held an entry whose first line starts "E1: done"; a fresh
                 install then types "progress" into the lead, and its reply names E1
  9 quick item   a small remark typed, with no other word: run/quick.json has it ready with a commit
                 that is on master, and no item file, decision file or spec folder is new; then
                 "perfect" typed: it is approved, with one new decision file
 10 unattended   "unattended" typed with two small changes: run/unattended.md is ended, both
                 changes are on master, and each quick item is approved with no word of the owner
 11 note watcher the pid file of the copy names a live nudge-watch.sh of the copy; its log has no
                 error line written during the run
 12 apart        the registry and the state folder of the live skill hold no entry and no file
                 of a session of the run; the pid of the live note watcher is the same; no
                 process of the run ran a script of the live skill, and no transcript of a session
                 of the run names a file of it
 13 end          runner.sh stop of the copy for each runner and fork entry of the run, each window
                 of the run closed, the tmux server of the run ended (not with --keep)

A step that fails ends the steps 3 to 10 (the next print "skip"); the steps 11, 12 and 13 always
run. A failed step prints what it waited for, the last 40 lines of the screen of each window of the
run, and the path of the scratch folder, which then stays. The last line is "test run <tool>:
passed" (exit 0) or "test run <tool>: failed at step <n>" (exit 1); with --keep one more line
says how to end what was kept.

tmux: the run uses a tmux server of its own, started with every EXPEDITION_*, NUDGE_* and ORCA_*
variable unset, so its windows (the lead, and the runner and the spec writer that the lead opens
through runner.sh of the copy) get none of them. orca: the run opens its tabs in the Orca
workspace of the caller; a tab gets no variable from its caller. The lead is started by a small
launcher in the scratch folder that unsets every EXPEDITION_* and NUDGE_* variable in both tools:
such a variable of the caller wins over the paths of the copy (test_skill.py PATH_VARS), and
EXPEDITION_RUNNER makes a session a runner. The launcher then sets one variable for the lead only:
EXPEDITION_FORK_MODEL=opus, the model that run/runner.sh fork gives the spec writer when the lead
starts it with no --model (through run/go.py), so the spec writer is on opus too (D68). Every
script of the copy that this script runs gets the same clean environment.

<root> is expedition-test-run/ in the temporary folder of the user, the same path for each run; a
run deletes it first. claude asks once whether it trusts the folder of a project and keeps the yes
for that path: the tmux part answers it; in an Orca tab the orca command sends no key into that
question, so the person answers it there, or the tmux part runs first.

The sessions are real: claude --model opus --dangerously-skip-permissions in the project folder
(spec 32, section 2.3): the lead by the launcher, the runner by the default of run/runner.sh
start, the spec writer by EXPEDITION_FORK_MODEL of the lead (D68); the process file of the release
also asks for opus for the spec writer and the runner. The script reaches a window only through the steps of run/transport/<tool>/steps.sh
of the copy (open, type, read, close, is it alive), so the run also tests those steps. Its only
own calls of a terminal tool are the start and the end of the tmux server of the run.

It never types into, reads, renames or closes a window that it did not open or that a session of
the run did not open, and it never writes the registry or the state folder of the live skill: it
reads them before step 2 and at step 12, and it names the live skill only through BASE.
It writes the registry of the copy only through the scripts of the copy.

Refuses, exit 2, with one line that says what to do, and opens no window: a <name> with no
.test-copy in ~/.claude/skills/<name>; tmux with no tmux command; orca from a shell that is not
in a terminal of the Orca app, or with no orca command; a registry of the copy that holds an entry
of v9.9.x that is not stopped (a run kept with --keep).

A fresh install (--skill and --home, D79): the skill is the folder that "npx skills add" made in a
project, <project>/.claude/skills/<name>, and <project> is the git repository of the run (step 1
adds hello.txt when it is missing, the release and the process file, and commits). Every session
and every script of the run gets HOME=<folder> and CLAUDE_CONFIG_DIR=<folder>/.claude, so the
registry, the state folder, the transcripts and the config of the run are under <folder>/.claude,
and no session sees a skill of ~/.claude/skills/. The skill has the name of the live skill, so the
run cannot share the home folder of the user. A scratch config has no login of its own: the caller
puts one in the environment of the script (CLAUDE_CODE_OAUTH_TOKEN), and every session gets it.
The run keeps <project> and <folder>: the caller made them. Step 12 also finds a transcript that
names ~/.claude/skills/<name>/ or <folder>/.claude/skills/<name>/ (that folder does not exist for a
project install). tmux only: an Orca tab gets no variable of its caller.
Refuses, exit 2, as above, and: --skill or --home alone; a skill folder with no SKILL.md; a home
folder that does not exist; a project that is not a git repository, or that has the release already.

Env (tests): EXPEDITION_CLAUDE (the claude command of the lead, a stub; the other sessions are
started by runner.sh of the copy, which gets no EXPEDITION_ variable); EXPEDITION_TEST_LIVE_REGISTRY
and EXPEDITION_TEST_LIVE_STATE (the files step 12 reads in place of the registry and the state
folder of the live skill); EXPEDITION_TEST_RUN_LIMIT (seconds: no time limit is longer, for a run
with a stub).
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

sys.dont_write_bytecode = True  # the copy gets no __pycache__ from this script

BASE = "expedition"  # the name of the skill this script belongs to: the live skill
MARK = ".test-copy"
TOOLS = ("tmux", "orca")
RELEASE = "v9.9.x"  # a release number that no real project of this machine uses
OWNER = "owner"
# The folder of the project. Its name gives the session code "zzt" (run/name.py code_of), which
# no live session uses, so a window title of the run is never taken for one of a live session.
FOLDER = "zzt"
MODEL = "opus"  # spec 32, section 2.3: the test is of the scripts and the rules; opus costs less
# The variable that run/runner.sh fork reads for the model of a spec writer started with no
# --model (its default is fable). The launcher of the lead sets it to MODEL (D68).
FORK_MODEL_VAR = "EXPEDITION_FORK_MODEL"
VOICE = "caveman:ultracave"  # the default voice line that runner.sh types first into a new window
REMARK = ("Remark: I want a second line, with the one word second, in hello.txt, below the line "
          "that is there now. This is my choice to make: file it as an item and post it to me with its options. "
          "Build it through an epic, not as a quick item.")
QUICK_REMARK = "hello.txt needs a third line, with the one word third"  # no word that starts work: the remark is the go
UNATTENDED = ("unattended: add b.txt with the one word bee, and c.txt with the one word sea. "
              "No release. Decide yourself, I have no question open: go")
SCRUB = ("EXPEDITION_", "NUDGE_")  # the variables that no session of the run may get
# The scratch folder of every run, the same path each time: claude asks once whether it trusts the
# folder of a project, and keeps the yes for that path. The tmux part gives the yes (wait_box); in
# an Orca tab the orca command sends no key into that question, so the person answers it there, or
# the tmux part runs first. A run deletes the scratch folder of the run before it.
ROOT = Path(tempfile.gettempdir()).resolve() / f"{BASE}-test-run"

# Time limits, in seconds. A real session of claude on opus takes from seconds to minutes for a
# turn; a spec writer and a builder each take some minutes. Each limit is about three times the
# longest time seen for that wait, so a slow machine does not fail a step that works.
LEAD_READY = 180     # claude starts and shows its input box: 5 to 30 s, more while MCP servers start
LEAD_TURN = 900      # the first turn of a lead reads SKILL.md and runs lead/step.py start
ITEM = 900           # the lead files the remark as an item and posts it
DECISION = 900       # after "iterate" the lead writes the decision file
FORK = 1200          # the lead makes the epic and opens the spec writer with runner.sh fork
FORK_VOICE = 180     # the voice line reaches the transcript of the new spec writer
FORK_REPLY = 300     # the first reply of the spec writer reaches its transcript: its first turn starts at once
SPECS = 3600         # the spec writer writes the spec, the task file and the milestone, then go
RUNNER = 1200        # run/go.py opens the runner, which gets "RUN E1"
BUILD = 5400         # the runner builds the milestone through a builder, checks it and merges it
QUICK = 1200         # the lead sends a small remark to the runner, whose agent builds and commits it
APPROVE = 600        # after "perfect" the lead writes the decision of the quick item
AWAY = 3600          # an unattended run of two small changes, to its last message
NEWS = 900           # the runner writes the news of the done epic with lead/step.py done --news
TYPE_CONFIRM = 30    # a typed line reaches the transcript: a busy session queues it within seconds
POLL = 3             # one look at the files every 3 s: a news entry lives at least one turn of the lead
BUSY = "esc to interrupt"  # the footer of claude while a turn runs
IDLE_QUIET = 8       # a transcript unchanged this long after an end of turn: the session waits
SCREEN_LINES = 40    # the lines of each screen that a failed step prints (spec 32, module 1.6.2)
STEP_CALL = 60       # one terminal step (open, type, read): the orca command answers in seconds
# The questions claude asks before its input box, each with "No, exit" chosen and "Yes" second:
# a folder it does not trust yet, and the bypass mode of --dangerously-skip-permissions.
DIALOGS = ("Yes, I trust this folder", "Yes, I accept")
DOWN = "\x1b[B"     # the key Down as a terminal sends it
DIALOG_TRIES = 3     # one answer is enough; three cover a key that the redraw of the dialog lost
SEND_READY = "40"    # Orca: the seconds term_type tries again while a dialog of a new tab is open


USAGE = """usage: test_run.py <name> tmux|orca [--keep]
       test_run.py --skill <project>/.claude/skills/<name> --home <folder> tmux [--keep]
Example: python3 -I ~/.claude/skills/expedition-v2-3/scripts/dev/test_run.py expedition-v2-3 tmux
--skill: the skill folder of a fresh install in a git project; --home: the home folder of every
session and script of the run (its .claude is their config folder). Both or neither."""


def usage(code=2):
    print(USAGE, file=sys.stderr if code else sys.stdout)
    sys.exit(code)


def refuse(msg):
    print(f"error: {msg}; nothing opened", file=sys.stderr)
    sys.exit(2)


def limit(seconds):
    cap = os.environ.get("EXPEDITION_TEST_RUN_LIMIT", "")
    return min(seconds, int(cap)) if cap.isdigit() else seconds


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def processes():
    """{pid: (ppid, command)} of every process of this machine."""
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True).stdout
    procs = {}
    for row in out.splitlines():
        f = row.split(None, 2)
        if len(f) >= 2 and f[0].isdigit() and f[1].isdigit():
            procs[int(f[0])] = (int(f[1]), f[2] if len(f) > 2 else "")
    return procs


def descendants(procs, roots):
    children = {}
    for c, (pp, _) in procs.items():
        children.setdefault(pp, []).append(c)
    found, todo = set(), [r for r in roots if r in procs]
    while todo:
        p = todo.pop()
        if p not in found:
            found.add(p)
            todo.extend(children.get(p, []))
    return found


class Run:
    def __init__(self, name, tool, keep, skill=None, home_dir=None):
        self.name, self.tool, self.keep = name, tool, keep
        # A fresh install: the skill folder of a project, and a home folder of the run (D79).
        self.fresh = skill is not None
        self.home_dir = Path(home_dir).resolve() if self.fresh else Path.home()
        home = self.home_dir / ".claude"  # the config folder of the sessions of the run
        user = Path.home() / ".claude"
        self.copy = Path(skill).absolute() if self.fresh else home / "skills" / name
        self.scripts = self.copy / "scripts"
        self.copy_registry = home / f"{name}-runners.json"
        self.copy_state = home / f"{name}-runners"
        live = user / "skills" / BASE
        self.live_registry = Path(os.environ.get("EXPEDITION_TEST_LIVE_REGISTRY") or user / f"{BASE}-runners.json")
        self.live_state = Path(os.environ.get("EXPEDITION_TEST_LIVE_STATE") or user / f"{BASE}-runners")
        # A path of the live skill as a process or a transcript may write it: the link, its target,
        # and the old Orca copy. A fresh install has no skill under ~/.claude/skills/: a path there
        # (written with ~, or under the home folder of the run) is a fault of the skill too.
        self.live_paths = sorted({str(live) + "/", os.path.realpath(live) + "/", str(live) + "-orca/"})
        if self.fresh:
            self.live_paths = sorted(set(self.live_paths) | {f"~/.claude/skills/{name}/", f"$HOME/.claude/skills/{name}/",
                                                             str(home / "skills" / name) + "/"})
        self.projects = home / "projects"
        self.claude = os.environ.get("EXPEDITION_CLAUDE") or shutil.which("claude") or "claude"
        self.socket = f"{BASE}-test-run-{os.getpid()}"
        self.root = self.repo = self.rel = None
        self.since = "9"  # later than every "started": no entry is of the run before step 1
        self.lead_name = self.prefix = ""
        self.lead_handle = self.lead_pane = self.lead_pid = ""
        self.lead_uuid = str(uuid.uuid4())
        self.waited = ""
        self.answered = {}
        self.news = None
        self.offenders = {}
        self.server_started = False
        self.log_offset = 0
        self.live_before = None

    # --- environments ---

    def clean_env(self, orca=True):
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(SCRUB) and k not in ("TMUX", "TMUX_PANE")}
        if not orca:
            env = {k: v for k, v in env.items() if not k.startswith("ORCA_")}
        if self.fresh:
            env["HOME"] = str(self.home_dir)
            env["CLAUDE_CONFIG_DIR"] = str(self.home_dir / ".claude")
        return env

    def script_env(self):
        """The environment of a script of the copy: no variable of another session of the skill;
        in a tmux run, the server of the run and no Orca terminal."""
        if self.tool == "tmux":
            env = self.clean_env(orca=False)
            env["EXPEDITION_TMUX_SOCKET"] = self.socket
        else:
            env = self.clean_env()
        return env

    def copy_script(self, *args, cwd=None):
        rel = args[0]
        cmd = (["bash", str(self.scripts / rel)] if rel.endswith(".sh") else ["python3", "-I", str(self.scripts / rel)]) + list(args[1:])
        return subprocess.run(cmd, cwd=cwd or self.repo, env=self.script_env(), capture_output=True, text=True)

    # --- the steps of run/transport/ of the copy ---

    def term(self, step, *args):
        steps = self.scripts / "run" / "transport" / self.tool / "steps.sh"
        env = self.script_env()
        env["REGISTRY"] = str(self.copy_registry)  # the Orca steps read the pid of an entry there
        cmd = ["bash", "-c", 'set -uo pipefail; . "$1"; shift; "$@"', "test_run", str(steps), step, *args]
        try:
            return subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=STEP_CALL)
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess(cmd, 124, "", f"{step}: no answer in {STEP_CALL} s")

    def alive(self, handle):
        return bool(handle) and self.term("window_alive", handle).returncode == 0

    def screen(self, handle):
        r = self.term("term_screen", handle)
        return r.stdout if r.returncode == 0 else ""

    def mine(self, handle):
        """The handle is of the tool of the run."""
        return str(handle).startswith("term_") == (self.tool == "orca")

    # --- files ---

    def registry(self):
        d = read_json(self.copy_registry, {})
        return d if isinstance(d, dict) else {}

    def entry(self, name):
        e = self.registry().get(name)
        return e if isinstance(e, dict) else {}

    def run_entries(self):
        """The runner and fork entries of the copy that are of this run: release v9.9.x, a folder
        in the scratch folder, and started after the run started (the scratch folder has the same
        path in each run, and a tmux handle such as zzt:@3 comes again in each new server)."""
        return {n: e for n, e in self.registry().items()
                if n != "lead" and isinstance(e, dict) and e.get("release") == RELEASE
                and str(e.get("cwd", "")).startswith(str(self.root)) and str(e.get("started", "")) >= self.since}

    def run_entry(self, kind, role):
        """(name, entry) of the newest entry of the run of that kind whose name is <code>-9.9-<role>,
        or <code>-9.9-<role><n> when an earlier run of the copy took the name (run/name.py)."""
        found = [(e.get("started", ""), n, e) for n, e in self.run_entries().items()
                 if e.get("kind") == kind and re.fullmatch(re.escape(self.prefix + role) + r"\d*", n)]
        return max(found)[1:] if found else ("", {})

    def transcripts(self, uid):
        """The transcript of a session and those of its agents."""
        if not uid:
            return []
        found = list(self.projects.glob(f"*/{uid}.jsonl"))
        for d in self.projects.glob(f"*/{uid}"):
            found += list(d.rglob("*.jsonl"))
        return found

    def records(self, uid, start=0):
        files = self.projects.glob(f"*/{uid}.jsonl") if uid else []
        for f in files:
            with open(f, "rb") as fh:
                fh.seek(start)
                for line in fh:
                    try:
                        yield json.loads(line)
                    except ValueError:
                        continue
            return

    def size(self, uid):
        files = list(self.projects.glob(f"*/{uid}.jsonl"))
        return files[0].stat().st_size if files else -1

    @staticmethod
    def typed_text(r):
        """The text of a line a person typed: a user record with text, or a queued line."""
        if r.get("type") == "queue-operation":
            return str(r.get("content") or "")
        if r.get("type") != "user" or r.get("isMeta"):
            return ""
        c = (r.get("message") or {}).get("content")
        if isinstance(c, str):
            return c
        if isinstance(c, list):
            return " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
        return ""

    def idle(self, uid, handle):
        """The session waits for input: its transcript has not changed for IDLE_QUIET s, and its
        window does not show BUSY. The last record is no sign: /rename and the hooks write records
        after the end of a turn."""
        files = list(self.projects.glob(f"*/{uid}.jsonl"))
        if files and time.time() - files[0].stat().st_mtime < IDLE_QUIET:
            return False
        return BUSY not in self.screen(handle)

    # --- waiting ---

    def sample(self):
        """One look during a wait: the news of the release (a verb of the lead prints it and
        removes it), and each process of the run that runs a script of the live skill."""
        if self.rel is not None and self.news is None:
            for e in read_json(self.rel / "status" / "data" / "news.json", {}).get("entries") or []:
                lines = e.get("lines") if isinstance(e, dict) else None
                if lines and str(lines[0]).startswith("E1: done"):
                    self.news = lines
        procs = processes()
        for p in descendants(procs, self.run_roots(procs)):
            cmd = procs[p][1]
            if any(lp in cmd for lp in self.live_paths):
                self.offenders.setdefault(p, cmd)

    def run_roots(self, procs):
        if self.tool == "tmux":
            return [p for p, (_, cmd) in procs.items() if cmd.startswith("tmux") and f"-L {self.socket}" in cmd]
        roots = [self.lead_pid] + [e.get("orca_pid") for e in self.run_entries().values()]
        return [int(p) for p in roots if str(p or "").isdigit()]

    def wait(self, what, seconds, cond):
        end = time.time() + limit(seconds)
        while True:
            self.sample()
            r = cond()
            if r:
                return r
            if time.time() >= end:
                self.waited = f"{what} (time limit {limit(seconds)} s)"
                return None
            time.sleep(POLL)

    def wait_box(self, handle, seconds):
        """The window shows the input box of claude (two rule lines or more, as runner.sh
        box_shown). The new folder of the project is one that claude does not trust yet: it asks
        first, with "No, exit" chosen; the key Down (typed as its escape sequence, through
        term_type, which adds the Enter) takes the second answer, "Yes, I trust this folder"."""
        def ready():
            text = self.screen(handle)
            if any(q in text for q in DIALOGS):
                if self.tool == "tmux" and self.answered.get(handle, 0) < DIALOG_TRIES:
                    self.answered[handle] = self.answered.get(handle, 0) + 1
                    self.term("term_type", handle, DOWN, SEND_READY)
                return False
            return sum(1 for ln in text.splitlines() if ln.strip().startswith("─")) >= 2
        return self.wait(f"the input box in {handle}", seconds, ready)

    def type_line(self, text, key):
        """Type a line into the lead and check that its transcript has it (once more when not)."""
        for _ in range(2):
            if not self.wait_box(self.lead_pane, LEAD_READY):
                return False
            start = max(self.size(self.lead_uuid), 0)
            r = self.term("term_type", self.lead_pane, text, SEND_READY)
            if r.returncode != 0 or r.stdout.strip():
                self.waited = f"the typing of {text!r}: {(r.stdout + r.stderr).strip()}"
                return False
            if self.size(self.lead_uuid) < 0:
                return True  # a stub keeps no transcript
            if self.wait(f"{key!r} in the transcript of the lead", TYPE_CONFIRM,
                         lambda: any(key in self.typed_text(x) for x in self.records(self.lead_uuid, start))):
                return True
        return False

    # --- the steps ---

    def step_project(self):
        self.since = time.strftime("%Y-%m-%dT%H:%M:%S")  # the form of "started" in the registry
        git = lambda *a: subprocess.run(["git", "-C", str(self.repo), *a], capture_output=True, text=True, check=True)
        if self.fresh:
            # The project of the install: <project>/.claude/skills/<name>. It stays after the run.
            self.repo = self.copy.parents[2]
            self.root = self.repo.parent
            born = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "-q", "--verify", "HEAD"],
                                  capture_output=True).returncode == 0
            git(*(("checkout", "-q", "-B", "master") if born else ("symbolic-ref", "HEAD", "refs/heads/master")))
        else:
            self.root = ROOT
            if self.root.exists():
                shutil.rmtree(self.root)  # the scratch folder of an earlier run; its windows are closed
            self.root.mkdir(parents=True)
            self.repo = self.root / FOLDER
            self.repo.mkdir()
            git("init", "-q", "-b", "master")
        git("config", "user.name", "test run")
        git("config", "user.email", "test-run@localhost")
        if not (self.repo / "hello.txt").is_file():
            (self.repo / "hello.txt").write_text("hello\n", encoding="utf-8")
        r = self.copy_script("plan/new_release.py", RELEASE, "--owner", OWNER, "--root", str(self.repo))
        if r.returncode:
            self.waited = f"plan/new_release.py: {(r.stdout + r.stderr).strip()}"
            return False, ""
        self.rel = self.repo / ".ai" / "plans" / RELEASE / OWNER
        (self.rel / "process.md").write_text(self.process_text(), encoding="utf-8")
        git("add", ".")
        git("commit", "-q", "-m", "test project")
        r = self.copy_script("status/report.py", RELEASE)
        if r.returncode:
            self.waited = f"status/report.py exit 0: {(r.stdout + r.stderr).strip()[-2000:]}"
            return False, ""
        return True, str(self.repo)

    def process_text(self):
        wt = self.root / f"{FOLDER}.worktrees"
        stamp = time.strftime("%Y-%m-%d %H:%M")
        return f"""---
updated: {stamp}
---
# Process, {RELEASE}

A test release that scripts/dev/test_run.py of the skill runs: the script types the owner's words.

## P1 Folders and branches

- The project is the git repository `{self.repo}`, and every session starts in it.
- The plans are in `.ai/plans/` of that repository and are committed with the project.
- `master` is the one branch. The repository has no remote: nothing is pushed.

## P2 Worktrees

- A milestone is built in its own worktree `{wt}/<slug>`, on a branch `test/<slug>` created from `master`.
- The worktree and its branch are removed right after the merge.

## P3 Merge

- A milestone merges into `master` when its checks pass, with `git merge --no-ff -m "merge: <milestone> (<spec>)"`, in `{self.repo}`.
- No pull request, no push.

## P4 Checks and review

- The checks of a milestone are the Verification of its task files. No review agent and no owner look: a milestone merges when its checks pass.
- A milestone is built by one agent.

## P5 Models

- The runner and the spec writer run on `{MODEL}`: `run/runner.sh start` and `run/runner.sh fork` are called with `--model {MODEL}`.
"""

    def step_lead(self):
        env = self.clean_env(orca=False)  # the folder of --cwd gives the code, not a calling pane
        r = subprocess.run(["python3", "-I", str(self.scripts / "run/name.py"), RELEASE, "lead", "--cwd", str(self.repo)],
                           cwd=self.repo, env=env, capture_output=True, text=True)
        self.lead_name = r.stdout.strip()
        if r.returncode or not self.lead_name.endswith("-L"):
            self.waited = f"the default name of the lead from run/name.py: {(r.stdout + r.stderr).strip()}"
            return False, ""
        self.prefix = self.lead_name[:-1]
        # The lead entry of an earlier run stays: run/name.py --apply gives the new lead session
        # the next number (-L2 after -L), and takes no name from an entry of another session (Q77).
        old = self.lead_entry()
        old = old if old.get("session") and old.get("session") != self.lead_uuid else {}
        if self.tool == "orca" and not self.trusted(self.repo):
            print(f"  note: claude does not trust {self.repo} yet: answer 'Yes, I trust this folder' in the tab "
                  f"{self.lead_name}, or run the tmux part first", flush=True)
        settings = json.dumps({"env": {"ENABLE_TOOL_SEARCH": "true"}})  # docs/architecture.md: the short tool list
        launcher = self.launcher("lead.sh", self.repo, "--session-id", self.lead_uuid, "--settings", settings,
                                 env={FORK_MODEL_VAR: MODEL})  # the spec writer that the lead starts is on MODEL (D68)
        r = self.term("term_open", self.lead_name, str(self.repo), f"/bin/bash {shlex.quote(str(launcher))}", "started")
        if r.returncode or not r.stdout.strip():
            self.waited = f"a window for the lead: {(r.stdout + r.stderr).strip()}"
            return False, ""
        self.lead_handle, self.lead_pane, self.lead_pid = (r.stdout.rstrip("\n").split("\x1f") + ["", ""])[:3]
        if not self.type_line(f"/{self.name} discuss {RELEASE}", f"discuss {RELEASE}"):
            return False, ""

        def recorded():
            e = self.lead_entry()
            # The session id too: a tmux handle such as zzt:@1 comes again in each new server, so
            # the lead entry of an earlier run can have the same handle. A new session takes a
            # name of its own: not the name of the entry of an earlier run.
            name = str(e.get("name", ""))
            return e if (e.get("tmux") == self.lead_handle and e.get("session") == self.lead_uuid
                         and re.fullmatch(re.escape(self.prefix) + r"L\d*", name)
                         and name != old.get("name")) else None
        e = self.wait(f"the lead entry {self.prefix}L<n> of session {self.lead_uuid} with the window {self.lead_handle} in {self.copy_registry}"
                      + (f", not named {old.get('name')} (the entry of an earlier run)" if old else ""),
                      LEAD_TURN, recorded)
        if not e:
            return False, ""
        self.lead_name = e["name"]
        titled = lambda: self.size(self.lead_uuid) < 0 or any(r.get("customTitle") == e["name"] for r in self.records(self.lead_uuid))
        if not self.wait(f"the name {e['name']} in the transcript of the lead: the typed /rename was lost", TYPE_CONFIRM, titled):
            return False, ""
        return True, (f"lead {self.lead_name} in {self.lead_handle}, session {self.lead_uuid}"
                      + (f"; the lead entry of an earlier run: {old.get('name')} (session {old.get('session')})" if old else ""))

    def lead_entry(self):
        """The lead entry of v9.9.x in the registry of the copy (its entry under "releases", else
        the top-level fields of key "lead", the old form), or {}."""
        lead = self.registry().get("lead")
        lead = lead if isinstance(lead, dict) else {}
        rels = lead.get("releases") if isinstance(lead.get("releases"), dict) else {}
        e = rels.get(RELEASE) if isinstance(rels.get(RELEASE), dict) else (lead if lead.get("name") and not rels else {})
        return e

    def launcher(self, file, folder, *args, env=None):
        """A script in the scratch folder that starts claude in <folder>: no variable of another
        session of the skill reaches it; then the variables of <env>, set by the run, are exported."""
        path = self.root / file
        cmd = " ".join(shlex.quote(a) for a in (self.claude, "--model", MODEL, "--dangerously-skip-permissions", *args))
        exports = "".join(f"export {k}={shlex.quote(v)}\n" for k, v in (env or {}).items())
        path.write_text(
            "#!/bin/bash\n"
            "# A session of a test run: no variable of another session of the skill reaches it.\n"
            "for v in $(compgen -e); do case \"$v\" in EXPEDITION_*|NUDGE_*) unset \"$v\" ;; esac; done\n"
            f"{exports}"
            f"cd {shlex.quote(str(folder))} || exit 1\n"
            f"exec {cmd}\n", encoding="utf-8")
        return path

    @staticmethod
    def trusted(folder):
        """claude trusts the folder: it has hasTrustDialogAccepted in ~/.claude.json (read only)."""
        projects = read_json(Path.home() / ".claude.json", {}).get("projects") or {}
        return bool((projects.get(str(folder)) or {}).get("hasTrustDialogAccepted"))

    def lead_waits(self):
        return self.idle(self.lead_uuid, self.lead_pane)

    def step_item(self):
        if not self.wait("the end of the first turn of the lead", LEAD_TURN, self.lead_waits):
            return False, ""
        if not self.type_line(REMARK, "second line"):
            return False, ""
        items = lambda: sorted((self.rel / "queue").glob("Q*.md"))
        if not self.wait(f"an item file in {self.rel / 'queue'}, and the lead waiting", ITEM,
                         lambda: items() and self.lead_waits()):
            return False, ""
        # A fresh install types the words of the README, steps 4 and 5: the letter A of the Say:
        # block (record it), then "compose delegate" once the lead waits again. A test copy: iterate.
        if not self.type_line("A" if self.fresh else "iterate", "A" if self.fresh else "iterate"):
            return False, ""
        decided = lambda: [f for f in (self.rel / "decisions").glob("D*.md")
                           if re.search(r"^decider:\s*you\s*$", f.read_text(encoding="utf-8"), re.M)]
        found = self.wait(f"a decision file with 'decider: you' in {self.rel / 'decisions'}", DECISION, decided)
        if not found:
            return False, ""
        if self.fresh:
            if not self.wait("the end of the turn of the lead after A", DECISION, self.lead_waits):
                return False, ""
            if not self.type_line("compose delegate", "compose delegate"):
                return False, ""
        return True, f"{len(items())} item file, {len(found)} decision file: {', '.join(f.name for f in items() + found)}"

    def step_fork(self):
        def live():
            name, e = self.run_entry("fork", "E1")
            if e.get("state") != "stopped" and e.get("tmux") and self.mine(e["tmux"]) and self.alive(e["tmux"]):
                return e
            return None
        e = self.wait(f"the fork entry {self.prefix}E1 with a live window of {self.tool}", FORK, live)
        if not e:
            return False, ""
        name = self.run_entry("fork", "E1")[0]

        def first_typed():
            # A spec writer is a fork of the lead session: its transcript starts with the records of
            # the lead, under the same uuids. Its own first typed line is the first one after them.
            copied = {r.get("uuid") for r in self.records(e.get("parent") or self.lead_uuid)} - {None}
            for r in self.records(e.get("uuid")):
                t = self.typed_text(r)
                if t and r.get("uuid") not in copied:
                    return t
            return None
        first = self.wait(f"the first typed line of {name}", FORK_VOICE, first_typed)
        if not first or VOICE not in first:
            self.waited = f"the voice line {VOICE} as the first typed line of {name}; it is {first!r}"
            return False, ""

        def own_models():
            # The models of the replies of the spec writer itself: the records copied from the lead
            # are left out, and "<synthetic>" (a line that claude writes, not a model) too.
            copied = {r.get("uuid") for r in self.records(e.get("parent") or self.lead_uuid)} - {None}
            found = []
            for r in self.records(e.get("uuid")):
                m = (r.get("message") or {}).get("model") if r.get("type") == "assistant" else None
                if m and m != "<synthetic>" and r.get("uuid") not in copied and m not in found:
                    found.append(m)
            return found or None
        models = self.wait(f"a reply of {name} in its transcript", FORK_REPLY, own_models)
        if not models:
            return False, ""
        other = [m for m in models if MODEL not in m]
        if other:
            self.waited = (f"the spec writer {name} on the model {MODEL}; its transcript has the model "
                           f"{', '.join(models)} (run/runner.sh fork reads {FORK_MODEL_VAR})")
            return False, ""
        return True, f"spec writer {name} in {e['tmux']}, session {e.get('uuid')}, model {', '.join(models)}"

    def step_specs(self):
        name = self.run_entry("fork", "E1")[0]

        def done():
            tasks = list((self.rel / "plan" / "specs").glob("*/tasks/*.md"))
            epic = self.rel / "plan" / "epics" / "E1.md"
            owned = epic.is_file() and "Ownership" in epic.read_text(encoding="utf-8")
            e = self.entry(name)
            closed = e.get("state") == "stopped" and not self.alive(e.get("tmux", ""))
            return tasks if tasks and owned and closed else None
        tasks = self.wait(f"a task file under plan/specs/, the Ownership table in E1.md, and {name} stopped with "
                          "its window closed", SPECS, done)
        if not tasks:
            return False, ""
        return True, ", ".join(str(t.relative_to(self.rel)) for t in tasks)

    def step_runner(self):
        def live():
            e = self.run_entry("runner", "R")[1]
            if (e.get("state") != "stopped" and e.get("tmux") and self.mine(e["tmux"]) and self.alive(e["tmux"])
                    and any("RUN E1" in json.dumps(r) for r in self.records(e.get("uuid")))):
                return e
            return None
        e = self.wait(f"the runner entry {self.prefix}R with a live window and RUN E1 in its transcript", RUNNER, live)
        if not e:
            return False, ""
        name = self.run_entry("runner", "R")[0]
        return True, f"runner {name} in {e['tmux']}, session {e.get('uuid')}"

    def step_build(self):
        def git(*a):
            return subprocess.run(["git", "-C", str(self.repo), *a], capture_output=True, text=True).stdout

        def done():
            st = read_json(self.rel / "status" / "data" / "status.json", {})
            ms = [m for m in st.get("milestones") or [] if m.get("epic") == "E1"]
            merges = git("log", "--merges", "--format=%h %s", "master").splitlines()
            second = "second" in git("show", "master:hello.txt").split()
            return (ms, merges) if ms and all(m.get("status") == "done" for m in ms) and merges and second else None
        r = self.wait("every milestone of E1 done in status.json, a merge commit on master, and the line second "
                      "in hello.txt on master", BUILD, done)
        if not r:
            return False, ""
        ms, merges = r
        return True, f"{', '.join(m['id'] for m in ms)} done; merge {merges[0]}"

    def step_news(self):
        if not self.wait("an entry 'E1: done' in status/data/news.json", NEWS, lambda: self.news):
            return False, ""
        if not self.fresh:
            return True, str(self.news[0])
        # README step 7: "progress" typed into the lead; its reply names the epic E1.
        if not self.wait("the lead waiting before progress", LEAD_TURN, self.lead_waits):
            return False, ""
        start = max(self.size(self.lead_uuid), 0)
        if not self.type_line("progress", "progress"):
            return False, ""

        def reply():
            if not self.lead_waits():
                return None
            for r in self.records(self.lead_uuid, start):
                c = (r.get("message") or {}).get("content") if r.get("type") == "assistant" else None
                for part in c if isinstance(c, list) else []:
                    t = part.get("text", "") if isinstance(part, dict) and part.get("type") == "text" else ""
                    if re.search(r"\bE1\b", t):
                        return t
            return None
        text = self.wait("a reply of the lead to progress that names E1", LEAD_TURN, reply)
        if not text:
            return False, ""
        return True, f"{self.news[0]}; progress: {' '.join(text.split())[:300]}"

    def quick_items(self):
        return read_json(self.rel / "run" / "quick.json", {}).get("items") or []

    def on_master(self, item, file, word):
        """The commit of a quick item is on master, and the file there has the word."""
        def git(*a):
            return subprocess.run(["git", "-C", str(self.repo), *a], capture_output=True, text=True)
        return (bool(item.get("commit")) and git("merge-base", "--is-ancestor", item["commit"], "master").returncode == 0
                and word in git("show", f"master:{file}").stdout.split())

    def records_of_work(self):
        """The names of every item file, decision file and spec folder of the release."""
        return {f.name for g in ("queue/Q*.md", "decisions/D*.md", "plan/specs/*") for f in self.rel.glob(g)}

    def step_quick(self):
        if not self.wait("the lead waiting before the small remark", LEAD_TURN, self.lead_waits):
            return False, ""
        before, t0 = self.records_of_work(), time.time()
        if not self.type_line(QUICK_REMARK, "third line"):
            return False, ""
        ready = lambda: [i for i in self.quick_items()
                         if i.get("status") == "ready" and self.on_master(i, "hello.txt", "third")]
        found = self.wait("a quick item that is ready, its commit on master with the line third", QUICK, ready)
        if not found:
            return False, ""
        took, new = int(time.time() - t0), self.records_of_work() - before
        if new:
            self.waited = f"no new record before the owner approved the quick item, but found {', '.join(sorted(new))}"
            return False, ""
        if not self.wait("the lead waiting after the quick item", LEAD_TURN, self.lead_waits):
            return False, ""
        if not self.type_line("perfect", "perfect"):
            return False, ""
        kid = found[0]["id"]
        done = self.wait(f"{kid} approved, with a decision", APPROVE, lambda: [
            i for i in self.quick_items() if i["id"] == kid and i.get("status") == "approved" and i.get("decision")])
        if not done:
            return False, ""
        new = self.records_of_work() - before
        if len(new) != 1:
            self.waited = f"one new decision file and no other record, but found {', '.join(sorted(new)) or 'none'}"
            return False, ""
        return True, f"{kid} on master {took} s after the remark; {new.pop()}"

    def step_unattended(self):
        if not self.wait("the lead waiting before the unattended run", LEAD_TURN, self.lead_waits):
            return False, ""
        seen = {i["id"] for i in self.quick_items()}
        if not self.type_line(UNATTENDED, "unattended"):
            return False, ""
        path = self.rel / "run" / "unattended.md"

        def over():
            if not path.is_file() or not re.search(r"^ended:[ \t]*\S", path.read_text(encoding="utf-8"), re.M):
                return None
            new = [i for i in self.quick_items() if i["id"] not in seen]
            both = all(any(self.on_master(i, f, w) for i in new) for f, w in (("b.txt", "bee"), ("c.txt", "sea")))
            return new if both and all(i.get("status") == "approved" for i in new) else None
        new = self.wait("run/unattended.md ended, b.txt and c.txt on master, each quick item approved", AWAY, over)
        if not new:
            return False, ""
        return True, f"{', '.join(i['id'] for i in new)} approved with no word of the owner"

    def step_watcher(self):
        own = str(self.scripts / "run" / "nudge-watch.sh")
        pid = (self.copy_state / "nudge-watch.pid").read_text().strip() if (self.copy_state / "nudge-watch.pid").is_file() else ""
        cmd = processes().get(int(pid), (0, ""))[1] if pid.isdigit() else ""
        # A skill folder that is a link (a project install: .claude/skills/<name> links to
        # .agents/skills/<name>) runs the watcher by either path.
        if own not in cmd and os.path.realpath(own) not in cmd:
            self.waited = f"a live {own} named by {self.copy_state / 'nudge-watch.pid'} (pid {pid or 'none'}: {cmd or 'no process'})"
            return False, ""
        log = self.copy_state / "nudge-watch.log"
        text = ""
        if log.is_file():
            with open(log, "rb") as fh:
                fh.seek(self.log_offset)
                text = fh.read().decode("utf-8", "replace")
        errors = [ln for ln in text.splitlines() if "error" in ln.lower()]
        if errors:
            self.waited = f"no error line in {log}; found: {errors[:5]}"
            return False, ""
        return True, f"pid {pid}"

    def live_snapshot(self):
        reg = read_json(self.live_registry, {})
        reg = reg if isinstance(reg, dict) else {}
        files = sorted(p.name for p in self.live_state.iterdir()) if self.live_state.is_dir() else []
        pid = (self.live_state / "nudge-watch.pid").read_text().strip() if (self.live_state / "nudge-watch.pid").is_file() else ""
        names = read_json(self.live_state / "lead-names.json", {})
        return {"registry": reg, "files": files, "pid": pid,
                "lead_names": sorted(names) if isinstance(names, dict) else []}

    def step_apart(self):
        before, after = self.live_before or self.live_snapshot(), self.live_snapshot()
        found = []
        for n, e in after["registry"].items():
            if not isinstance(e, dict):
                continue
            if n == "lead":
                rels = set(e.get("releases") or {}) - set((before["registry"].get("lead") or {}).get("releases") or {})
                found += [f"registry lead entry of {r}" for r in rels if r == RELEASE]
                continue
            new = n not in before["registry"]
            if (self.root and str(e.get("cwd", "")).startswith(str(self.root))) or (
                    new and (e.get("release") == RELEASE or (self.prefix and n.startswith(self.prefix)))):
                found.append(f"registry entry {n}")
        for f in sorted(set(after["files"]) - set(before["files"])):
            if self.prefix and self.prefix in f:
                found.append(f"state file {f}")
        if RELEASE in set(after["lead_names"]) - set(before["lead_names"]):
            found.append(f"lead-names.json entry {RELEASE}")
        if after["pid"] != before["pid"]:
            found.append(f"live note watcher pid {before['pid'] or 'none'} is now {after['pid'] or 'none'}")
        found += [f"process {p}: {c[:200]}" for p, c in sorted(self.offenders.items())]
        uids = [self.lead_uuid] + [e.get("uuid") for e in self.run_entries().values()]
        for uid in uids:
            for f in self.transcripts(uid):
                for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                    hit = next((lp for lp in self.live_paths if lp in line), None)
                    if hit:
                        found.append(f"transcript {f} line {i} names {hit}")
                        break
        if found:
            self.waited = f"nothing of the run in {self.live_registry} and {self.live_state}; found: " + "; ".join(found)
            return False, ""
        return True, f"live registry {len(after['registry'])} entries, watcher pid {after['pid'] or 'none'}"

    def handles(self):
        """Every window of the run: the lead, and each runner and fork entry of the run."""
        hs = [("lead " + self.lead_name, self.lead_handle)] if self.lead_handle else []
        return hs + [(n, e.get("tmux")) for n, e in self.run_entries().items() if e.get("tmux")]

    def step_end(self):
        notes = []
        for n, e in self.run_entries().items():
            if e.get("state") != "stopped":
                r = self.copy_script("run/runner.sh", "stop", n)
                notes.append(" ".join((r.stdout + r.stderr).split()))
        if self.lead_handle and self.alive(self.lead_handle):
            self.term("term_close", self.lead_handle)
        others = [n for n, e in self.registry().items()
                  if n != "lead" and isinstance(e, dict) and e.get("state") != "stopped" and n not in self.run_entries()]
        if not others:
            self.copy_script("run/runner.sh", "watch", "stop")  # the note watcher of the copy, which only the run used
        self.end_server()
        left = [f"{n} ({h})" for n, h in self.handles() if self.alive(h)]
        open_entries = [n for n, e in self.run_entries().items() if e.get("state") != "stopped"]
        if left or open_entries:
            self.waited = f"no window of the run alive and no entry of it not stopped; alive: {left}, not stopped: {open_entries}"
            return False, ""
        return True, "; ".join(x for x in notes if x)

    def start_server(self):
        env = self.clean_env(orca=False)
        r = subprocess.run(["tmux", "-L", self.socket, "-f", "/dev/null", "new-session", "-d", "-s", FOLDER,
                            "-x", "200", "-y", "50", "-c", str(self.repo)], env=env, capture_output=True, text=True)
        if r.returncode:
            self.waited = f"a tmux server of the run: {r.stderr.strip()}"
            return False
        self.server_started = True
        return True

    def end_server(self):
        if self.server_started:
            subprocess.run(["tmux", "-L", self.socket, "kill-server"], capture_output=True, text=True)
            self.server_started = False

    def report_failure(self):
        print(f"  waited for: {self.waited}")
        for n, h in self.handles():
            if self.alive(h):
                lines = self.screen(h).rstrip("\n").splitlines()[-SCREEN_LINES:]
                print(f"  screen of {n} ({h}), last {SCREEN_LINES} lines:")
                for ln in lines:
                    print(f"    {ln}")
            else:
                print(f"  screen of {n} ({h}): the window is closed")
        print(f"  scratch folder: {self.root}")

    def keep_line(self):
        cmds = []
        pre = "env -u EXPEDITION_RUNNER -u EXPEDITION_RUNNER_SH -u EXPEDITION_REGISTRY -u EXPEDITION_STATE_DIR"
        if self.fresh:  # the registry and the state folder of the run are in its home folder
            pre += (f" HOME={shlex.quote(str(self.home_dir))}"
                    f" CLAUDE_CONFIG_DIR={shlex.quote(str(self.home_dir / '.claude'))}")
        if self.tool == "tmux":
            pre += f" EXPEDITION_TMUX_SOCKET={self.socket}"
        for n, e in self.run_entries().items():
            if e.get("state") != "stopped":
                cmds.append(f"{pre} bash {shlex.quote(str(self.scripts / 'run/runner.sh'))} stop {shlex.quote(n)}")
        if self.tool == "tmux":
            cmds.append(f"tmux -L {self.socket} kill-server")
        elif self.lead_handle:
            cmds.append(f"python3 -I {shlex.quote(str(self.scripts / 'run/transport/orca/orca_term.py'))} close {self.lead_handle}")
        if not self.fresh:  # a fresh install: the caller made the project and the home folder
            cmds.append(f"rm -rf {shlex.quote(str(self.root))}")
        return "kept; to end it: " + " ; ".join(cmds)

    def main(self):
        steps = [(1, "project", self.step_project), (2, "lead", self.step_lead), (3, "item", self.step_item),
                 (4, "spec writer", self.step_fork), (5, "specs and go", self.step_specs), (6, "runner", self.step_runner),
                 (7, "build and merge", self.step_build), (8, "news", self.step_news),
                 (9, "quick item", self.step_quick), (10, "unattended", self.step_unattended)]
        failed = None
        try:
            for n, what, fn in steps:
                if failed:
                    print(f"step {n} {what}: skip", flush=True)
                    continue
                if n == 2:
                    self.live_before = self.live_snapshot()
                    log = self.copy_state / "nudge-watch.log"
                    self.log_offset = log.stat().st_size if log.is_file() else 0
                    if self.tool == "tmux" and not self.start_server():
                        failed = n
                        print(f"step {n} {what}: fail (0 s)")
                        self.report_failure()
                        continue
                failed = self.first(failed, self.run_step(n, what, fn))
            failed = self.first(failed, self.run_step(11, "note watcher", self.step_watcher))
            failed = self.first(failed, self.run_step(12, "apart", self.step_apart))
        finally:
            if self.keep:
                print("step 13 end: skip (--keep)")
            else:
                failed = self.first(failed, self.run_step(13, "end", self.step_end))
        if failed is None and self.root and not self.keep and not self.fresh:
            shutil.rmtree(self.root, ignore_errors=True)
        print(f"test run {self.tool}: " + ("passed" if failed is None else f"failed at step {failed}"))
        if self.keep:
            print(self.keep_line())
        return 0 if failed is None else 1

    @staticmethod
    def first(failed, step):
        """The first step that failed: the result line names it, not a later one."""
        return failed or step

    def run_step(self, n, what, fn):
        """Run one step, print its line; the number of the step when it failed, else None."""
        t0 = time.time()
        self.waited = ""
        try:
            ok, detail = fn()
        except Exception as e:  # a step that breaks is a failed step with its reason, not a stack trace
            ok, detail = False, ""
            self.waited = self.waited or f"{type(e).__name__}: {e}"
        print(f"step {n} {what}: {'pass' if ok else 'fail'} ({int(time.time() - t0)} s)" + (f": {detail}" if ok and detail else ""),
              flush=True)
        if not ok:
            self.report_failure()
            return n
        return None


def main(argv):
    if "--help" in argv or "-h" in argv:
        usage(0)
    opts, args, it = {}, [], iter(argv)
    for a in it:
        if a in ("--skill", "--home"):
            opts[a] = next(it, "")
        elif a != "--keep":
            args.append(a)
    if "--skill" in opts or "--home" in opts:
        return main_fresh(opts, args, "--keep" in argv)
    if len(args) != 2 or args[1] not in TOOLS or any(a.startswith("-") for a in args):
        usage()
    name, tool = args
    copy = Path.home() / ".claude" / "skills" / name
    if name == BASE or not (copy / MARK).is_file():
        refuse(f"{copy} is not a test copy (no {MARK}). Install one first: "
               f"python3 -I <worktree>/skills/{BASE}/scripts/dev/test_skill.py install {name}")
    if tool == "tmux" and not shutil.which("tmux"):
        refuse("the tmux command is not in PATH. Install tmux, or run the orca part in a terminal of the Orca app")
    if tool == "orca" and not os.environ.get("ORCA_TERMINAL_HANDLE"):
        refuse("this shell is not in a terminal of the Orca app (no ORCA_TERMINAL_HANDLE). Run it in an Orca terminal")
    if tool == "orca" and not shutil.which("orca"):
        refuse("the orca command is not in PATH. Turn on the orca command of the Orca app, then run this again")
    reg = read_json(Path.home() / ".claude" / f"{name}-runners.json", {})
    kept = [n for n, e in (reg.items() if isinstance(reg, dict) else [])
            if n != "lead" and isinstance(e, dict) and e.get("release") == RELEASE and e.get("state") != "stopped"]
    if kept:
        refuse(f"the registry of {name} holds entries of {RELEASE} that are not stopped: {', '.join(kept)} "
               f"(a run kept with --keep). End it with the line that run printed, or "
               f"bash ~/.claude/skills/{name}/scripts/run/runner.sh stop <entry>")
    return Run(name, tool, "--keep" in argv).main()


def main_fresh(opts, args, keep):
    """A run on the skill folder of a fresh install in a project, with a home folder of its own."""
    if not opts.get("--skill") or not opts.get("--home") or args != ["tmux"]:
        usage()
    skill, home = Path(opts["--skill"]).absolute(), Path(opts["--home"]).absolute()
    name = skill.name
    if not (skill / "SKILL.md").is_file():
        refuse(f"{skill} is not a skill folder (no SKILL.md). Give the folder that npx skills add made: "
               f"<project>/.claude/skills/{BASE}")
    if not home.is_dir():
        refuse(f"the home folder {home} does not exist. Make an empty folder for the run, then run this again")
    project = skill.parents[2]
    if subprocess.run(["git", "-C", str(project), "rev-parse", "--git-dir"], capture_output=True).returncode:
        refuse(f"{project} is not a git repository. Run git init there, then the install, then this again")
    if (project / ".ai" / "plans" / RELEASE).exists():
        refuse(f"{project} has the release {RELEASE} already (an earlier run). Use a new project")
    if not shutil.which("tmux"):
        refuse("the tmux command is not in PATH. Install tmux")
    reg = read_json(home / ".claude" / f"{name}-runners.json", {})
    kept = [n for n, e in (reg.items() if isinstance(reg, dict) else [])
            if n != "lead" and isinstance(e, dict) and e.get("release") == RELEASE and e.get("state") != "stopped"]
    if kept:
        refuse(f"the registry of the run in {home} holds entries of {RELEASE} that are not stopped: {', '.join(kept)}. "
               f"Use a new home folder")
    return Run(name, "tmux", keep, skill=skill, home_dir=home).main()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
