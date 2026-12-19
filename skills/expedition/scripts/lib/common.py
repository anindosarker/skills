#!/usr/bin/env python3
"""Shared helpers of the expedition scripts, one copy each. Library, no CLI.

Every script runs as "python3 -I <script> <release> ...", so plain imports of sibling files do
not work: each script loads this file by its path, then any other script with load("<folder>/<name>")
(for example load("lib/ownership")). A module is loaded once per process.

Holds: the argument parser that prints examples on a usage error (Parser), the release pattern and
the release folder paths, die, the repository root and the owner
lookup, the release folder lookup with its refusals of older formats, spec number order, file
reading, code fences, pipe tables, the .gitignore lines for the status/ renders, the sync commit, the
amend of a merge commit and the count of the plan commits made by hand (D71), the tracker and Deliverables row helpers the spec scripts share, and the planning rules lookup.
"""
import argparse
import collections
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
TEMPLATES = SCRIPTS.parent / "templates"
BOARD = SCRIPTS.parent / "board"  # the status page: dashboard.html with src/

RELEASE_RE = re.compile(r"^v\d+\.\d+\.x$")
SPECS_DIR = "plan/specs"
EPICS_DIR = "plan/epics"
TRACKERS_DIR = "run/trackers"
QUEUE_MD = "queue.md"
QUEUE_DIR = "queue"  # the item files (lib/queue.py)
HANDOFFS_DIR = "run/handoffs"
STATUS_DIR = "status"
INDEX_HTML = "status/index.html"
STATUS_FILE = "status/data/status.json"  # the status store; its "format" is the release's format
# The one format the scripts read (D31). A release of a lower format is refused (release_folder)
# until the migrations of scripts/migrate/ have moved it on.
FORMAT = (2, 3)
LEGACY_OWNERSHIP_MD = "status/ownership.md"
LEGACY_FIX_GLOB = "fix-*-tracker.md"
ROW_RE = re.compile(r"^\|\s*(\d{2}(?:\.\d+)?)\s*\|")
# status/data/ holds renders and the lock, never committed, apart from status.json, the status store.
RENDER_IGNORES = (".ai/plans/*/*/status/index.html", ".ai/plans/*/*/status/data/*",
                  "!.ai/plans/*/*/status/data/status.json")
# A release also has status/src/, the copies of board/src/ that its dashboard page loads (D15): a
# render too. The line is written with page_src=True, by the scripts that write the page.
PAGE_SRC_IGNORE = ".ai/plans/*/*/status/src/"
# The words of status/sync.py --checkpoint (D74): the checkpoints a session makes by itself.
# status/sync.py makes a commit only when the call names one of them; a call without one never
# makes a commit (D75).
CHECKPOINTS = ("handoff", "roll-over", "refused-merge", "owner")
# The subjects of the plan commits the scripts make (hand_commits counts the others): the commit of
# run/go.py ("E<n> go", D82), of a sprints/mark.py verb (the launch commit, the fallback commit of
# the merge, an epic made done), of status/status.py when an epic becomes done, of lead/step.py
# handoff and of status/sync.py --checkpoint ("sync (<word>)", D74). Two subjects stay for the
# commits of the past, which stay in the history of a release: "D<n> recorded", of lead/step.py
# record with --decider you before D82, and "sync", of a status/sync.py call with no checkpoint
# word before D75. The two commits of scripts/migrate/v2.2-v2.3 ("sync before format 2.3",
# "moved to format 2.3") are made by a script too. {release} is the escaped release name.
SCRIPT_SUBJECT = (r"^docs\(plan\): {release} (sync before \S+ launch|\S+ (launch|wait|resume|merge|stop)"
                  r"|(sync before|moved to) format 2\.3"
                  r"|E\d+ go|(milestone|task) \S+ .+|handoff of the lead|D\d+ recorded|sync"
                  r"|sync \((" + "|".join(CHECKPOINTS) + r")\))$")


class Parser(argparse.ArgumentParser):
    """The argument parser of the scripts the lead types (D49): argparse.ArgumentParser with a
    list of example lines. On a usage error (a missing or unknown argument, a bad choice) it
    prints to stderr "error: <what is wrong>", the usage line and one "Example: <line>" for each
    example, and exits with status 2, so the lead does not open the skill text for it. --help and
    a call with correct arguments work as with argparse. The subparsers of a Parser are Parsers
    too: add_parser(name, usage=..., examples=[...])."""

    def __init__(self, *args, examples=(), **kw):
        super().__init__(*args, **kw)
        self.examples = list(examples)

    def error(self, message):
        print(f"error: {message}", file=sys.stderr)
        self.print_usage(sys.stderr)
        for line in self.examples:
            print(f"Example: {line}", file=sys.stderr)
        sys.exit(2)


def load(rel):
    """The module scripts/<rel>.py, loaded by its file path, once per process."""
    name = "expedition_" + rel.replace("/", "_")
    mod = sys.modules.get(name)
    if mod is not None:
        return mod
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{rel}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def skill_version():
    """The skill's version, from the one place that holds it: "version" in the "metadata" block
    of the front matter of SKILL.md."""
    text = (SCRIPTS.parent / "SKILL.md").read_text(encoding="utf-8")
    front = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    m = re.search(r"^metadata:\n(?:[ \t]+.*\n)*?[ \t]+version:[ \t]*\"?([0-9][0-9.]*)\"?[ \t]*$",
                  (front.group(1) + "\n") if front else "", re.M)
    if not m:
        die("SKILL.md has no metadata version in its front matter")
    return m.group(1)


def script(rel):
    """The path of scripts/<rel>, as messages name it."""
    return SCRIPTS / rel


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def repo_root(flag, release, new=False):
    """The repository root every script works in (_repo_root). When its .ai is a symlink (plans
    kept in another folder, for example a notes vault), the root is the folder that holds the
    real .ai, so that git runs in the repository of the plan files and never on a path beyond a
    symbolic link."""
    root = _repo_root(flag, release, new)
    ai = root / ".ai"
    if ai.is_symlink() and ai.is_dir():
        return ai.resolve().parent
    return root


def _repo_root(flag, release, new=False):
    """The repository root every script works in. Order: --root; else the git top level of the
    cwd when it holds .ai/plans/<release>/; else the one direct child folder of the cwd or of
    that top level that holds it. new=True (plan/new_release.py, release not made yet) looks for
    .ai/plans/ instead. Several matches stop with the list. No match falls back to the git top
    level, so the caller's usual error follows."""
    if flag:
        p = Path(flag).resolve()
        if not p.is_dir():
            die(f"root not a folder: {p}")
        return p
    mark = Path(".ai", "plans") if new else Path(".ai", "plans", release)
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        top = Path(out.stdout.strip()) if out.returncode == 0 else None
    except FileNotFoundError:
        top = None
    if top and (top / mark).is_dir():
        return top if new else one_copy(top, mark)
    found = []
    for base in (Path.cwd(), top):
        try:
            kids = sorted(base.iterdir()) if base else []
        except OSError:
            continue
        for d in kids:
            try:
                hit = d.is_dir() and (d / mark).is_dir()
            except OSError:
                hit = False
            if hit and d.resolve() not in found:
                found.append(d.resolve())
    if not found and top:
        # plans in a root folder: a project repo or one of its worktrees sits one or two levels below it
        found = [p for p in list(top.parents)[:2] if (p / mark).is_dir()]
    if len(found) == 1:
        return found[0]
    if found:
        die(f"several folders hold {mark}/; pass --root with one of:\n"
            + "\n".join(f"  {d}" for d in found))
    if top is None:
        die("not inside a git repository")
    return top


def one_copy(top, mark):
    """The checkout whose copy of a release folder the scripts write in, for a release with
    status/data/status.json: every writer must use one copy, also when it is run from a
    milestone worktree that holds a copy of the plan folder. The main checkout's copy when it
    has one; else the copy of the one worktree that holds the scripts' lock file; else top.
    A release made before status.json is read where it is found, as before."""
    if not any((top / mark).glob("*/status/data/status.json")):
        return top
    r = subprocess.run(["git", "-C", str(top), "worktree", "list", "--porcelain"], capture_output=True, text=True)
    wts = [Path(l[len("worktree "):]) for l in r.stdout.splitlines() if l.startswith("worktree ")] if r.returncode == 0 else []
    if not wts or wts[0] == top:
        return top
    if any((wts[0] / mark).glob("*/status/data/status.json")):
        return wts[0]
    held = [w for w in wts if any((w / mark).glob("*/status/data/.ids.lock"))]
    return held[0] if len(held) == 1 else top


def check_name(value, what):
    """value when it is one plain path segment (letters, digits, '.', '_', '-'; not '.' or '..'),
    else die with one line."""
    if not re.fullmatch(r"[A-Za-z0-9._-]+", value or "") or value in (".", ".."):
        die(f"bad {what} '{value}': letters, digits, '.', '_' and '-' only, not '.' or '..'")
    return value


def detect_owner(root, flag):
    if flag:
        return check_name(flag, "owner")
    plans = root / ".ai" / "plans"
    counts = collections.Counter(
        p.name for p in plans.glob("v*.x/*") if p.is_dir()
    )
    if not counts:
        die("no owner found under .ai/plans/v*.x/*/; pass --owner")
    return check_name(counts.most_common(1)[0][0], "owner")


def ignore_renders(folder, page_src=False):
    """Append the status/ render lines to the repo's .gitignore when missing (repo root from
    git rev-parse run in the plan folder). index.html and data/ (and src/ with page_src, a release
    of format 2.2 or later) are regenerated by sprints/swimlanes.py and never committed."""
    r = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True)
    if r.returncode:
        print(f"warning: {folder} is not in a git repo; .gitignore not touched", file=sys.stderr)
        return
    path = Path(r.stdout.strip()) / ".gitignore"
    upgrade_ignore(path, render_ignores(folder, r.stdout.strip(), page_src))
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    have = {l.strip() for l in text.splitlines()}
    missing = [l for l in render_ignores(folder, r.stdout.strip(), page_src) if l not in have]
    if missing:
        sep = "" if not text or text.endswith("\n") else "\n"
        path.write_text(text + sep + "".join(l + "\n" for l in missing), encoding="utf-8")
        print(f"{path}: added {', '.join(missing)}")


def upgrade_ignore(path, lines):
    """Replace every line that ignores a whole status/data/ folder, whatever its prefix, by the
    pair that keeps status.json in git: a file inside an ignored folder cannot be un-ignored."""
    if not path.is_file():
        return
    out, hit = [], False
    for l in path.read_text(encoding="utf-8").splitlines():
        s = l.strip()
        if s.endswith("status/data/") and not s.startswith(("#", "!")):
            hit = True
            pair = [s + "*", "!" + s + "status.json"]
            out += [x for x in pair if x not in out]
        elif not (hit and s in out and s.endswith(("status/data/*", "status/data/status.json"))):
            out.append(l)
    if hit:
        path.write_text("".join(l + "\n" for l in out), encoding="utf-8")


def render_ignores(folder, top, page_src=False):
    """RENDER_IGNORES (and PAGE_SRC_IGNORE with page_src) relative to the repo top level that holds
    the release folder: the same lines when .ai/plans is a plain folder, the link target's path in
    its own repo when it is a link."""
    rel = Path(folder).resolve().parent.parent.relative_to(Path(top).resolve()).as_posix()
    return [l.replace(".ai/plans", rel, 1) for l in RENDER_IGNORES + ((PAGE_SRC_IGNORE,) if page_src else ())]


def ensure_gitignore(folder, page_src=False):
    """Append the status render ignores (and PAGE_SRC_IGNORE with page_src) to the repo's
    .gitignore when missing. plan/new_release.py runs it before ignore_renders, which then finds
    nothing missing. Returns the path of the .gitignore, or None when the folder is in no git
    repo."""
    try:
        root = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None
    gi = Path(root) / ".gitignore"
    lines = render_ignores(folder, root, page_src)
    upgrade_ignore(gi, lines)
    have = gi.read_text().splitlines() if gi.is_file() else []
    missing = [l for l in lines if l not in have]
    if missing:
        with gi.open("a") as f:
            if have and not have[-1].strip() == "":
                f.write("\n")
            f.write("\n".join(missing) + "\n")
    return gi


def older_than_v1(folder):
    """The one refusal line for a folder older than format 1.0 (D31). The skill no longer has a
    migration for it, so the line names no script; c86eacc is the last skill commit that has one."""
    return (f"{folder} is older than format 1.0, and the skill does not support such a folder: "
            f"its migration is only in skill commit c86eacc")


def release_format(folder):
    """The format a release is in: the "format" key of status/data/status.json; "1.0" when the
    file is missing or has no such key (a release of format 1.0 has no status file). A file that
    cannot be parsed ends the script with one line."""
    p = folder / STATUS_FILE
    if not p.is_file():
        return "1.0"
    try:
        data = json.loads(read(p))
    except ValueError as e:
        die(f"{p} is not valid JSON ({e}): look at \"git diff -- {p}\", "
            f"correct the line by hand, then run the call again; nothing was changed")
    return (data.get("format") if isinstance(data, dict) else None) or "1.0"


def version(text):
    """A format or version string as a tuple to compare: "2.2" is (2, 2)."""
    return tuple(int(x) for x in re.findall(r"\d+", text or "")) or (1, 0)


def migration_step(fmt):
    """The migration folder of scripts/migrate/ that moves a release of format fmt one step on:
    v1.0-v2.0 for 1.x, v2.0-v2.1 for 2.0, v2.1-v2.2 for 2.1, v2.2-v2.3 for 2.2."""
    v = version(fmt)
    return ("v1.0-v2.0" if v < (2, 0) else "v2.0-v2.1" if v < (2, 1) else "v2.1-v2.2" if v < (2, 2)
            else "v2.2-v2.3")


def older_format(folder, fmt):
    """The one refusal line for a release of a format lower than FORMAT (D31): the scripts read
    format FORMAT only, and the line names the guide of the next migration step."""
    return (f"{folder} is in format {fmt}, and the scripts read format {'.'.join(map(str, FORMAT))} only: "
            f"move it on with the migrations, next step {SCRIPTS / 'migrate' / migration_step(fmt) / 'README.md'}")


def decisions_board(folder):
    """True when decisions.md of the folder is still the kanban board of format 2.1: the front
    matter names "kanban-plugin", or the first "## " heading is the lane "## To do". A release can
    say format 2.2 in its status file and still keep that board: its decisions are not in
    decisions/ yet."""
    p = folder / "decisions.md"
    if not p.is_file():
        return False
    text = read(p)
    front = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if front and "kanban-plugin" in front.group(1):
        return True
    lane = re.search(r"^## .*$", text, re.M)
    return bool(lane and lane.group(0).strip() == "## To do")


def board_format(folder):
    """The one refusal line for a release of format 2.2 that still keeps the decisions.md board:
    the scripts read decisions files only, and the line names the guide of the step that moves
    the board to decisions/."""
    return (f"{folder} keeps its decisions on the decisions.md board, and the scripts read decisions "
            f"files only: move them with the migrations, next step "
            f"{SCRIPTS / 'migrate' / 'v2.1-v2.2' / 'README.md'}")


def release_folder(root, owner, release):
    """The release folder. A folder older than format 1.0 is refused with one line: it has no
    plan/ folder, or it still has status/ownership.md or free-standing fix trackers. A release of
    a format lower than FORMAT is refused with one line that names the guide of its next migration
    step (older_format). A release that still keeps the decisions.md board is refused the same
    way (board_format). The migrations do not come through here."""
    folder = root / ".ai" / "plans" / release / owner
    if not folder.is_dir():
        die(f"release folder missing: {folder}")
    if not (folder / "plan").is_dir() or (folder / LEGACY_OWNERSHIP_MD).is_file() or legacy_fixes(folder):
        die(older_than_v1(folder))
    fmt = release_format(folder)
    if version(fmt) < FORMAT:
        die(older_format(folder, fmt))
    if decisions_board(folder):
        die(board_format(folder))
    return folder


def find_folder(release, owner=None, root=None):
    """(root, folder) of a release from the --owner and --root flags."""
    r = repo_root(root, release)
    return r, release_folder(r, detect_owner(r, owner), release)


def legacy_fixes(folder):
    """The run/trackers/fix-<slug>-tracker.md files of an unmigrated folder, sorted."""
    return sorted((folder / TRACKERS_DIR).glob(LEGACY_FIX_GLOB))


def lock_file(folder):
    """The release's write lock, status/data/.ids.lock: git-ignored with the rest of status/data,
    which is created here when a fresh clone does not have it yet."""
    data = folder / STATUS_DIR / "data"
    data.mkdir(parents=True, exist_ok=True)
    return data / ".ids.lock"


def num_key(num):
    """Sort key of a spec number ("41", "41.1"); None sorts last."""
    if num is None:
        return (1,)
    return (0,) + tuple(int(x) for x in num.split("."))


def spec_key(num):
    """Sort key of status/report.py and status/progress.py: a spec number, or a key that is not a
    number (a tracker no milestone owns), which sorts after the numbers by its text. Unlike
    num_key it never raises and takes no None."""
    try:
        return (0,) + tuple(int(x) for x in num.split("."))
    except ValueError:
        return (1, num)


def read(p):
    return p.read_text(encoding="utf-8", errors="replace")


def fence_flags(text):
    """Yield (line, inside_fence) for every line; a fence line itself counts as inside."""
    fence = None
    for line in text.splitlines():
        s = line.lstrip()
        m = re.match(r"^(`{3,}|~{3,})", s)
        if m:
            mark = m.group(1)
            if fence is None:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence) and s.strip() == mark:
                fence = None
            yield line, True
            continue
        yield line, fence is not None


def outside_fences(text):
    """Yield (1-based line number, line) for every line outside code fences."""
    for i, (line, inside) in enumerate(fence_flags(text), 1):
        if not inside:
            yield i, line


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def git(root, *args):
    """Run git in root; die with one line on a failure."""
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if r.returncode != 0:
        die(f"git {' '.join(args[:1])} failed: {(r.stderr or r.stdout).strip()}")


def plan_repo(root, paths):
    """(repo, paths) for a commit of plan files: root and the paths as given, or, when
    root/.ai/plans is a link, the repo the link points into and the paths resolved through it."""
    plans = Path(root) / ".ai" / "plans"
    if not plans.is_symlink():
        return Path(root), [str(p) for p in paths]
    r = subprocess.run(["git", "-C", str(plans.resolve()), "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True)
    if r.returncode:
        die(f"{plans} links to {plans.resolve()}, which is not in a git repo")
    return Path(r.stdout.strip()), [str(Path(p).resolve()) for p in paths]


def push_plans(root, repo):
    """Push repo when it is not root (the .ai/plans link target) and has a remote; a failed push
    warns and the commit stays."""
    if Path(repo).resolve() == Path(root).resolve():
        return
    remotes = subprocess.run(["git", "-C", str(repo), "remote"], capture_output=True, text=True).stdout.split()
    if not remotes:
        return
    push = lambda: subprocess.run(["git", "-C", str(repo), "push", "-q", remotes[0], "HEAD"], capture_output=True, text=True)
    r = push()
    if r.returncode:
        # The remote moved (another session pushed): rebase with local edits set aside, then push once more.
        subprocess.run(["git", "-C", str(repo), "pull", "-q", "--rebase", "--autostash"], capture_output=True, text=True)
        r = push()
    if r.returncode:
        print(f"warning: git push in {repo} failed: {(r.stderr or r.stdout).strip()}", file=sys.stderr)


def git_failed(r, what, why=""):
    """The die text of a failed git call. Without why (status/sync.py): the whole git message, as
    before D38. With why (sprints/mark.py launch): why with "{}" filled by one line, the last
    "error:" or "fatal:" line of the message (else its last line): the cause of a failed hook is
    in a later line."""
    if not why:
        return f"{what} failed: {(r.stderr or r.stdout).strip()}"
    lines = [l.strip() for l in (r.stderr or "").splitlines() + (r.stdout or "").splitlines() if l.strip()]
    err = [l for l in lines if l.startswith(("error:", "fatal:"))]
    return why.format(f"{what} failed: {(err or lines or [f'exit {r.returncode}'])[-1]}")


def commit_tree(root, folder, message, why=""):
    """git add and commit every change under folder (changed, new and removed files that git does
    not ignore) in one commit, by that path only: a change outside folder stays as it is. Returns
    False when folder has nothing to commit. Dies on a git failure (git_failed: the git message,
    or one line in the why text). Commits in the repo plan_repo names; pushes only that repo when it is not root
    and has a remote (push_plans). The sync of status/sync.py (D22, D38): no other plan commit."""
    repo, (path,) = plan_repo(root, [folder])
    git_ = lambda *args: subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    r = git_("add", "-A", "--", path)
    if r.returncode:
        die(git_failed(r, "git add", why))
    if not git_("diff", "--cached", "--name-only", "--", path).stdout.strip():
        return False
    r = git_("commit", "-q", "-m", message, "--only", "--", path)
    if r.returncode:
        die(git_failed(r, "git commit", why))
    # The check after the commit: a file written while the commit ran (an edit by hand that takes
    # no lock) is named, and the next sync commits it.
    left = git_("status", "--porcelain", "--", path).stdout.strip()
    if left:
        print(f"warning: {len(left.splitlines())} file(s) under {folder} changed during the commit "
              f"and stay uncommitted, first: {left.splitlines()[0][3:]}; the next sync commits them",
              file=sys.stderr)
    push_plans(root, repo)
    return True


def amend_merge(root, folder, sha):
    """The plan commit of sprints/mark.py merge (D71): put every change under folder (git add -A,
    by that path only) into the merge commit sha with git commit --amend, its subject and both
    parents kept. Amends only when sha is HEAD of the repo plan_repo names, HEAD has two parents
    and no remote branch holds HEAD: a pushed commit is never changed, and nothing is pushed here.
    Returns (the id of the amended commit, ""); ("", "") when folder has nothing to commit; or
    (None, the case) when it did not amend, the case one phrase for the line of the caller, which
    then makes the plan commit of commit_tree. The check after the amend: the new HEAD has the
    same subject and parents, else the amend is undone (git reset --soft, the changes stay)."""
    repo, (path,) = plan_repo(root, [folder])
    g = lambda *args: subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    full = g("rev-parse", "--verify", "-q", f"{sha}^{{commit}}").stdout.strip()
    if not full:
        return None, f"{sha} is not a commit of {repo}, the repository of the release folder"
    head = g("rev-parse", "HEAD").stdout.strip()
    if head != full:
        return None, f"HEAD of {repo} is {head[:len(sha)]}, not the merge commit {sha}"
    parents = g("rev-list", "--parents", "-n", "1", "HEAD").stdout.split()[1:]
    if len(parents) != 2:
        return None, f"{sha} has {len(parents)} parent(s), not the two of a merge commit"
    remote = g("for-each-ref", "--contains", "HEAD", "--format=%(refname:short)", "refs/remotes").stdout.split()
    if remote:
        return None, f"{sha} is on the remote branch {remote[0]} already, and a pushed commit is never changed"
    subject = g("log", "-1", "--format=%s", "HEAD").stdout
    r = g("add", "-A", "--", path)
    if r.returncode:
        return None, git_failed(r, "git add", "{}")
    if not g("diff", "--cached", "--name-only", "--", path).stdout.strip():
        return "", ""
    r = g("commit", "--amend", "--no-edit", "-q", "--only", "--", path)
    if r.returncode:
        return None, git_failed(r, "git commit --amend", "{}")
    new = g("rev-parse", "HEAD").stdout.strip()
    if (g("rev-list", "--parents", "-n", "1", "HEAD").stdout.split()[1:] != parents
            or g("log", "-1", "--format=%s", "HEAD").stdout != subject):
        g("reset", "-q", "--soft", full)
        return None, f"the amended commit {new[:len(sha)]} lost the subject or a parent of {sha}, so the amend was undone"
    return new, ""


def changed_in_git(root, paths):
    """The paths of paths that differ from HEAD or are not in git (git status, by those paths
    only), as git prints them. [] when the repo of the plan folder cannot run git status: a
    release folder in no git repository has nothing to commit."""
    repo, specs = plan_repo(root, paths)
    r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotePath=false", "status", "--porcelain",
                        "--untracked-files=all", "--", *specs], capture_output=True, text=True)
    return [] if r.returncode else [l[3:] for l in r.stdout.splitlines() if l.strip()]


def hand_commits(folder, release, skip=""):
    """The count of the plan commits made by hand since the last merge of a milestone (D71): on
    the first parent line of HEAD of the repo that holds folder, the commits after the last one
    whose subject starts with "merge: " or is the fallback commit of sprints/mark.py merge
    ("docs(plan): <release> <milestone> merge"); skip, a full commit id, is the merge that is being
    marked, which is not that last merge. Counted: a commit with one parent that changes only files
    under folder and whose subject is none a script writes (SCRIPT_SUBJECT). None when folder is in
    no git repository or no merge of a milestone is on that line."""
    folder = Path(folder).resolve()
    r = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if r.returncode:
        return None
    top = Path(r.stdout.strip()).resolve()
    rel = folder.relative_to(top).as_posix() + "/"
    rx = re.escape(release)
    boundary = re.compile(rf"^(merge: |docs\(plan\): {rx} \S+ merge$)")
    script_made = re.compile(SCRIPT_SUBJECT.format(release=rx))
    # The log is read one record at a time and stopped at the last merge: no limit is needed.
    p = subprocess.Popen(["git", "-C", str(top), "-c", "core.quotePath=false", "log", "--first-parent",
                          "--diff-merges=first-parent", "--name-only", "--format=%x1e%H %P%x1f%s", "HEAD"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    count, found, rec = 0, False, None

    def take(rec):
        ids, subject, files = rec
        if len(ids) == 2 and files and all(f.startswith(rel) for f in files) and not script_made.match(subject):
            return 1
        return 0
    try:
        for line in p.stdout:
            line = line.rstrip("\n")
            if line.startswith("\x1e"):
                if rec:
                    count += take(rec)
                ids, _, subject = line[1:].partition("\x1f")
                ids = ids.split()
                if ids[0] != skip and boundary.match(subject):
                    found = True
                    rec = None
                    break
                rec = (ids, subject, [])
            elif line and rec:
                rec[2].append(line)
        else:
            if rec:
                count += take(rec)
    finally:
        p.kill()
        p.wait()
    return count if found else None


def hand_commits_line(folder, release, skip=""):
    """The line of sprints/mark.py launch and merge on the commits made by hand (hand_commits), or
    "" when there are none: a nudge, it blocks nothing."""
    n = hand_commits(folder, release, skip)
    if not n:
        return ""
    return (f"hand-made plan commits since the last merge: {n}; none is needed: the go and the merge "
            "commit take the plan changes, and the launch commits what the builder reads (D71, D82)")


def template(name):
    """templates/<name> as a script writes it into a release: without its "<!-- ... -->" note."""
    path = TEMPLATES / name
    if not path.is_file():
        die(f"bundled template missing: {path}")
    text = re.sub(r"<!--.*?-->\n?", "", path.read_text(encoding="utf-8"), flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", text).rstrip("\n") + "\n"


def tracker_text(num, title):
    """templates/tracker.md with the header filled in. The template holds no "## " section
    (Attention and Notes are optional parts, added when needed); a "## " line, if one is ever
    added, ends the copy."""
    out = []
    for line in template("tracker.md").splitlines():
        if line.startswith("## "):
            break
        if line.startswith("# "):
            line = f"# {num}: {title}, tracker"
        out.append(line)
    return "\n".join(out).rstrip() + "\n"


def insert_row(plan_text, num, row):
    """The plan text with row added to its Deliverables table, in spec number order."""
    lines = plan_text.splitlines(keepends=True)
    try:
        start = next(i for i, l in enumerate(lines) if l.strip() == "## Deliverables")
    except StopIteration:
        die("plan has no ## Deliverables section")
    i = start + 1
    while i < len(lines) and not lines[i].lstrip().startswith("|"):
        if lines[i].startswith("## "):
            die("plan ## Deliverables section has no table")
        i += 1
    if i >= len(lines):
        die("plan ## Deliverables section has no table")
    header = i
    if header + 1 >= len(lines) or not re.match(r"^\|[\s|:-]+\|\s*$", lines[header + 1]):
        die("plan Deliverables table has no separator row")
    end = header + 2
    insert_at = None
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        m = ROW_RE.match(lines[end].lstrip())
        if m:
            if m.group(1) == num:
                die(f"plan already has a row for spec {num}")
            if insert_at is None and num_key(m.group(1)) > num_key(num):
                insert_at = end
        end += 1
    if insert_at is None:
        insert_at = end
    if insert_at > 0 and not lines[insert_at - 1].endswith("\n"):
        lines[insert_at - 1] += "\n"
    lines.insert(insert_at, row + "\n")
    return "".join(lines)


def find_rules(root):
    """Project planning-rules paths (plan/find_rules.py)."""
    return load("plan/find_rules").find_rules(root)
