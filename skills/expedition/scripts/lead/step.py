#!/usr/bin/env python3
"""One command for each step of the lead (D49): post an item, record a decision, compose an epic,
the go of an epic, the report of a done epic, the handoff and the start of a lead, the news (D51). The lead gives the judged parts one time, as flags
and on stdin; the verb runs the small scripts of today in their fixed order, as subprocesses (the
way run/go.py runs its steps), so every check and every refusal of those scripts holds.

Usage: python3 -I lead/step.py <release> post [Q<n> | --title "<title>" [--bullet "<remark>"]]
           [--fact "<text>"]... [--new] [--text] [--full] < the two sections
       python3 -I lead/step.py <release> post Q<n> [--fact "<text>"]... [--new] [--text] [--full]   (after an edit)
       python3 -I lead/step.py <release> record Q<n> --decider you|lead [--option <n>]
           [--title "<title>"] [--fact "<text>"]... [--files "a, b"] [--new-round] [--close | --backlog]
           [--compose [--go] --from <lead>] [--new] [--text] [--full] < the body
       python3 -I lead/step.py <release> compose <D ids> [--epic E<n>] [--go] --from <lead>
           [--note "<text>"] [--new] [--full]
       python3 -I lead/step.py <release> go E<n> --from <lead> [--new] [--text] [--full]
       python3 -I lead/step.py <release> done E<n> [--blocked | --news] [--text] [--full]
       python3 -I lead/step.py <release> handoff [--roll] [--fact "Q<n>: <text>"]... < the block of the lead
       python3 -I lead/step.py <release> start [--handoff <path>] [--from <lead>]
       python3 -I lead/step.py <release> news [--add "<text>"]...
       Every verb also takes [--owner X] [--root PATH].

post: files the item with queue/item.py Q when --title is given (post Q<n> stores an item that
exists); queue/item.py --fact for each --fact; writes "## Details" and "## Options:" from stdin
into the item file (stdin holds the item as posted in chat, from the line "## Details" to the end
of the last option; a "Say:" block after it is left out); status/status.py render;
status/waits.py --skip Q<n>. The two sections of the file are replaced; the front matter, the
title and "## Notes" stay as they are. Stdin without one of the two headings writes nothing.
post Q<n> with nothing on stdin (D53): the lead changed the two sections of the item file with its
edit tool, so the verb writes no section and runs the other steps (--fact, render, waits). Refused,
writing nothing, when the file has no "## Details" or no "## Options:" section: the item goes on
stdin. The verb keeps no copy of a post and prints no diff: the lead writes the diff in chat from
its edit. --text prints the heading line "# Q<n>. <title>" and the two sections of the file after
the path (the owner's word restate). Prints the Q id and the path of the item file on one line, the item with
--text, the roll over line when it is due, the Waits for you list.

record: queue/item.py --fact for each --fact; queue/item.py D "<title>" --source Q<n> with the
option, the decider and --new-round when given (the first decision of a triage); writes the body of
the decision file; epics/overlap.py D<m> --files with --files; decisions/close.py with --close or
--backlog; status/status.py render; the steps of compose with --compose; epics/overlap.py;
queue/next.py; status/waits.py --skip <the next item>; the roll over line (below); with --decider you
the checkpoint (D74): status/sync.py --checkpoint owner -m "docs(plan): <release> D<n> recorded", one
commit of the release folder, the last write of the call (after --close, --backlog and --compose,
so their files are in it), made also while a milestone runs. With --decider lead no commit: the next
checkpoint takes the files. A commit that git refuses does not undo the record: the two stop lines
name the failure and the rest to run, status/sync.py <release> --checkpoint owner; the verb still
prints its other lines and ends with exit 1. With --option and nothing on stdin the body
is the bullets of that option, word for word, and the title is the title of the option without
"Recommended:"; a body on stdin and --title replace them. Refused before anything is written:
--compose with --close or --backlog, and an item whose "decision:" already is a decision of the
same title (a second run after a stop); a second decision of an item takes another --title.
--decider takes you or lead only: queue/item.py D --source refuses agent. Prints the D id and the
path of the decision file on one line, the blocks of epics/overlap.py, the Next line, the roll
over line when it is due, with --decider you the line "checkpoint: <n> file(s), <short sha>"
("checkpoint: nothing to commit" when the release folder has no change), the Waits for you list.

The roll over line (D51, D72), from post, record, compose, go, done (not with --news) and start,
directly before the Waits for you list (record --decider you: directly before the checkpoint line,
which comes directly before the Waits for you list): the session of the lead is the id in
CLAUDE_CODE_SESSION_ID, else "session" of the lead entry of the release folder in the registry (key
"lead", "folders" -> <release folder>, else "releases" -> "<release>" when it belongs to that
folder, spec 24; the file EXPEDITION_REGISTRY, else
~/.claude/expedition-runners.json). Its size is the context of its last request (lib/sessions.py).
Over the limit, one line directly before the Waits for you list (record --decider you: before the
checkpoint line): "Roll over due: <size in full thousands>k. Say roll over, or go on." With items
in talk (to-do items whose file has "## Details": posted and not closed) the line names their count
(D54): "Roll over due: 210k, 2 items in talk. Say roll over, or go on." ("1 item in talk"). The limit
is 150000 tokens, or EXPEDITION_ROLLOVER_AT: a lead starts at about 64000 tokens, and held under
150000 it reads about a third of the 300000 a step read on average before (D51). No session, no
transcript or a size at or under the limit: no line, and the step goes on. The line shows the first
time a verb runs with the lead over the limit, and after that only when the size is 50000 tokens or
more above the size at which it last showed: that size is kept for each session id in
lead-roll-shown.json of the state folder (EXPEDITION_STATE_DIR, else ~/.claude/expedition-runners/).
A size under the kept size, or at or under the limit, counts as not shown (a compaction keeps the
session id): a step at or under the limit drops the kept size, so the next step over the limit
shows the line again.
No such file, or one that cannot be read: the line shows. One that cannot be written: over the
limit the line shows, at or under the limit the kept size stays; one warning on stderr at each such
step, exit 0. A CLAUDE_CODE_SESSION_ID that is the uuid of a runner or a
fork entry of the registry (the runner runs done --news) gets no line. handoff prints no roll over
line: it is the roll over. The script never rolls over: the owner says roll over, or goes on.

handoff (D51): queue/item.py --fact Q<n> "<text>" for each --fact "Q<n>: <text>" (the points of an
item in talk, before the conversation is cleared); writes run/handoffs/handoff-<YYYY-MM-DD>-<HHMM>.md
(reference/formats.md, Handoff) with "## State" (the four bullets Stage, Next, Runner, Writer from
status/report.py, queue/next.py, the registry and this session; the epics in progress or blocked;
the items in talk, posted and to-do; the held block; the Waits for you list), "## From the lead"
(stdin, unchanged; left out when stdin is empty), "## Next steps", "## References" and "## Starter
prompt" (the voice line EXPEDITION_VOICE, default /caveman:ultracave, set empty for none; then
"/expedition discuss <release>" with the sentence that says to read reference/discuss.md and run
start --handoff <path> in the same turn); status/sync.py --checkpoint handoff (a commit also while a
milestone runs). Prints the path on its first line, the
line of the sync, the Waits for you list. With --roll it then runs the roll over script with
--handoff <path> and prints its output: EXPEDITION_ROLLOVER_SH, else scripts/rollover.sh of the
skill roll-over beside this skill. No such script: one line that says to use the roll-over skill
with the handoff; exit 0. Exit 3 of the script (not in a tmux pane): its output only, which says
what to type by hand; exit 0. A script that fails otherwise: its output, one line, exit 1 (the
handoff is written). A --fact that does not start with "Q<n>: " is a usage error; nothing is written.

start (D51, D83): types "LEAD <name>" with run/runner.sh send --confirm into the running runner
of the release (a runner entry of the release folder in the registry that is not stopped; a runner
of a release of the same name in another project is not one, spec 24), then into each live spec
writer of the release folder (a row of kind fork of run/runner.sh list <release> that is not
stopped and whose window is alive; the calling session's own entry is not one), by its window
name; <name> is --from, else the name of the session of CLAUDE_CODE_SESSION_ID (lib/sessions.py).
No name: no line is sent and one line says so. No running runner and no live spec writer: no line
is sent. One line for each window: the line send --confirm printed, or "No LEAD line sent to
<window name>: <reason>. Send it: <command>"; a failed send stops neither the next send nor start.
All sends share LEAD_BUDGET seconds (below); a send that gets no time, or runs out of it, is ended
with every process it started and gives the reason "no answer in time". Then the check of the note watcher
(D67): when runner.sh watch status says that none runs and runner.sh list shows a live runner or
spec writer window of any release, runner.sh watch start, and one line "Note watcher was not
running: started." (a start that fails: "Note watcher was not running, and it did not start:
<reason>. Run run/runner.sh watch start."; a start after which watch status does not say
"nudge watcher running" gives the reason "the watcher ended at once"); a watch status or list that
fails: "Note watcher not checked: <reason>. Run run/runner.sh <command>."; exit 0 all the same. A
running watcher, or no live window: no line, nothing started. A later step that stops the verb
puts the line of the watcher at the end of its second stop line. Then status/waits.py --held,
queue/next.py, status/waits.py.
Prints the text of the handoff (--handoff), the lines of the sends, the line of the watcher, the
held block, the Next line with the text of the item (as with --text), the roll over line when it
is due, the Waits for you list.
A --handoff path that is not a file stops the verb before anything is sent; exit 1. It does not
read the stage file: the lead reads reference/discuss.md in the same turn.

compose: epics/new.py E<n> <D ids> (--go when given); epics/new.py E<n> --note with --note;
run/runner.sh fork <release> E<n> "<D ids>" --from <lead>; status/waits.py. With no --epic the
epic is the next epic stub (the epic file with no row, which run/go.py wrote ahead), else the
number after the highest epic file. Prints "Epic set: E<n>", one line "- D<n> <title>" for each
decision, the line of runner.sh fork (the spec writer window) without its line "nudge watcher
running", the roll over line when it is due, the Waits for you list.

go: run/go.py E<n> --from <lead>; queue/next.py; status/waits.py. Prints the line of run/go.py
(without "; ran: ...; skipped: none" when no step was skipped; a failed step stops the verb),
"Started: E<n>, specs <numbers>, <count> milestones", "Next:", the roll over line when it is due,
the Waits for you list.

done: reads the status of each milestone of the epic (status/data/status.json) and the lines under
"## Attention" and "## Notes" of their trackers; queue/next.py; epics/overlap.py;
status/waits.py --held; status/waits.py --new. Prints "E<n>: done" (or "E<n>: blocked" with
--blocked, for a BLOCKED line), one line for each milestone with its status and its merge commit,
the tracker lines (the lines under "## Attention", and one line "Notes: <count>, <tracker path>" for
each tracker with lines under "## Notes", in place of those lines), "Next:", the blocks of epics/overlap.py, the held block, the roll over line when it is due (not
with --news), the Waits for you list and its "new:" lines, and one "Push:" line: "<release>: E<n> done" (or blocked) and each "new:"
entry joined by " · ", under 200 characters (the text after "Push: "), ending with "· more in
chat" when a part does not fit. The lead sends the push with its own tool; the script sends nothing.
With --news (the runner, when every milestone of the epic has merged; D51) it prints the same and
also stores the report as one entry of the news file (below). --news with --blocked is a usage
error: a blocked run still wakes the lead with a BLOCKED line.

The news (D51): status/data/news.json holds {"entries": [{"time", "epic", "lines"}]}; "lines" are
the lines of the report of done --news: the head line, the milestone lines, the tracker lines, the
blocks of epics/overlap.py and the held block (not the Next line, the Waits for you list or the
Push line). The file is local, git-ignored by the status/data/* line of .gitignore. It is read,
changed and written under the release's write lock (status/data/.ids.lock), because the runner
and the lead write it from two sessions. post, record, compose, go and start print each entry as
one block, "News:" on a line and then its lines, the older first, after their own lines and
before the Waits for you list (before the roll over line), and remove the entries they
printed: an entry is printed one time. news prints the entries the same way and removes them;
with none it prints "News: none". news --add "<text>" (D54) stores one entry of its own, each line
of each --add a line of it ({"time", "lines"}, no "epic"), prints "News stored: <path>", and prints
and removes no news: the runner of a quick iteration stores a look this way (the playbook). handoff prints no news and removes none: the fresh lead gets it
from start. done without --news stores nothing.

--full (post, record, compose, go, done) prints the output as before D54: the id and the path on
two lines, the line "nudge watcher running", the parts ran: and skipped: of the line of run/go.py,
the lines under "## Notes" of a tracker. The roll over line, the Next line, a News: block and the
Waits for you list are the same with and without it.

The Next line (D50), the same for record, go and done: "Next: none" when no item is to-do; "Next:
<path>" and the text of the item below it when its file has no "## Details" (the item was never
posted, and the lead needs its notes to post it); else one line "Next: <path> <title> (posted, in
discussion)", with the text of the item below it only with --text (a lead that starts fresh).

--new is given to status/waits.py in a turn the owner did not start; done always uses it. The
Waits for you list is every line status/waits.py prints, unchanged, at the end of the output (its
"new:" lines keep the short form with no link, and done builds its Push line from them); when it
prints nothing, the verb prints no list.

A step that fails stops the verb with one line "<verb> stopped at step <i> (<name>): <the error
of the script>", then one line "Written already: <what>. The rest, in order: <the command of
each step not run, the failed one first>." (compose adds the epic a second run must name with
--epic). Nothing is rolled back; the exit status is 1. runner.sh is scripts/run/runner.sh, or the
path in the environment variable EXPEDITION_RUNNER_SH (a check points it at a stub). The script
makes two commits only, both checkpoints of D74 by status/sync.py: record --decider you and
handoff. It sends no push and decides nothing.
"""
import fcntl
import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path


def _common():
    name = "expedition_lib_common"
    if name not in sys.modules:
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent.parent / "lib" / "common.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


C = _common()
die = C.die
Q_RE = re.compile(r"^Q\d+$")
D_RE = re.compile(r"^D(\d+)$")
E_RE = re.compile(r"^E(\d+)$")
# The push of the done report stays under 200 characters (reference/discuss.md, Push): a phone
# shows about that much of a notification.
PUSH_MAX = 200
MORE = " · more in chat"
DETAILS, OPTIONS = "## Details", "## Options:"
TEXT_HELP = "print the text of a posted next item under Next: too (a lead that starts fresh)"
FULL_HELP = "print the output as before D54: the id and the path on two lines, every line of the scripts"
# The roll over limit of the lead (D51): a lead starts at about 64000 tokens; held under 150000 it
# reads about a third of the 300000 tokens a step read on average before. EXPEDITION_ROLLOVER_AT
# sets another limit.
ROLLOVER_AT = 150000
# The roll over line comes again only when the lead has grown by 50000 tokens since it last showed
# (D72): a third of the limit of 150000, so the owner sees it again and it is not in every message.
ROLL_AGAIN = 50000
# The size at which the line last showed, for each session id, in the state folder of the skill.
ROLL_SHOWN = "lead-roll-shown.json"
# The file keeps the newest 20 sessions: a lead session is not read again after its roll over, and
# 20 is more lead sessions than one machine has open at one time.
ROLL_KEEP = 20
FACT_RE = re.compile(r"^(Q[1-9]\d*):\s*(\S.*)$")
NEWS_FILE = "status/data/news.json"  # the report of a done epic, until a verb of the lead prints it (D51)
VOICE = "/caveman:ultracave"  # the voice line (SKILL.md, Voice); EXPEDITION_VOICE, as runner.sh

EXAMPLES = {
    "post": 'lead/step.py v0.9.x post --title "The sidebar has no shortcut" --bullet "Owner: add one." < Q12-post.md; '
            'after an edit of the item file: lead/step.py v0.9.x post Q12 < /dev/null',
    "record": 'lead/step.py v0.9.x record Q12 --option 1 --decider you --fact "Owner: as in the editor." < /dev/null',
    "compose": "lead/step.py v0.9.x compose D14 D15 --go --from Exp-0.9-L1",
    "go": "lead/step.py v0.9.x go E3 --from Exp-0.9-L1",
    "done": "lead/step.py v0.9.x done E3",
    "news": 'lead/step.py v0.9.x news; the runner, for a look: lead/step.py v0.9.x news --add "23-08: your look"',
    "handoff": 'lead/step.py v0.9.x handoff --roll --fact "Q12: Owner leans to option 2." < lead-block.md',
    "start": "lead/step.py v0.9.x start --handoff .ai/plans/v0.9.x/owner/run/handoffs/handoff-2026-12-01-0930.md --from Exp-0.9-L2",
}
USAGES = {
    "post": 'lead/step.py <release> post [Q<n> | --title "<title>" [--bullet "<remark>"]] [--fact "<text>"]... [--new] [--text] '
            '[--full] [--owner X] [--root PATH] < the two sections (none after an edit of Q<n>)',
    "record": 'lead/step.py <release> record Q<n> --decider you|lead [--option <n>] [--title "<title>"] [--fact "<text>"]... '
              '[--files "a, b"] [--new-round] [--close | --backlog] [--compose [--go] --from <lead>] [--new] [--text] [--full] [--owner X] [--root PATH] < the body',
    "compose": 'lead/step.py <release> compose <D ids> [--epic E<n>] [--go] --from <lead> [--note "<text>"] [--new] '
               '[--full] [--owner X] [--root PATH]',
    "go": "lead/step.py <release> go E<n> --from <lead> [--new] [--text] [--full] [--owner X] [--root PATH]",
    "done": "lead/step.py <release> done E<n> [--blocked | --news] [--text] [--full] [--owner X] [--root PATH]",
    "news": 'lead/step.py <release> news [--add "<text>"]... [--owner X] [--root PATH]',
    "handoff": 'lead/step.py <release> handoff [--roll] [--fact "Q<n>: <text>"]... [--owner X] [--root PATH] < the block of the lead',
    "start": "lead/step.py <release> start [--handoff <path>] [--from <lead>] [--owner X] [--root PATH]",
}


class Stop(Exception):
    pass


def last_line(r):
    """The line of a failed script that says why: its last "error:" line, else its last line."""
    lines = [l for l in (r.stderr or "").splitlines() + (r.stdout or "").splitlines() if l.strip()]
    err = [l for l in lines if l.startswith("error:")]
    return (err or lines or [f"exit {r.returncode}"])[-1].removeprefix("error: ")


def one_line(value, what):
    """value when it is one line with no em dash, else die before anything is written."""
    if "\n" in value:
        die(f"{what} must be one line; nothing written")
    if "\u2014" in value:
        die(f"{what} contains an em dash; nothing written")
    return value


def read_stdin():
    """The text on stdin, "" when stdin is a terminal or empty."""
    if sys.stdin is None or sys.stdin.isatty():
        return ""
    return sys.stdin.read()


class Step:
    """The run of one verb: the steps it ran, the scripts it calls, the stop on a failure."""

    def __init__(self, verb, release, root, folder, owner):
        self.verb, self.release, self.root, self.folder, self.owner = verb, release, root, folder, owner
        self.runner = os.environ.get("EXPEDITION_RUNNER_SH") or str(C.SCRIPTS / "run" / "runner.sh")
        self.i = 0
        self.written = []  # what the steps that ran have written, in words
        self.tail = []     # the command of each step not run yet, in order, for the stop line
        self.warn = ""     # a last sentence for the stop line (compose: the epic of a second run)

    def cmd(self, name, *args):
        return (f"{name} {self.release} " + " ".join(f'"{a}"' if (" " in a or not a) else a for a in args)).rstrip()

    def runner_cmd(self, *args):
        return "run/runner.sh " + " ".join(f'"{a}"' if " " in a else a for a in args)

    def plan(self, *steps):
        """The commands of the steps the verb runs from here, in order, one for each step call
        (None for a step left out); each step that ends well takes the first off."""
        self.tail = [x for x in steps if x]

    def fill(self, old, new):
        """Put an id that a step printed (the D id, the Q id) into the commands still to run."""
        self.tail = [t.replace(old, new) for t in self.tail]

    def ran(self, wrote):
        if self.tail:
            self.tail.pop(0)
        if wrote:
            self.written.append(wrote)

    def script(self, step, name, *args, wrote=None, partial=None):
        """Run scripts/<name> <release> <args> --owner --root; its stdout. A return code other
        than 0 stops the verb; partial is what the script may have written before its own stop."""
        self.i += 1
        r = subprocess.run([sys.executable, "-I", str(C.SCRIPTS / name), self.release, *args,
                            "--owner", self.owner, "--root", str(self.root)],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if r.returncode:
            if partial:
                self.written.append(partial)
            self.stop(step, last_line(r), self.cmd(name, *args))
        if r.stderr.strip():
            sys.stderr.write(r.stderr)
        self.ran(wrote)
        return r.stdout

    def runner_run(self, *args):
        """Runs run/runner.sh with args and returns the CompletedProcess; it never stops the verb."""
        cmd = [self.runner] if os.access(self.runner, os.X_OK) else ["bash", self.runner]
        return subprocess.run([*cmd, *args], stdin=subprocess.DEVNULL, capture_output=True, text=True)

    def runner_run_for(self, seconds, *args):
        """runner_run with a time limit: the CompletedProcess, or None when seconds is not above 0
        or the call ran out of it. The call runs in a process group of its own, and the whole
        group is ended at the limit, so a process it started holds no pipe open after it."""
        if seconds <= 0:
            return None
        cmd = [self.runner] if os.access(self.runner, os.X_OK) else ["bash", self.runner]
        try:
            p = subprocess.Popen([*cmd, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True, start_new_session=True)
        except OSError as e:
            return subprocess.CompletedProcess([*cmd, *args], 1, "", f"error: {e}")
        try:
            out, err = p.communicate(timeout=seconds)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass  # the group ended by itself in the meantime
            try:
                p.communicate(timeout=LEAD_DRAIN)
            except subprocess.TimeoutExpired:
                p.stdout.close()  # a process that left the group holds a pipe: its output is lost
                p.stderr.close()
            return None
        return subprocess.CompletedProcess(p.args, p.returncode, out, err)

    def runner_sh(self, step, *args, wrote=None):
        self.i += 1
        r = self.runner_run(*args)
        if r.returncode:
            self.stop(step, last_line(r), self.runner_cmd(*args))
        self.ran(wrote)
        return r.stdout

    def own_step(self, step, fn, wrote=None):
        """A step this script does itself (a write of a section or a body)."""
        self.i += 1
        try:
            out = fn()
        except Stop as e:
            self.stop(step, str(e), None)
        self.ran(wrote)
        return out

    def stop(self, step, why, command):
        """The two stop lines (stop_lines), then exit 1; nothing is rolled back."""
        self.stop_lines(step, why, command)
        sys.exit(1)

    def stop_lines(self, step, why, command):
        """The two stop lines on stderr: the failed step, then what is written and every command
        still to run, in order (the failed one first)."""
        print(f"{self.verb} stopped at step {self.i} ({step}): {why}", file=sys.stderr)
        done = ", ".join(self.written) or "nothing"
        rest = list(self.tail)
        if command and rest:
            rest[0] = command
        elif command:
            rest = [command]
        rest = "; ".join(rest) or "nothing"
        print(f"Written already: {done}. The rest, in order: {rest}.{self.warn}", file=sys.stderr)

    def waits(self, *flags):
        return self.script("waits", "status/waits.py", *flags)


# --- reading and writing the item and decision files ---

def item_block(text):
    """The "## Details" and "## Options:" sections from the text on stdin: the lines from the
    "## Details" heading to the end of the last option, without a "Say:" block after it. Dies,
    writing nothing, when a heading is missing."""
    lines = text.replace("\r\n", "\n").split("\n")
    heads = {l.strip(): i for i, (l, inside) in enumerate(C.fence_flags("\n".join(lines)))
             if not inside and l.startswith("## ")}
    missing = [h for h in (DETAILS, OPTIONS) if h not in heads]
    if missing:
        die(f"stdin has no {' and no '.join(repr(h) for h in missing)} heading: give the item as posted, "
            f"from the line {DETAILS} to the end of the last option; nothing written")
    if heads[OPTIONS] < heads[DETAILS]:
        die(f"stdin has {OPTIONS} before {DETAILS}: give {DETAILS} first; nothing written")
    block = lines[heads[DETAILS]:]
    for i, (line, inside) in enumerate(C.fence_flags("\n".join(block))):
        if not inside and i > heads[OPTIONS] - heads[DETAILS] and re.match(r"^\**Say:", line):
            block = block[:i]
            break
    return "\n".join(block).strip("\n")


def file_sections(text):
    """The "## Details" and "## Options:" sections of an item file, each from its heading to the
    line before the next "## " heading, in the order of the file; and the headings it lacks."""
    lines = text.rstrip("\n").split("\n")
    flags = list(C.fence_flags("\n".join(lines)))
    parts, found = [], set()
    for i, (line, inside) in enumerate(flags):
        head = line.strip()
        if inside or not line.startswith("## ") or head not in (DETAILS, "## Details:", OPTIONS, "## Options"):
            continue
        end = next((j for j in range(i + 1, len(lines)) if not flags[j][1] and lines[j].startswith("## ")), len(lines))
        parts.append("\n".join(lines[i:end]).strip("\n"))
        found.add(DETAILS if head.startswith(DETAILS) else OPTIONS)
    return "\n\n".join(parts), [h for h in (DETAILS, OPTIONS) if h not in found]


def put_sections(text, block):
    """The item text with its "## Details" and "## Options:" sections replaced by block; the front
    matter, the title, "## Notes" and every other section stay as they are. The block goes where
    the first of the two sections was, else at the end of the file."""
    lines = text.rstrip("\n").split("\n")
    flags = list(C.fence_flags("\n".join(lines)))
    spans, at = [], None
    for i, (line, inside) in enumerate(flags):
        if inside or not line.startswith("## "):
            continue
        if line.strip() in (DETAILS, OPTIONS, "## Options", "## Details:"):
            end = next((j for j in range(i + 1, len(lines)) if not flags[j][1] and lines[j].startswith("## ")), len(lines))
            spans.append((i, end))
    for i, end in reversed(spans):
        del lines[i:end]
        at = i
    if at is None:
        while lines and not lines[-1].strip():
            lines.pop()
        return "\n".join(lines) + "\n\n" + block + "\n"
    head, tail = lines[:at], lines[at:]
    while head and not head[-1].strip():
        head.pop()
    out = "\n".join(head) + "\n\n" + block + "\n"
    return out + ("\n" + "\n".join(tail).strip("\n") + "\n" if "".join(tail).strip() else "")


def put_body(text, body):
    """The decision file text with the body after its title line replaced by body."""
    lines = text.split("\n")
    m = re.match(r"\A---\n.*?\n---\n", text, re.S)
    start = m.group(0).count("\n") if m else 0
    title = next((i for i in range(start, len(lines)) if lines[i].startswith("# ")), None)
    if title is None:
        raise Stop("the decision file has no title line")
    return "\n".join(lines[:title + 1]) + "\n\n" + body.strip("\n") + "\n"


def write_locked(folder, path, change):
    """Read path, write change(text) back, both under the release's write lock, so a write of
    another session (a --fact) between the read and the write is not lost."""
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path.write_text(change(C.read(path)), encoding="utf-8")
        fcntl.flock(lock, fcntl.LOCK_UN)


def posted(text):
    """True when the item text has a "## Details" section: the lead posted the item already (D50)."""
    return any(not inside and line.strip() in (DETAILS, "## Details:") for line, inside in C.fence_flags(text))


def next_line(out, text=False):
    """The "Next:" lines from the output of queue/next.py (D50): "Next: none"; for an item never
    posted (no "## Details"), the path and the text below it, as queue/next.py prints them; for a
    posted item, one line "Next: <path> <title> (posted, in discussion)", and its text below it
    only with text (--text, a lead that starts fresh)."""
    out = out.rstrip("\n")
    if out.strip() == "none":
        return "Next: none"
    path, _, body = out.partition("\n")
    if not posted(body):
        return f"Next: {out}"
    Q = C.load("lib/queue")
    title = next((m.group(2) for m in map(Q.TITLE_RE.match, Q.body(body).split("\n")) if m), "")
    line = " ".join(p for p in ("Next:", path.strip(), title, "(posted, in discussion)") if p)
    return f"{line}\n{body}" if text else line


def next_id(out):
    first = out.split("\n", 1)[0].strip()
    m = re.search(r"/(Q\d+)-[^/]*\.md$", first)
    return m.group(1) if m else None


def id_lines(ident, path, full):
    """The id and the path of the file a verb wrote: one line "<id> <path>" (D54), two lines with --full."""
    return [ident, str(path)] if full else [f"{ident} {path}"]


def quiet(out, full):
    """out without the line "nudge watcher running ..." of runner.sh (D54), unless --full: the
    watcher runs as before, and the line only adds to what the lead reads again in each step."""
    if full:
        return out
    return "\n".join(l for l in out.split("\n") if not l.startswith("nudge watcher running"))


def go_short(line, full):
    """The line of run/go.py without "; ran: ...; skipped: none" when no step was skipped (D54), unless
    --full. A failed step stops run/go.py before this line, so a printed line has no failure."""
    if full:
        return line
    return re.sub(r"; ran: [^;\n]*; skipped: none(?=\s*$)", "", line.rstrip("\n"))


def emit(*parts):
    for p in parts:
        if p and p.strip():
            print(p.rstrip("\n"))


# --- the news of a done epic (D51) ---

def news_change(folder, change):
    """Read the entries of the news file, write change(entries) back, both under the release's
    write lock; returns what change returned beside the new list. A file that is not JSON, or an
    "entries" that is not a list, counts as no entry, with a warning: the news is a hint, the verb
    goes on."""
    p = folder / NEWS_FILE
    with open(C.lock_file(folder), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            entries = []
            if p.is_file():
                try:
                    data = json.loads(C.read(p))
                    got = data.get("entries", [])
                    if not isinstance(got, list):
                        raise ValueError('"entries" is not a list')
                    entries = [e for e in got if isinstance(e, dict)]
                except (ValueError, AttributeError) as e:
                    print(f"warning: {p} is not news JSON ({e}); its entries are dropped", file=sys.stderr)
            entries, out = change(entries)
            p.write_text(json.dumps({"entries": entries}, indent=2) + "\n", encoding="utf-8")
            if json.loads(C.read(p)).get("entries") != entries:
                raise Stop(f"{p} reads back different from what was written")
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
    return out


def add_news(folder, epic, lines):
    entry = {"time": f"{datetime.now():%Y-%m-%d %H:%M}", "epic": epic, "lines": lines}
    news_change(folder, lambda entries: (entries + [entry], None))


def news_blocks(folder):
    """The stored entries as "News:" blocks, the older first, and removes them: "" when none.
    Any error (a file that cannot be read or written, a bad entry) gives one warning on stderr and
    "": the verb has done its steps and still prints its own lines and the Waits for you list."""
    try:
        if not (folder / NEWS_FILE).is_file():
            return ""
        got = news_change(folder, lambda entries: ([], entries))
        blocks = []
        for e in got:
            lines = e.get("lines")
            lines = [l for l in lines if isinstance(l, str)] if isinstance(lines, list) else []
            blocks.append("\n".join(["News:", *lines]))
        return "\n".join(blocks)
    except Exception as e:  # the news is a hint: the verb has done its steps and goes on
        print(f"warning: the news is not read ({e})", file=sys.stderr)
        return ""


# --- the session of the lead (D51) ---

def registry():
    """The runner registry (lib/sessions.py registry); {} when it cannot be read."""
    return C.load("lib/sessions").registry()


def real(folder):
    """The release folder as the registry holds it: absolute, every link resolved (spec 24)."""
    return os.path.realpath(folder) if folder else ""


def lead_entry(reg, release, folder):
    """The lead entry of the release folder (spec 24): key "lead", "folders" -> folder, else
    "releases" -> release when it belongs to that folder; the top-level fields of key "lead" only
    in a registry without "releases" (the old form), as run/name.py lead_folder (lead_of of
    lib/sessions.py)."""
    return C.load("lib/sessions").lead_of(reg, release, real(folder))


def lead_session(release, folder):
    """The session id of the lead: CLAUDE_CODE_SESSION_ID, else the registry; "" when neither."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
    if sid:
        return sid
    sid = lead_entry(registry(), release, folder).get("session")
    return sid if isinstance(sid, str) else ""


def rollover_at():
    return C.load("lib/sessions").limit("EXPEDITION_ROLLOVER_AT", ROLLOVER_AT)


def in_talk(Q, folder):
    """The items in talk (D54): to-do items whose file has "## Details", posted and not closed."""
    return [it for it in Q.items(folder) if Q.status_of(it) == "to-do" and posted(it["text"])]


def roll_shown_file():
    return Path(os.environ.get("EXPEDITION_STATE_DIR") or Path.home() / ".claude" / "expedition-runners") / ROLL_SHOWN


def roll_shown(sid):
    """The size at which the line last showed for the session, or None (no file, a file that
    cannot be read, no entry: the line shows)."""
    try:
        data = json.loads(roll_shown_file().read_text(encoding="utf-8"))
        v = data.get(sid) if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None
    return v if isinstance(v, int) else None


def keep_shown(sid, size):
    """Store the size at which the line showed, or drop the entry of the session with size None (the
    session is at or under the limit again); a file that cannot be written gives one warning on
    stderr, and the step goes on."""
    p = roll_shown_file()
    try:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            data = data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            data = {}
        data.pop(sid, None)
        if size is not None:
            data[sid] = size
        data = dict(list(data.items())[-ROLL_KEEP:])
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, p)
    except OSError as e:
        why = "the roll over line shows again at the next step" if size is not None else "the kept size stays"
        print(f"warning: {p} is not written ({e}); {why}", file=sys.stderr)


def roll_line(release, folder):
    """The roll over line of a step of the lead, or "" (D51, D72): no session, no transcript, at or
    under the limit, a runner or a spec writer that calls the verb (done --news), or under
    ROLL_AGAIN tokens above the size at which the line last showed for this session. A size at or
    under the limit drops that stored size, and a size under it does not count as shown (a
    compaction keeps the session id): the next size over the limit shows the line again. A fault in
    the read gives no line: the step is done already and must not fail on it. With items in talk
    the line names their count (D54)."""
    try:
        S = C.load("lib/sessions")
        if S.runner_of(S.caller(), registry(), ("runner", "fork")):
            return ""
        sid = lead_session(release, folder)
        size = S.size_of(sid)
    except Exception as e:  # the line is a hint; the step stands without it
        print(f"warning: the size of the lead session is not known ({e}); no roll over line", file=sys.stderr)
        return ""
    last = roll_shown(sid)
    if size <= rollover_at():
        if last is not None:
            keep_shown(sid, None)
        return ""
    if last is not None and last <= size < last + ROLL_AGAIN:
        return ""
    keep_shown(sid, size)
    try:
        n = len(in_talk(C.load("lib/queue"), folder))
    except Exception as e:  # the count is a hint too; the line comes without it
        print(f"warning: the items in talk are not counted ({e})", file=sys.stderr)
        n = 0
    talk = f", {n} item{'' if n == 1 else 's'} in talk" if n else ""
    return f"Roll over due: {size // 1000}k{talk}. Say roll over, or go on."


def running_runner(reg, release, folder):
    """The name of a runner entry of the release folder that is not stopped, or "": an entry of a
    release of the same name in another project is not this release's runner (same_folder of
    lib/sessions.py, spec 24)."""
    S = C.load("lib/sessions")
    for n, e in reg.items():
        if n == "lead" or not isinstance(e, dict) or e.get("state") == "stopped":
            continue
        if e.get("kind", "runner") == "runner" and e.get("release") == release and S.same_folder(e, release, real(folder)):
            return n
    return ""


# --- the verbs ---

def post(s, a):
    Q = C.load("lib/queue")
    if bool(a.item) == bool(a.title):
        s.parser.error("give Q<n> or --title, not both and not neither")
    if a.bullet and not a.title:
        s.parser.error("--bullet goes with --title: it is the first note of a new item")
    for f in a.fact:
        one_line(f, "--fact")
    if a.title:
        one_line(a.title, "--title")
        one_line(a.bullet or "", "--bullet")
    stdin = read_stdin()
    # post Q<n> with nothing on stdin (D53): the lead edited the two sections of the item file in
    # place, so no section is written; the rest of the steps run as with stdin.
    edited = bool(a.item) and not stdin.strip()
    block = None if edited else item_block(stdin)
    if a.item:
        found = Q.find(s.folder, int(a.item[1:]))
        if found is None:
            die(f"{a.item} is not in {s.folder / Q.QUEUE_DIR}; nothing written")
        if edited:
            missing = file_sections(found["text"])[1]
            if missing:
                die(f"{found['path']} has no {' and no '.join(repr(h) for h in missing)} section, so there is "
                    f"no posted item to edit: give the item on stdin, from the line {DETAILS} to the end "
                    f"of the last option; nothing written")
    new = ["--new"] if a.new else []
    args = ["Q", a.title] + (["--bullet", a.bullet] if a.bullet else [])
    ident = a.item or "Q<new>"
    s.plan(None if a.item else s.cmd("queue/item.py", *args),
           *[s.cmd("queue/item.py", "--fact", ident, f) for f in a.fact],
           None if edited else f"the two sections of {ident} from the post, by hand",
           s.cmd("status/status.py", "render"), s.cmd("status/waits.py", "--skip", ident, *new))
    if not a.item:
        ident = s.script("file", "queue/item.py", *args).strip()
        s.written.append(f"the item file {ident}")
        s.fill("Q<new>", ident)
    num = int(ident[1:])
    for f in a.fact:
        s.script("fact", "queue/item.py", "--fact", ident, f, wrote=f"a note of {ident}")
    path = Q.find(s.folder, num)["path"]

    def store():
        write_locked(s.folder, path, lambda text: put_sections(text, block))

    if not edited:
        s.own_step("sections", store, wrote=f"the two sections of {ident}")
    s.script("render", "status/status.py", "render", wrote="the dashboard page")
    w = s.waits("--skip", ident, *new)
    text = ""
    if a.text:  # the whole item from the file, for the owner's word restate (D53)
        item = path.read_text(encoding="utf-8")
        head = next((l.strip() for l in Q.body(item).split("\n") if Q.TITLE_RE.match(l)), f"# {ident}.")
        text = f"{head}\n\n{file_sections(item)[0]}"
    emit(*id_lines(ident, path, a.full), text, news_blocks(s.folder), roll_line(s.release, s.folder), w)


def option_of(Q, ident, text, key):
    """The option key of the item text, or die, writing nothing, with the options it has."""
    opts = Q.options(text)
    for o in opts:
        if o["key"] == key:
            return o
    die(f"{ident} has no option {key}: its options are "
        f"{', '.join(o['key'] for o in opts) if opts else 'not written yet (no ## Options: section)'}; nothing written")


def record(s, a):
    Q = C.load("lib/queue")
    if a.go and not a.compose:
        s.parser.error("--go goes with --compose")
    if a.compose and not a.lead:
        s.parser.error("--compose needs --from <lead>")
    if a.compose and (a.close or a.backlog):
        s.parser.error(f"--compose and --{'close' if a.close else 'backlog'} do not go together: "
                       "a closed decision has nothing to run")
    if a.option is not None and not re.fullmatch(r"[1-9]\d*", a.option):
        s.parser.error(f"bad option '{a.option}', expected a number like 2")
    for f in a.fact:
        one_line(f, "--fact")
    item = Q.find(s.folder, int(a.item[1:]))
    if item is None:
        die(f"{a.item} is not in {s.folder / Q.QUEUE_DIR}; nothing written")
    body = read_stdin().strip("\n")
    opt = None
    if a.option is not None:
        opt = option_of(Q, a.item, item["text"], a.option)
    title = a.title or (opt["title"] if opt else "")
    if not body.strip():
        body = opt["body"] if opt else ""
    if not body.strip() and opt:
        die(f"option {a.option} of {a.item} has no bullets: give the body of the decision on stdin; nothing written")
    if not body.strip():
        die(f"record {a.item} needs --option <n> or the body of the decision on stdin; nothing written")
    if not title.strip():
        die(f"record {a.item} needs --title \"<title>\" or --option <n>; nothing written")
    one_line(title, "the title")
    if "\u2014" in body:
        die("the body contains an em dash; nothing written")
    own = C.load("lib/ownership")
    dm = D_RE.match(item["decision"] or "")
    if dm and own.decision_titles(s.folder).get(int(dm.group(1))) == title.strip().replace("|", "/"):
        die(f"{a.item} is recorded as {item['decision']} with this title already (a second run of record?); "
            f"nothing written. A second decision of {a.item} takes another --title")
    args = ["D", title, "--source", a.item, "--decider", a.decider] + (["--option", a.option] if a.option else []) \
        + (["--new-round"] if a.new_round else [])
    new = ["--new"] if a.new else []
    e = f"E{next_stub(own, s.folder)}" if a.compose else None
    s.plan(*[s.cmd("queue/item.py", "--fact", a.item, f) for f in a.fact],
           s.cmd("queue/item.py", *args),
           "the body of D<m> in its decision file, by hand",
           s.cmd("epics/overlap.py", "D<m>", "--files", a.files) if a.files is not None else None,
           s.cmd("decisions/close.py", "D<m>", *(["--backlog"] if a.backlog else [])) if a.close or a.backlog else None,
           s.cmd("status/status.py", "render"),
           *(compose_plan(s, e, ["D<m>"], a.go, a.lead, None) if a.compose else []),
           s.cmd("epics/overlap.py"), s.cmd("queue/next.py"),
           f"status/waits.py {s.release} --skip <the next item>{' --new' if a.new else ''}",
           s.cmd("status/sync.py", "--checkpoint", "owner") if a.decider == "you" else None)
    for f in a.fact:
        s.script("fact", "queue/item.py", "--fact", a.item, f, wrote=f"a note of {a.item}")
    ident = s.script("decision", "queue/item.py", *args).strip().split("\n")[-1]
    s.written.append(f"the decision file {ident}")
    s.fill("D<m>", ident)
    dc = C.load("lib/decisions")
    path = dc.new_path(s.folder, int(ident[1:]), title)
    if not path.is_file():
        path = next(iter(sorted((s.folder / "decisions").glob(f"{ident}-*.md"))), path)

    def write_body():
        if not path.is_file():
            raise Stop(f"{path} missing")
        write_locked(s.folder, path, lambda text: put_body(text, body))

    s.own_step("body", write_body, wrote=f"the body of {ident}")
    out = []
    if a.files is not None:
        out.append(s.script("files", "epics/overlap.py", ident, "--files", a.files, wrote=f"the files of {ident}"))
    if a.close or a.backlog:
        out.append(s.script("close", "decisions/close.py", ident, *(["--backlog"] if a.backlog else []),
                            wrote=f"{ident} closed"))
    s.script("render", "status/status.py", "render", wrote="the dashboard page")
    emit(*id_lines(ident, path, a.full), *out)
    if a.compose:
        compose_steps(s, [ident], e, a.go, a.lead, None, a.full)
    ready = s.script("overlap", "epics/overlap.py")
    nxt = s.script("next", "queue/next.py")
    skip = next_id(nxt)
    w = s.waits(*(["--skip", skip] if skip else []), *new)
    news, roll = news_blocks(s.folder), roll_line(s.release, s.folder)
    ck, failed = checkpoint(s, ident) if a.decider == "you" else ("", False)
    emit(ready, next_line(nxt, a.text), news, roll, ck, w)
    if failed:
        sys.exit(1)


def checkpoint(s, ident):
    """The checkpoint of a decision of the owner (D74): the last write of record --decider you, one
    commit of the release folder with the subject "docs(plan): <release> D<n> recorded", made by
    status/sync.py --checkpoint owner (lib/status.py sync_commit: under the lock, by the path of
    the folder only; a running milestone does not stop it). Returns (line, failed): the line
    "checkpoint: <n> file(s), <short sha>" ("checkpoint: nothing to commit" when the folder has no
    change), or "" and True after the two stop lines of a commit that git refused (the rest to run:
    status/sync.py <release> --checkpoint owner); the record stays written."""
    s.i += 1
    msg = f"docs(plan): {s.release} {ident} recorded"
    r = subprocess.run([sys.executable, "-I", str(C.SCRIPTS / "status" / "sync.py"), s.release,
                        "--checkpoint", "owner", "-m", msg, "--owner", s.owner, "--root", str(s.root)],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.returncode:
        s.stop_lines("checkpoint", last_line(r), s.cmd("status/sync.py", "--checkpoint", "owner"))
        return "", True
    if r.stderr.strip():
        sys.stderr.write(r.stderr)
    s.ran("the checkpoint commit")
    out = (r.stdout.strip().splitlines() or [""])[-1]
    return (out.replace("synced:", "checkpoint:", 1) if out.startswith("synced:")
            else "checkpoint: nothing to commit"), False


def next_stub(own, folder):
    """The number of the next epic stub: the lowest epic file with no row in its table, else the
    number after the highest epic file (1 when there is none)."""
    nums = own.epic_numbers(folder)
    for n in sorted(nums):
        rows, _ = own.read_table(own.read(own.epic_path(folder, n)))
        if not rows:
            return n
    return max(nums, default=0) + 1


def compose_plan(s, e, ids, go, lead, note):
    """The commands of the steps of compose, for the stop line."""
    return [s.cmd("epics/new.py", e, *ids, *(["--go"] if go else [])),
            s.cmd("epics/new.py", e, "--note", note) if note else None,
            s.runner_cmd("fork", s.release, e, " ".join(ids), "--from", lead)]


def compose_steps(s, ids, e, go, lead, note, full=False):
    """The steps of compose for epic e; prints Epic set, the decision lines and the fork line (without
    the line "nudge watcher running" unless full)."""
    own = C.load("lib/ownership")
    s.script("epic file", "epics/new.py", e, *ids, *(["--go"] if go else []),
             wrote=f"the epic file {own.EPICS_DIR}/{e}.md (its rows{', go: given' if go else ''})")
    s.warn = f" A second compose takes a new epic: run the rest above, or compose again with --epic {e}."
    if note:
        s.script("note", "epics/new.py", e, "--note", note, wrote=f"the note in {e}.md")
    titles = own.decision_titles(s.folder)
    fork = s.runner_sh("fork", "fork", s.release, e, " ".join(ids), "--from", lead,
                       wrote="the spec writer window")
    s.warn = ""
    emit(f"Epic set: {e}", *[f"- {d} {titles.get(int(d[1:]), '')}".rstrip() for d in ids], quiet(fork, full))
    return e


def compose(s, a):
    ids = [x.strip() for v in a.ids for x in v.split(",") if x.strip()]
    if not ids or any(not D_RE.match(i) for i in ids):
        s.parser.error(f"bad decision ids '{' '.join(a.ids)}', expected like D14 D15")
    if a.epic and not E_RE.match(a.epic):
        s.parser.error(f"bad epic '{a.epic}', expected like E3")
    if a.note is not None:
        one_line(a.note, "--note")
    e = a.epic or f"E{next_stub(C.load('lib/ownership'), s.folder)}"
    new = ["--new"] if a.new else []
    s.plan(*compose_plan(s, e, ids, a.go, a.lead, a.note), s.cmd("status/waits.py", *new))
    compose_steps(s, ids, e, a.go, a.lead, a.note, a.full)
    w = s.waits(*new)
    emit(news_blocks(s.folder), roll_line(s.release, s.folder), w)


def milestones_of(folder, e):
    p = folder / C.STATUS_FILE
    data = json.loads(C.read(p)) if p.is_file() else {}
    return [m for m in data.get("milestones", []) if m.get("epic") == e]


def go(s, a):
    if not E_RE.match(a.epic):
        s.parser.error(f"bad epic '{a.epic}', expected like E3")
    new = ["--new"] if a.new else []
    s.plan(s.cmd("run/go.py", a.epic, "--from", a.lead), s.cmd("queue/next.py"), s.cmd("status/waits.py", *new))
    line = s.script("go", "run/go.py", a.epic, "--from", a.lead, wrote=f"the go of {a.epic}",
                    partial="the steps run/go.py ran before its stop (run it again: it goes on from status/data/go.log "
                            "and its plan files)")
    ms = milestones_of(s.folder, a.epic)
    specs = sorted({m["spec"] for m in ms}, key=C.num_key)
    m = re.search(r" go: specs ([^;]*);", line)
    shown = m.group(1) if m else ", ".join(specs)
    nxt = s.script("next", "queue/next.py")
    w = s.waits(*new)
    emit(go_short(quiet(line, a.full), a.full), f"Started: {a.epic}, specs {shown}, {len(ms)} milestones",
         next_line(nxt, a.text),
         news_blocks(s.folder), roll_line(s.release, s.folder), w)


def tracker_lines(folder, mid, full=False):
    """The lines under "## Attention" and "## Notes" of the tracker of milestone mid. Without full
    (D54), the lines under "## Notes" give one line "Notes: <count>, <tracker path>" in their place;
    the lines under "## Attention" stay."""
    p = folder / C.TRACKERS_DIR / f"{mid}-tracker.md"
    if not p.is_file():
        return []
    out, keep, notes = [], None, 0
    for line, inside in C.fence_flags(C.read(p)):
        if not inside and line.startswith("## "):
            head = line.strip().rstrip(":")
            keep = head if head in ("## Attention", "## Notes") else None
            if keep and (full or keep == "## Attention"):
                out.append(f"{mid} {line.strip()}")
            continue
        if keep and line.strip():
            if keep == "## Notes" and not full:
                notes += 1
            else:
                out.append(line.rstrip())
    out = out if any(not l.startswith(f"{mid} ## ") for l in out) else []
    return out + ([f"Notes: {notes}, {p}"] if notes else [])


def push_line(release, head, new):
    """The push text, the part of the line after "Push: ": "<release>: <head>" and each new entry
    joined by " · ", under PUSH_MAX characters; parts that do not fit are left out and the text ends with "· more in chat"."""
    text = f"{release}: {head}"
    left = list(new)
    while left:
        cand = f"{text} · {left[0]}"
        rest = len(left) > 1
        if len(cand) + (len(MORE) if rest else 0) >= PUSH_MAX:
            return text + MORE
        text = cand
        left.pop(0)
    return text


def done(s, a):
    if not E_RE.match(a.epic):
        s.parser.error(f"bad epic '{a.epic}', expected like E3")
    if a.blocked and a.news:
        s.parser.error("--news goes with a done epic only: a blocked run wakes the lead with a BLOCKED line")
    word = "blocked" if a.blocked else "done"
    ms = sorted(milestones_of(s.folder, a.epic), key=lambda m: (C.num_key(m.get("spec")), m.get("number") or 0))
    if not ms:
        die(f"{a.epic} has no milestone in {s.folder / C.STATUS_FILE}: is it the epic of the DONE line?")
    lines = [f"{a.epic}: {word}"]
    for m in ms:
        extra = f", {m['reason']}" if m.get("reason") and m.get("status") != "done" else ""
        lines.append(f"- {m['id']}: {m.get('status', '')} {m.get('commit') or 'no merge commit'}{extra}")
    for m in ms:
        lines += tracker_lines(s.folder, m["id"], a.full)
    s.plan(s.cmd("queue/next.py"), s.cmd("epics/overlap.py"), s.cmd("status/waits.py", "--held"),
           s.cmd("status/waits.py", "--new"))
    nxt = s.script("next", "queue/next.py")
    ready = s.script("overlap", "epics/overlap.py")
    held = s.waits("--held")
    w = s.waits("--new")
    new = [l[len("new: "):] for l in w.splitlines() if l.startswith("new: ")]
    if a.news:
        stored = [l for part in ("\n".join(lines), ready, held) for l in part.rstrip("\n").split("\n") if l.strip()]
        s.own_step("news", lambda: add_news(s.folder, a.epic, stored), wrote=f"the news of {a.epic}")
    emit("\n".join(lines), next_line(nxt, a.text), ready, held, "" if a.news else roll_line(s.release, s.folder), w,
         "Push: " + push_line(s.release, f"{a.epic} {word}", new))


def stage_of(s):
    """The value of the Stage line of status/report.py, "discuss" when it prints none. A read only:
    a report that fails does not stop the handoff."""
    r = subprocess.run([sys.executable, "-I", str(C.SCRIPTS / "status" / "report.py"), s.release,
                        "--owner", s.owner, "--root", str(s.root)],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
    m = re.search(r"^Stage: (.+)$", r.stdout or "", re.M)
    return m.group(1).strip() if m else "discuss"


def item_title(Q, text):
    return next((f"Q{m.group(1)} {m.group(2)}" for m in map(Q.TITLE_RE.match, Q.body(text).split("\n")) if m), "")


def handoff_text(s, path, stdin, nxt, held, w):
    """The handoff of the lead (reference/formats.md, Handoff), from the files and stdin."""
    Q = C.load("lib/queue")
    S = C.load("lib/sessions")
    reg = registry()
    reg_path = os.environ.get("EXPEDITION_REGISTRY") or "~/.claude/expedition-runners.json"
    rel = lambda p: str(Path(p).relative_to(s.folder)) if str(p).startswith(str(s.folder)) else str(p)
    start_cmd = f"lead/step.py {s.release} start --handoff {path}"
    nxt_path, _, nxt_body = nxt.rstrip("\n").partition("\n")
    nxt_item = "" if nxt.strip() == "none" else (item_title(Q, nxt_body) or nxt_path.strip())
    talk = in_talk(Q, s.folder)

    runner = running_runner(reg, s.release, s.folder)
    if runner:
        e = reg[runner]
        run_line = f"- Runner: window `{runner}` (`{e.get('tmux') or '-'}`), uuid `{e.get('uuid') or '-'}`; registry `{reg_path}`"
    else:
        run_line = f"- Runner: none; registry `{reg_path}`"
    sid = lead_session(s.release, s.folder)
    t = S.transcript(sid)
    me = (S.name(t) if t else "") or lead_entry(reg, s.release, s.folder).get("name") or "unknown"
    writer = (f"- Writer: session `{me}` `{sid}`, so the next session can ask it or grep its transcript (`/recall`)."
              if sid else f"- Writer: session `{me}`, id not known (no CLAUDE_CODE_SESSION_ID)")
    state = [f"- Stage: {stage_of(s)}",
             f"- Next: `/expedition discuss {s.release}`, then `{start_cmd}`; "
             + (f"next item {nxt_item}" if nxt_item else "no item is to-do"),
             run_line, writer]
    sp = s.folder / C.STATUS_FILE
    try:
        data = json.loads(C.read(sp)) if sp.is_file() else {}
    except ValueError as e:
        raise Stop(f"{sp} is not JSON: {e}")
    for ep in data.get("epics", []):
        if ep.get("status") in ("in progress", "blocked"):
            how = ep.get("reason") if ep.get("status") == "blocked" else ep.get("step")
            state.append(f"- {ep.get('id')} {ep.get('status')}{f' ({how})' if how else ''}: {ep.get('name', '')}".rstrip(": "))
    for it in talk:
        state.append(f"- In talk: {item_title(Q, it['text']) or it['path'].name}, posted and `to-do`, `{rel(it['path'])}`")
    if not talk:
        state.append("- In talk: no item")
    for block in (held.strip("\n"), w.strip("\n")):  # each its own paragraph, as the lead posts it
        if block.strip():
            state += ["", block]

    if talk:
        second = "Go on with the item in talk: " + ", ".join(item_title(Q, it["text"]) or it["path"].name for it in talk) + "."
    elif nxt_item:
        second = f"Post the next item: {nxt_item}."
    else:
        second = "No item is to-do: ask the owner what comes next."
    voice = os.environ.get("EXPEDITION_VOICE", VOICE)
    starter = ([voice] if voice else []) + [
        f"/expedition discuss {s.release} Read reference/discuss.md, then run {start_cmd} in the same turn."]
    out = [f"# Handoff: lead of {s.release}, {datetime.now():%Y-%m-%d %H:%M}", "", "## State", "", *state]
    if stdin.strip():
        out += ["", "## From the lead", "", stdin.strip("\n")]
    out += ["", "## Next steps", "", f"1. Read `reference/discuss.md` and run `{start_cmd}` in the same turn.",
            f"2. {second}",
            "", "## References", "", f"- Release folder: `{s.folder}`",
            *[f"- {(item_title(Q, it['text']) or it['path'].name).split(' ', 1)[0]}: `{rel(it['path'])}`" for it in talk],
            "", "## Starter prompt", "", *starter]
    return "\n".join(out) + "\n"


def roll_script():
    return os.environ.get("EXPEDITION_ROLLOVER_SH") or str(C.SCRIPTS.parent.parent / "roll-over" / "scripts" / "rollover.sh")


def handoff(s, a):
    Q = C.load("lib/queue")
    facts = []
    for f in a.fact:
        m = FACT_RE.match(f.strip())
        if not m:
            s.parser.error(f'bad --fact "{f}": start it with the item it belongs to, like "Q12: Owner leans to option 2."')
        one_line(f, "--fact")
        if Q.find(s.folder, int(m.group(1)[1:])) is None:
            die(f"{m.group(1)} is not in {s.folder / Q.QUEUE_DIR}; nothing written")
        facts.append((m.group(1), m.group(2)))
    stdin = read_stdin()
    hdir = s.folder / C.HANDOFFS_DIR
    stamp = f"{datetime.now():%Y-%m-%d-%H%M}"
    path, n = hdir / f"handoff-{stamp}.md", 2
    while path.exists():  # a second handoff in the same minute keeps the first
        path, n = hdir / f"handoff-{stamp}-{n}.md", n + 1
    path = path.resolve() if hdir.exists() else path
    msg = f"docs(plan): {s.release} handoff of the lead"
    s.plan(*[s.cmd("queue/item.py", "--fact", q, x) for q, x in facts],
           s.cmd("queue/next.py"), s.cmd("status/waits.py", "--held"), s.cmd("status/waits.py"),
           f"the handoff {path}, by hand", s.cmd("status/sync.py", "--checkpoint", "handoff", "-m", msg),
           f"{roll_script()} --handoff {path}" if a.roll else None)
    for q, x in facts:
        s.script("fact", "queue/item.py", "--fact", q, x, wrote=f"a note of {q}")
    nxt = s.script("next", "queue/next.py")
    held = s.waits("--held")
    w = s.waits()

    def write():  # the text too, so a status file that is not JSON gives the stop lines
        text = handoff_text(s, path, stdin, nxt, held, w)
        hdir.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if C.read(path) != text:
            raise Stop(f"{path} reads back different from what was written")

    s.own_step("handoff", write, wrote=f"the handoff {path}")
    sync = s.script("sync", "status/sync.py", "--checkpoint", "handoff", "-m", msg, wrote="the sync commit")
    emit(str(path), sync, w)
    if not a.roll:
        return
    sh = roll_script()
    if not Path(sh).is_file():
        print(f"No roll over script at {sh}: use the roll-over skill with the handoff {path}.")
        return
    cmd = [sh] if os.access(sh, os.X_OK) else ["bash", sh]
    r = subprocess.run([*cmd, "--handoff", str(path)], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    emit(r.stdout, r.stderr)
    if r.returncode == 3:  # not in a tmux pane: the script printed what to type by hand
        return
    if r.returncode:
        print(f"The roll over did not start ({sh} exit {r.returncode}). The handoff is written: "
              f"use the roll-over skill with {path}.", file=sys.stderr)
        sys.exit(1)


# All LEAD sends of one start share 90 seconds (D83): one send --confirm waits up to 80 seconds
# (run/runner.sh, the waits of send --confirm), start prints its whole output at its end, and a
# shell call is cut at 120 seconds; 90 leaves 30 for the other steps of start.
LEAD_BUDGET = 90
# After a send is ended at the end of its time, its pipes are read this long for its last output.
LEAD_DRAIN = 2


def lead_writers(rows, sid):
    """The window names of the live spec writers in the lines of runner.sh list <release>: kind
    fork (field 8), state not stopped (field 2), status not "dead ..." (field 3), as
    any_live_window reads a row; an entry of the calling session (field 5, its uuid) is left out."""
    names = []
    for line in rows.splitlines():
        f = line.split("\t")
        if len(f) < 8 or f[7] != "fork" or f[1] == "stopped" or f[2].startswith("dead"):
            continue
        if sid and f[4] == sid:
            continue
        names.append(f[0])
    return names


def start(s, a):
    hp = None
    if a.handoff:
        hp = Path(a.handoff).expanduser()
        if not hp.is_file():
            die(f"no handoff at {hp}: give the path that lead/step.py {s.release} handoff printed; no LEAD line sent")
    S = C.load("lib/sessions")
    name = a.lead
    if not name:
        t = S.transcript(os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip())
        name = S.name(t) if t else ""
    sent = ""
    windows = []  # (window name, the address send takes): the runner first, then each spec writer
    deadline = time.monotonic() + LEAD_BUDGET
    if not name:
        sent = (f"No LEAD line sent: the name of this session is not known. Give --from <name>, "
                f"or name it with run/name.py {s.release} lead --apply.")
    else:
        runner = running_runner(registry(), s.release, s.folder)
        if runner:
            windows.append((runner, s.release))
        r = s.runner_run_for(deadline - time.monotonic(), "list", s.release)
        if r is None or r.returncode:
            why = "no answer in time" if r is None else last_line(r).rstrip(".")
            sent = f"No LEAD line sent to the spec writers: {why}. Run run/runner.sh list {s.release}."
        else:
            sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
            windows += [(n, n) for n in lead_writers(r.stdout, sid)]
    line = f"LEAD {name}"
    s.plan(*[s.runner_cmd("send", "--confirm", to, line) for _, to in windows],
           s.cmd("status/waits.py", "--held"), s.cmd("queue/next.py"), s.cmd("status/waits.py"))
    lines = [sent]
    for window, to in windows:
        s.i += 1
        r = s.runner_run_for(deadline - time.monotonic(), "send", "--confirm", to, line)
        s.ran(None)
        if r is not None and not r.returncode:
            lines.append(r.stdout.strip())
            continue
        why = "no answer in time" if r is None else last_line(r).rstrip(".")
        lines.append(f"No LEAD line sent to {window}: {why}. Send it: {s.runner_cmd('send', '--confirm', to, line)}")
    sent = "\n".join(x for x in lines if x)
    watch = watch_line(s)
    if watch:  # a later step that stops the verb still gives the line, in its stop line
        s.warn = f" {watch}"
    held = s.waits("--held")
    nxt = s.script("next", "queue/next.py")
    w = s.waits()
    emit(C.read(hp) if hp else "", sent, watch, held, next_line(nxt, True), news_blocks(s.folder), roll_line(s.release, s.folder), w)


def watch_line(s):
    """The check of the note watcher at the start of a lead session (D67): when runner.sh watch
    status says that none runs and runner.sh list shows a live runner or spec writer window of any
    release, run runner.sh watch start. A watcher with no live window ends at once by itself, so
    none is started then. Exit 0 of watch start says only that the process began, so watch status
    is asked once more right after it, with no wait. That catches a watcher that did not launch or
    ended before the second status; it does not catch one that ends after its first read of the
    registry (rare: list showed a live window). The line for the lead, or "" when nothing was done.
    A call that fails does not stop start: its line says what to run by hand."""
    def call(*args):
        try:
            return s.runner_run(*args)
        except OSError as e:
            return subprocess.CompletedProcess([s.runner, *args], 1, "", f"error: {e}")

    def running(r):
        return not r.returncode and r.stdout.strip().startswith("nudge watcher running")

    def why(r):
        return last_line(r).rstrip(".")

    r = call("watch", "status")
    if r.returncode:
        return f"Note watcher not checked: {why(r)}. Run run/runner.sh watch status."
    if running(r):
        return ""
    r = call("list")
    if r.returncode:
        return f"Note watcher not checked: {why(r)}. Run run/runner.sh list."
    if not any_live_window(r.stdout):
        return ""
    r = call("watch", "start")
    if not r.returncode:
        after = call("watch", "status")
        if after.returncode:
            return f"Note watcher not checked: {why(after)}. Run run/runner.sh watch status."
        if not running(after):
            r = subprocess.CompletedProcess(r.args, 1, "", "the watcher ended at once")
    if r.returncode:
        return f"Note watcher was not running, and it did not start: {why(r)}. Run run/runner.sh watch start."
    return "Note watcher was not running: started."


def any_live_window(listing):
    """True when a line of runner.sh list is a runner or a fork (the spec writer) entry that is not
    stopped and whose window is alive. The fields: name, state, status, window, uuid, started,
    release, kind (and the release folder after them since spec 24); status is "-" for a live fork and for a stopped entry, "dead (...)" for an entry
    whose window is gone."""
    for line in listing.splitlines():
        f = line.split("\t")
        if len(f) < 8 or f[1] == "stopped" or f[2].startswith("dead"):
            continue
        if f[7] in ("runner", "fork"):
            return True
    return False


def news(s, a):
    if not a.add:
        emit(news_blocks(s.folder) or "News: none")
        return
    # --add (D54): one entry of news, each line of each --add a line of it; the runner of a quick
    # iteration stores a look this way. It prints no news and removes none: the lead gets it.
    lines = [l.rstrip() for v in a.add for l in v.replace("\r\n", "\n").split("\n") if l.strip()]
    if not lines:
        s.parser.error('--add needs text, like --add "23-08: your look"')
    if any("\u2014" in l for l in lines):
        die("--add contains an em dash; nothing written")
    entry = {"time": f"{datetime.now():%Y-%m-%d %H:%M}", "lines": lines}
    try:
        news_change(s.folder, lambda entries: (entries + [entry], None))
    except (OSError, Stop) as e:
        die(f"the news is not stored ({e}); nothing else written. Run the command again, or send the lines to the lead")
    print(f"News stored: {s.folder / NEWS_FILE}")


VERBS = {"post": post, "record": record, "compose": compose, "go": go, "done": done, "handoff": handoff, "start": start,
         "news": news}


def build():
    ap = C.Parser(usage="lead/step.py <release> post|record|compose|go|done|handoff|start|news ...",
                  examples=[EXAMPLES[v] for v in VERBS],
                  description="One command for each step of the lead (D49).")
    ap.add_argument("release")
    sub = ap.add_subparsers(dest="verb", metavar="post|record|compose|go|done|handoff|start|news")
    sub.required = True
    subs = {}

    def verb(name, help_):
        p = sub.add_parser(name, usage=USAGES[name], examples=[EXAMPLES[name]], help=help_)
        p.add_argument("--owner")
        p.add_argument("--root", help="repository root (default: found from the cwd)")
        subs[name] = p
        return p

    p = verb("post", "file or store an item")
    p.add_argument("item", nargs="?", metavar="Q<n>")
    p.add_argument("--title")
    p.add_argument("--bullet")
    p.add_argument("--fact", action="append", default=[])
    p.add_argument("--new", action="store_true")
    p.add_argument("--text", action="store_true", help="print the whole item from the file (the word restate)")
    p.add_argument("--full", action="store_true", help=FULL_HELP)

    p = verb("record", "record a decision from an item")
    p.add_argument("item", metavar="Q<n>")
    p.add_argument("--decider", required=True, choices=("you", "lead"))
    p.add_argument("--option")
    p.add_argument("--title")
    p.add_argument("--fact", action="append", default=[])
    p.add_argument("--files")
    p.add_argument("--new-round", action="store_true", help="the first decision of a triage: the next round")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--close", action="store_true")
    g.add_argument("--backlog", action="store_true")
    p.add_argument("--compose", action="store_true")
    p.add_argument("--go", action="store_true")
    p.add_argument("--from", dest="lead")
    p.add_argument("--new", action="store_true")
    p.add_argument("--text", action="store_true", help=TEXT_HELP)
    p.add_argument("--full", action="store_true", help=FULL_HELP)

    p = verb("compose", "start an epic and its spec writer")
    p.add_argument("ids", nargs="+", metavar="D<n>")
    p.add_argument("--epic")
    p.add_argument("--go", action="store_true")
    p.add_argument("--from", dest="lead", required=True)
    p.add_argument("--note")
    p.add_argument("--new", action="store_true")
    p.add_argument("--full", action="store_true", help=FULL_HELP)

    p = verb("go", "the go of an epic")
    p.add_argument("epic", metavar="E<n>")
    p.add_argument("--from", dest="lead", required=True)
    p.add_argument("--new", action="store_true")
    p.add_argument("--text", action="store_true", help=TEXT_HELP)
    p.add_argument("--full", action="store_true", help=FULL_HELP)

    p = verb("done", "the report of a done or blocked epic")
    p.add_argument("epic", metavar="E<n>")
    p.add_argument("--blocked", action="store_true")
    p.add_argument("--news", action="store_true", help="store the report as news for the lead (the runner)")
    p.add_argument("--text", action="store_true", help=TEXT_HELP)
    p.add_argument("--full", action="store_true", help=FULL_HELP)

    p = verb("handoff", "write the handoff of the lead; --roll starts the roll over")
    p.add_argument("--roll", action="store_true")
    p.add_argument("--fact", action="append", default=[], help='"Q<n>: <text>", a point of an item in talk')

    p = verb("start", "the start of a fresh lead")
    p.add_argument("--handoff")
    p.add_argument("--from", dest="lead")

    p = verb("news", "print the news and remove it; --add stores one entry")
    p.add_argument("--add", action="append", default=[], help='a line of news, like "23-08: your look"')
    return ap, subs


def main():
    ap, subs = build()
    a, extra = ap.parse_known_args()
    if extra:
        subs[a.verb].error(f"unrecognized arguments: {' '.join(extra)}")
    if a.verb == "record" and not Q_RE.match(a.item):
        subs["record"].error(f"bad item '{a.item}', expected like Q12")
    if a.verb == "post" and a.item and not Q_RE.match(a.item):
        subs["post"].error(f"bad item '{a.item}', expected like Q12")
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    root = C.repo_root(a.root, a.release)
    owner = C.detect_owner(root, a.owner)
    folder = C.release_folder(root, owner, a.release)
    s = Step(a.verb, a.release, root, folder, owner)
    s.parser = subs[a.verb]
    VERBS[a.verb](s, a)


if __name__ == "__main__":
    main()
