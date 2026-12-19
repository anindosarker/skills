#!/usr/bin/env python3
"""Run every go step of an epic, in order, as one command (SKILL.md stage 1, On go).

Usage: python3 -I run/go.py <release> E<n> --from <lead session name> [--owner X] [--root PATH]

Steps, each passed over when already done, so a rerun after a failure picks up where it stopped
(the summary line names them in its last list):

1. tag: epics/tag.py <release> E<n> <specs>: "- Epic: E<n>" in each spec, "epic: E<n>" in each
   decision file (the decision in progress), E<n> in the Deliverables rows, "starts:" in the epic
   file. The epic's specs: its tagged specs, the Spec column of its table, and (before the starts
   line has a value) every untagged spec citing one of its decisions. The decisions are the
   Decision column of its table; the go fails when one of them is cited by no spec of the epic.
   Done when every spec and decision carries E<n> and starts has a value.
2. grid: sprints/refresh.py (the placement in status/data/status.json, the epic files' Sprint
   column, the decision files, the page data). Done when every milestone of the epic's specs has
   a "sprint" in status/data/status.json and the step is recorded in status/data/go.log: the tag
   step already stores the sprints.
3. epic file: the final table (the epics/table.py fill, the Sprint column from the grid).
4. close writer: runner.sh stop "<release> specs E<n>". Passed over when runner.sh list <release>
   shows that window stopped; a window runner.sh list <release> does not list at all leaves nothing
   to close (a spec writer of the same release name in another release folder is not listed).
5. next epic: epics/new.py <release> E<n+1>, when that file does not exist.
6. commit: one commit of the release folder, "docs(plan): <release> E<n> go" (D82, lib/status.py
   sync_commit under the lock lib/common.py lock_file): the new plan, every decision of the
   assign, the tags, the epic files (the next one too) and status/data/status.json. Passed over
   when the folder has nothing to commit, and after the RUN line was sent (the plan the runner
   has is in git then). A commit that git refuses stops the go at step 6 with one line, and the
   next call makes it. With the plans outside the repository of the code, the commit is in the
   repository of the plans, as every sync. It comes before the RUN line because the runner
   launches the first milestone as soon as it has the line: a later commit would race with the
   commit of that launch, and the branch of the milestone starts from the commit of the go.
7. run: runner.sh start <release> --from <lead> when runner.sh list <release> shows no live runner
   of the release folder of the call (a runner of the same release name in another release folder
   does not count; spec 24, module 1.6.5), then runner.sh send --confirm <release> "RUN E<n> <release folder> epic <release
   folder>/plan/epics/E<n>.md from <lead>" (<release folder> relative to the repository). The
   send waits until the runner's window takes input and exits 0 only when the line is in the
   runner's transcript (it types the line a second time when needed, D19); only then is the
   step recorded. A send that fails stops the go at step 7, and the next call does it again. A
   call after the line was sent sends no second line.

The commit of step 6 is the one plan commit of the go. The launch of a milestone after it makes
no commit; it makes one only when the spec, a task file, the tracker or process.md changed after
the go (sprints/mark.py ... launch, "docs(plan): <release> sync before <milestone> launch").

Steps 2, 4 and 7 have no trace in the plan files: each is recorded in status/data/go.log (a
git-ignored script output, like the page data) once it succeeds, and a rerun passes over a step
recorded there. On the first failure it prints one line naming the step, runs nothing after it
and exits 1. On success it prints one summary line.

runner.sh is scripts/run/runner.sh beside this file, or the path in the environment variable
EXPEDITION_RUNNER_SH (tests point it at a stub).
"""
import contextlib
import datetime
import fcntl
import importlib.util
import io
import os
import re
import subprocess
import sys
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
HERE = Path(__file__).resolve().parent
GO_LOG = "status/data/go.log"


class StepFailed(Exception):
    pass


die = C.die


def last_line(r):
    lines = [l for l in (r.stderr or "").splitlines() + (r.stdout or "").splitlines() if l.strip()]
    err = [l for l in lines if l.startswith("error:")]
    return (err or lines or [f"exit {r.returncode}"])[-1].removeprefix("error: ")


class Go:
    def __init__(self, root, folder, release, owner, n, lead):
        self.root, self.folder, self.release, self.owner = root, folder, release, owner
        self.n, self.lead = n, lead
        self.own = C.load("lib/ownership")
        self.path = self.own.epic_path(folder, n)
        self.runner = os.environ.get("EXPEDITION_RUNNER_SH") or str(HERE / "runner.sh")
        self.ran, self.passed = [], []

    # helpers
    def script(self, name, *args):
        r = subprocess.run([sys.executable, "-I", str(C.SCRIPTS / name), self.release, *args,
                            "--owner", self.owner, "--root", str(self.root)],
                           capture_output=True, text=True)
        if r.returncode:
            raise StepFailed(f"{name}: {last_line(r)}")
        return r.stdout

    def runner_sh(self, *args, check=True):
        cmd = [self.runner, *args] if os.access(self.runner, os.X_OK) else ["bash", self.runner, *args]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if check and r.returncode:
            raise StepFailed(f"runner.sh {args[0]}: {last_line(r)}")
        return r

    def logged(self, what):
        p = self.folder / GO_LOG
        return p.is_file() and f"E{self.n} {what}" in {" ".join(l.split()[:2]) for l in p.read_text().splitlines()}

    def log(self, what):
        p = self.folder / GO_LOG
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(f"E{self.n} {what} {datetime.datetime.now():%Y-%m-%d %H:%M}\n")

    def runner_list(self):
        # runner.sh list <release>: only the entries of the release folder of the call, so a
        # runner or spec writer of another project with the same release name is never seen.
        # The one line "no runners of ..." has fewer than three cells and gives no row.
        rows = []
        for line in self.runner_sh("list", self.release).stdout.splitlines():
            cells = line.split("\t")
            if len(cells) >= 3:
                rows.append({"name": cells[0], "state": cells[1], "status": cells[2],
                             "release": cells[6] if len(cells) > 7 else "", "kind": cells[7] if len(cells) > 7 else ""})
        return rows

    # state
    def text(self):
        return self.own.read(self.path)

    def specs(self):
        own, text = self.own, self.text()
        decisions = own.epic_decision_ids(self.folder, text)
        specs, _ = own.epic_specs(self.folder, self.n, decisions)
        rows, _ = own.read_table(text)
        eps = own.spec_epics(self.folder)
        extra = {r["spec"] for r in rows or [] if r["spec"] in eps and eps[r["spec"]][0] in (None, self.n)}
        return sorted(set(specs) | extra, key=own.num_key), decisions

    def milestones_of(self, specs):
        comp = self.own.compute(self.folder)
        if comp["errors"]:
            raise StepFailed(comp["errors"][0])
        return [m for m in comp["milestones"] if m["spec"] in specs]

    # steps
    def step_tag(self):
        own = self.own
        specs, decisions = self.specs()
        if not decisions:
            raise StepFailed(f"{self.path.name} has no decision in its Ownership table")
        if not specs:
            raise StepFailed("no spec cites a decision of the epic")
        files = dict(own.spec_files(self.folder))
        cited = set().union(*(own.spec_cites(files[s]) for s in specs))
        lost = [d for d in decisions if d not in cited]
        if lost:
            raise StepFailed(f"{', '.join(f'D{d}' for d in lost)} cited by no spec of the epic")
        tags = own.read_tags(self.folder)
        starts = own.epic_starts(self.folder).get(self.n)
        if (all(own.spec_epic(files[s]) == self.n for s in specs)
                and all(tags.get(d, {}).get("epic") == self.n for d in decisions)
                and own.SPRINT_VALUE_RE.match(starts or "")):
            return False
        self.script("epics/tag.py", f"E{self.n}", *specs)
        return True

    def step_grid(self):
        specs, _ = self.specs()
        have = self.own.grid_columns(self.folder)
        placed = all(m["name"] in have for m in self.milestones_of(specs))
        # The status chain of the tag step already stores a sprint for each milestone, so a
        # sprint does not show that the refresh chain ran; go.log does.
        if placed and self.logged("grid"):
            return False
        self.script("sprints/refresh.py")
        self.log("grid")
        return True

    def step_epic_file(self):
        before = self.text()
        try:
            self.own.fill_epic(self.folder, self.n, quiet=True)
        except SystemExit:
            raise StepFailed("epics/table.py failed")
        # Ran when the fill changed the epic file; a rerun after it passes over it.
        return self.text() != before

    def step_close(self):
        if self.logged("stop"):
            return False
        window = f"{self.release} specs E{self.n}"
        entry = next((r for r in self.runner_list() if r["name"] == window), None)
        if entry and entry["state"] == "stopped":
            self.log("stop")
            return False
        r = self.runner_sh("stop", window, check=False)
        if r.returncode and entry:
            raise StepFailed(f"runner.sh stop: {last_line(r)}")
        self.log("stop")
        return True

    def step_run(self):
        if self.logged("run"):
            return False
        pat = re.compile(rf"^(?:{re.escape(self.release)} runner\d+|runner-{re.escape(self.release)})$")
        live = [r for r in self.runner_list()
                if (pat.match(r["name"]) or (r["release"] == self.release and r["kind"] == "runner"))
                and r["state"] != "stopped" and not r["status"].startswith("dead")]
        if not live:
            self.runner_sh("start", self.release, "--from", self.lead)
        rel = self.folder.relative_to(self.root).as_posix()
        line = f"RUN E{self.n} {rel} epic {rel}/{self.own.EPICS_DIR}/E{self.n}.md from {self.lead}"
        # --confirm: the call exits 0 only when the line is in the runner's transcript, so the
        # step is recorded only for a runner that has the line.
        self.runner_sh("send", "--confirm", self.release, line)
        self.log("run")
        return True

    def step_next(self):
        if self.own.epic_path(self.folder, self.n + 1).exists():
            return False
        self.script("epics/new.py", f"E{self.n + 1}")
        return True

    def step_commit(self):
        # After the RUN line the plan the runner has is in git: a later call makes no commit.
        if self.logged("run"):
            return False
        st = C.load("lib/status")
        err = io.StringIO()
        try:
            # sync_commit expects the lock of its caller. Its stderr is caught: a git failure
            # ends it with one "error:" line (C.die), which becomes the one stop line of the step.
            with open(C.lock_file(self.folder), "a") as lock, contextlib.redirect_stderr(err):
                fcntl.flock(lock, fcntl.LOCK_EX)
                made = st.sync_commit(self.root, self.folder, f"docs(plan): {self.release} E{self.n} go", why="{}")
        except SystemExit:
            lines = [l for l in err.getvalue().splitlines() if l.strip()]
            fail = [l for l in lines if l.startswith("error:")]
            raise StepFailed((fail or lines or ["git commit failed"])[-1].removeprefix("error: "))
        if err.getvalue().strip():
            sys.stderr.write(err.getvalue())  # a warning of the commit, such as a file written during it
        return made

    # The next epic file is written before the commit, so the commit takes it; the commit comes
    # before the RUN line (step_commit).
    STEPS = [("tag", "step_tag"), ("grid", "step_grid"), ("epic file", "step_epic_file"),
             ("close writer", "step_close"), ("next epic", "step_next"),
             ("commit", "step_commit"), ("run", "step_run")]

    def run(self):
        if not self.path.is_file():
            print(f"go E{self.n} stopped at step 1 (tag): {self.path} missing", file=sys.stderr)
            sys.exit(1)
        for i, (name, fn) in enumerate(self.STEPS, 1):
            try:
                did = getattr(self, fn)()
            except StepFailed as e:
                print(f"go E{self.n} stopped at step {i} ({name}): {e}", file=sys.stderr)
                sys.exit(1)
            (self.ran if did else self.passed).append(name)
        specs, _ = self.specs()
        rows, _ = self.own.read_table(self.text())
        cols = [int(c) for r in rows or [] for c in re.findall(r"S(\d+)", r["sprint"])]
        span = self.own.sprint_text([min(cols), max(cols)]) if cols else "none"
        starts = self.own.epic_starts(self.folder).get(self.n)
        print(f"E{self.n} go: specs {', '.join(specs)}; Starts {starts}; sprints {span}; "
              f"RUN sent; next epic file E{self.n + 1}.md; ran: {', '.join(self.ran) or 'none'}; "
              f"skipped: {', '.join(self.passed) or 'none'}")


# The example lines a usage error prints (lib/common.py Parser), from reference/scripts.md.
EXAMPLES = [
    "run/go.py v0.9.x E3 --from Exp-0.9-L1",
]


def main():
    ap = C.Parser(examples=EXAMPLES, usage="run/go.py <release> E<n> --from <lead session name> [--owner X] [--root PATH]")
    ap.add_argument("release")
    ap.add_argument("epic")
    ap.add_argument("--from", dest="lead", required=True)
    ap.add_argument("--owner")
    ap.add_argument("--root", help="repository root (default: found from the cwd)")
    a = ap.parse_args()
    if not C.RELEASE_RE.match(a.release):
        die(f"bad release '{a.release}', expected like v0.9.x")
    m = re.match(r"^E(\d+)$", a.epic)
    if not m:
        die(f"bad epic '{a.epic}', expected like E12")
    own = C.load("lib/ownership")
    root = own.repo_root(a.root, a.release)
    owner = own.detect_owner(root, a.owner)
    folder = own.release_folder(root, owner, a.release)
    Go(root, folder, a.release, owner, int(m.group(1)), a.lead).run()


if __name__ == "__main__":
    main()
