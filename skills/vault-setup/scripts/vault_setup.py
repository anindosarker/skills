#!/usr/bin/env python3
"""Set up ~/vault, a private GitHub repo for Claude memory, plans and settings.

Usage:
  vault_setup.py check
      Changes nothing. Checks the tools, the GitHub repo and ~/vault, and
      prints the case (new, restore or rerun) and the message for the user.

  vault_setup.py apply --case new|restore|rerun
      Does the work of that case. Run it only after the user said yes to the
      message of check. Every step can run again: work that is done is kept.

Nothing of the user is overwritten or deleted. A file in the way is reported
as "conflict", and the other steps go on.

Prints one line per action, then "OK" or "ERROR: <reason>" (exit code 1).
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
# Name in the vault: name in templates/
FILES = {"README.md": "README.md", "sync.sh": "sync.sh", "redact.py": "redact.py", ".gitignore": "gitignore"}
FOLDERS = ["memory", "plans", "workspaces", "skills", "settings", "notes"]

HOME = Path(os.path.expanduser("~"))
VAULT = HOME / "vault"
CLAUDE = HOME / ".claude"
SETTINGS = CLAUDE / "settings.json"
CLAUDE_MD = CLAUDE / "CLAUDE.md"
VAULT_CLAUDE_MD = VAULT / "settings" / "claude" / "CLAUDE.md"
LINKS = VAULT / "links.txt"
# The name Claude Code gives to a project folder: the path, every other character as "-".
HOME_SLUG = re.sub(r"[^a-zA-Z0-9]", "-", str(HOME))

HOOK = {
    "hooks": [
        {
            "type": "command",
            "command": 'sh "$HOME/vault/sync.sh" >/dev/null 2>&1 || true',
            # Seconds. A sync takes a few; a slow network gets the rest.
            "timeout": 60,
        }
    ]
}


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


def run(*cmd, **kw):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GH_PROMPT_DISABLED": "1"}
    return subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=env, **kw)


def git(*args, check=True):
    r = run("git", "-C", str(VAULT), *args)
    if check and r.returncode != 0:
        fail(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r


def short(path):
    """The path as the user knows it, with ~."""
    try:
        return f"~/{Path(path).relative_to(HOME)}"
    except ValueError:
        return str(path)


# --- look at the machine ---


def check_tools():
    if sys.platform.startswith("win"):
        fail("this skill works on macOS and Linux only.")
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    if config and Path(config).expanduser().resolve() != CLAUDE.resolve():
        fail("CLAUDE_CONFIG_DIR points to another folder. This skill works with ~/.claude only.")
    if not shutil.which("git"):
        fail("git is missing. Install it (macOS: xcode-select --install, Linux: your package manager).")
    if not shutil.which("gh"):
        fail("gh, the GitHub command line, is missing. Install it from https://cli.github.com, then run: gh auth login")
    r = run("gh", "api", "user", "--jq", ".login")
    login = r.stdout.strip()
    if r.returncode != 0 or not login:
        fail("gh is not logged in to GitHub, or there is no network. The user must run: gh auth login")
    for key, example in (("user.name", '"Your Name"'), ("user.email", "you@example.com")):
        if not run("git", "config", "--get", key, cwd=HOME).stdout.strip():
            fail(f"git has no {key}, so it cannot commit. The user must run: git config --global {key} {example}")
    return login


def github_repo(url):
    m = re.match(r"(?:(?:https|ssh|git)://(?:[^/@]*@)?github\.com(?::\d+)?/|(?:[^/@]*@)?github\.com:/?)([^/]+/[^/]+)$", url)
    return re.sub(r"\.git$", "", m.group(1)).lower() if m else None


def look_at_remote(login):
    """Returns none, empty or vault. Stops on a repo that must not be used."""
    r = run("gh", "repo", "view", f"github.com/{login}/vault", "--json", "visibility,isEmpty")
    if r.returncode != 0:
        if "could not resolve to a repository" in r.stderr.lower():
            return "none"
        fail(f"gh could not look for the repo {login}/vault: {r.stderr.strip()}")
    info = json.loads(r.stdout)
    if info["visibility"] != "PRIVATE":
        fail(f"the GitHub repo {login}/vault exists and is {info['visibility']}. A vault must be private. "
             "The user must make it private or rename it.")
    if info["isEmpty"]:
        return "empty"
    r = run("gh", "api", f"repos/{login}/vault/contents", "--jq", ".[].name")
    if r.returncode != 0:
        fail(f"gh could not read the repo {login}/vault: {r.stderr.strip()}")
    if "sync.sh" not in r.stdout.split("\n"):
        fail(f"the GitHub repo {login}/vault exists but is not a vault: it has no sync.sh. The user must rename it.")
    return "vault"


def look_at_folder(login):
    """Returns none or vault. Stops when ~/vault is something else."""
    if not os.path.lexists(VAULT) or (VAULT.is_dir() and not any(VAULT.iterdir())):
        return "none"
    if not VAULT.is_dir() or not (VAULT / ".git").exists():
        fail("~/vault exists and is not a git repo. The user must move or rename it.")
    url = git("config", "--get", "remote.origin.url", check=False).stdout.strip()
    if github_repo(url) != f"{login}/vault".lower():
        fail(f"~/vault is a git repo, but its origin is {github_repo(url) or 'not on GitHub'}, not {login}/vault. "
             "The user must move it, or log in to the right account with: gh auth switch")
    return "vault"


def find_case(login):
    remote, folder = look_at_remote(login), look_at_folder(login)
    if folder == "vault":
        if remote == "none":
            fail(f"~/vault exists, but GitHub has no repo {login}/vault for it. The user must decide what to do with ~/vault.")
        return "rerun", remote
    return ("restore" if remote == "vault" else "new"), remote


def no_double_keys(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("a key is there twice")
    return dict(pairs)


def read_settings():
    if not os.path.lexists(SETTINGS):
        return {}
    try:
        text = SETTINGS.read_text(encoding="utf-8")
        data = json.loads(text, object_pairs_hook=no_double_keys) if text.strip() else {}
    except (OSError, ValueError) as e:
        fail(f"~/.claude/settings.json cannot be read: {e}. The user must fix it first.")
    hooks = data.get("hooks", {}) if isinstance(data, dict) else None
    if not isinstance(hooks, dict) or not isinstance(hooks.get("SessionEnd", []), list):
        fail("~/.claude/settings.json has a form this script does not know. The user must look at its hooks.")
    return data


def has_hook(data):
    return "vault/sync.sh" in json.dumps(data.get("hooks", {}).get("SessionEnd", []))


def memory_folders():
    """Real memory folders of workspaces under the home folder, with files in them."""
    projects = CLAUDE / "projects"
    if not projects.is_dir():
        return []
    return [
        p / "memory"
        for p in sorted(projects.iterdir())
        if (p.name == HOME_SLUG or p.name.startswith(HOME_SLUG + "-"))
        and (p / "memory").is_dir()
        and not (p / "memory").is_symlink()
        and any((p / "memory").iterdir())
    ]


def message(case, remote, data):
    memory = memory_folders()
    own_md = CLAUDE_MD.is_file() and not CLAUDE_MD.is_symlink()
    things = []
    if memory:
        things.append(f"your Claude memory ({len(memory)} workspace{'s' if len(memory) > 1 else ''})")
    if own_md:
        things.append("your global `CLAUDE.md`")
    move = f"move {' and '.join(things)} there, with links in {'their' if memory else 'its'} old place{'s' if memory else ''}"

    if case == "new":
        first = "use your empty **private** GitHub repo `vault`" if remote == "empty" else "create a **private** GitHub repo `vault`"
        steps = [first, "clone it to `~/vault`"]
    elif case == "restore":
        steps = ["clone your vault from GitHub to `~/vault`", "recreate its links in your home folder"]
    else:
        steps = ["add what is missing in `~/vault` and recreate missing links"]
    if things:
        steps.append(move)
    text = steps[0] if len(steps) == 1 else ", ".join(steps[:-1]) + (", and " if len(steps) > 2 else " and ") + steps[-1]
    lines = [f"- I will {text}."]

    agents = "Claude and Codex settings" if (HOME / ".codex").is_dir() else "Claude settings"
    what = f"commits and pushes the vault, including a copy of your {agents} with tokens removed"
    if has_hook(data):
        lines.append(f"- I will run the sync once now. It {what}. The hook that does this after every session is there already.")
    else:
        lines.append(f"- I will add a hook to `~/.claude/settings.json` that {what}, after every session.")
    return lines


def check():
    login = check_tools()
    case, remote = find_case(login)
    data = read_settings()
    print(f"account: {login}")
    print(f"case: {case}")
    if data.get("disableAllHooks"):
        print("note: disableAllHooks is on in ~/.claude/settings.json, so the sync will not run by itself.")
    print("message for the user:")
    print("\n".join(message(case, remote, data)))
    print("OK")


# --- do the work ---


class Work:
    def __init__(self):
        self.conflicts = 0

    def conflict(self, place, here, there):
        self.conflicts += 1
        print(f"conflict {short(place)}\n  here:  {here}\n  vault: {there}")

    def link(self, place, target):
        """Make one link. Nothing that has content is replaced."""
        if not target.exists():
            print(f"skipped {short(place)}: the vault has no {target.relative_to(VAULT)}")
            return
        if place.is_symlink():
            if os.path.realpath(place) == os.path.realpath(target):
                return
            self.conflict(place, f"a link to {os.readlink(place)}", describe(target))
            return
        if place.exists():
            if not place.is_dir() or any(place.iterdir()):
                self.conflict(place, describe(place), describe(target))
                return
            place.rmdir()  # Claude Code makes empty memory folders by itself
        elif not place.parent.is_dir():
            inside_claude = CLAUDE in place.parents
            in_ai_folder = place.parent.name == ".ai" and place.parent.parent.is_dir()
            if not inside_claude and not in_ai_folder:
                print(f"skipped {short(place)}: its folder is not on this machine")
                return
            place.parent.mkdir(parents=True)
        place.symlink_to(target)
        print(f"linked  {short(place)} -> {short(target)}")

    def links(self):
        """Recreate every link of links.txt. Returns the places it lists."""
        places = set()
        if not LINKS.exists():
            return places
        for number, line in enumerate(LINKS.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            place, arrow, target = (part.strip() for part in line.partition(" -> "))
            place = place.replace("{home}", HOME_SLUG)
            place = str(HOME) + place[1:] if place.startswith("~/") else place
            wrong = not arrow or not target or not place.startswith("/") or target.startswith(("/", "~"))
            if wrong or ".." in Path(place).parts + Path(target).parts:
                self.conflicts += 1
                print(f"conflict links.txt line {number} is not \"<place> -> <path in the vault>\": {line}")
                continue
            places.add(Path(place))
            self.link(Path(place), VAULT / target)
        return places

    def claude_md(self, listed):
        """Move a real global CLAUDE.md into the vault. A link stays as it is."""
        if CLAUDE_MD in listed or CLAUDE_MD.is_symlink():
            return
        if VAULT_CLAUDE_MD.exists():
            self.link(CLAUDE_MD, VAULT_CLAUDE_MD)
        elif CLAUDE_MD.is_file():
            VAULT_CLAUDE_MD.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(CLAUDE_MD), str(VAULT_CLAUDE_MD))
            try:
                CLAUDE_MD.symlink_to(VAULT_CLAUDE_MD)
            except OSError as e:
                shutil.move(str(VAULT_CLAUDE_MD), str(CLAUDE_MD))
                fail(f"no link could be made at ~/.claude/CLAUDE.md: {e}. The file is back in its place.")
            print(f"moved   ~/.claude/CLAUDE.md -> {short(VAULT_CLAUDE_MD)}, link in its place")


def describe(path):
    if path.is_dir():
        return f"{short(path)}, a folder with {sum(1 for f in path.rglob('*') if f.is_file())} files"
    return f"{short(path)}, a file of {path.stat().st_size} bytes"


def get_repo(login, case, remote):
    if case == "rerun":
        return
    if remote == "none":
        r = run("gh", "repo", "create", f"{login}/vault", "--private")
        if r.returncode != 0:
            fail(f"gh could not create the repo: {r.stderr.strip()}")
        print(f"created private GitHub repo {login}/vault")
    r = run("gh", "repo", "clone", f"{login}/vault", str(VAULT))
    if r.returncode != 0:
        fail(f"gh could not clone {login}/vault: {r.stderr.strip()}")
    print(f"cloned  {login}/vault to ~/vault")
    if git("rev-parse", "-q", "--verify", "HEAD", check=False).returncode != 0:
        git("symbolic-ref", "HEAD", "refs/heads/main")
    if git("config", "--get", "remote.origin.url").stdout.startswith("https://"):
        # Push with the login of gh. Set for this repo only: the global git config stays.
        key = "credential.https://github.com.helper"
        git("config", "--add", key, "")
        git("config", "--add", key, "!gh auth git-credential")
    if case == "restore":
        keep_old_settings()


def keep_old_settings():
    """The first sync replaces the settings copies by those of this machine. Keep the old ones."""
    for agent in ("claude", "codex"):
        for copy in sorted((VAULT / "settings" / agent).glob("*")):
            if copy.suffix in (".json", ".toml") and copy.is_file():
                old = VAULT / "settings" / "previous" / agent / copy.name
                old.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(copy, old)
                print(f"kept    the settings of the last machine: {short(old)}")


def add_files():
    for folder in FOLDERS:
        (VAULT / folder).mkdir(exist_ok=True)
    for name, template in FILES.items():
        path = VAULT / name
        text = (TEMPLATES / template).read_text(encoding="utf-8")
        if not os.path.lexists(path):
            path.write_text(text, encoding="utf-8")
            print(f"created {short(path)}")
        elif name in ("sync.sh", "redact.py") and path.read_text(encoding="utf-8") != text:
            print(f"kept    {short(path)}, it differs from the version of this skill: {TEMPLATES / template}")


def add_hook():
    data = read_settings()
    if has_hook(data):
        print("kept    the hook in ~/.claude/settings.json")
        return
    CLAUDE.mkdir(exist_ok=True)
    path = Path(os.path.realpath(SETTINGS))  # settings.json can be a link, for example to dotfiles
    mode = 0o600
    if path.exists():
        backup = CLAUDE / f"settings.json.backup-{time.strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(path, backup)
        mode = path.stat().st_mode & 0o777
        print(f"backup  {short(backup)}")
    data.setdefault("hooks", {}).setdefault("SessionEnd", []).insert(0, HOOK)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".settings-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    os.chmod(temp, mode)
    os.replace(temp, path)
    print("added   the SessionEnd hook to ~/.claude/settings.json")


def sync():
    before = git("rev-parse", "-q", "--verify", "HEAD", check=False).stdout
    waiting = len(memory_folders())
    r = run("sh", str(VAULT / "sync.sh"), cwd=HOME)
    moved = waiting - len(memory_folders())
    if moved > 0:
        print(f"moved   {moved} memory folder(s) into the vault, links in their places")
    if r.returncode != 0:
        return f"the sync had a problem, see ~/vault/SYNC-PROBLEM.txt:\n{r.stderr.strip()}"
    head = git("rev-parse", "HEAD").stdout
    branch = git("symbolic-ref", "--short", "HEAD").stdout.strip()
    if git("rev-parse", f"refs/remotes/origin/{branch}").stdout != head:
        return "the sync ended, but GitHub does not have the last commit. Run: sh ~/vault/sync.sh"
    print("synced  the vault is on GitHub" + ("" if head != before else ", nothing was new"))
    return None


def apply(wanted):
    login = check_tools()
    case, remote = find_case(login)
    # rerun after new or restore: an earlier run stopped half way, this one goes on.
    if case not in (wanted, "rerun"):
        fail(f"the case is now {case}, not {wanted}. Run check again and show the user the new message.")
    read_settings()  # stop on a broken file before the first change
    get_repo(login, case, remote)
    add_files()
    if "redact.py" not in (VAULT / "sync.sh").read_text(encoding="utf-8"):
        fail("~/vault/sync.sh is an old version that does not remove every token and does not check that the repo "
             f"is private. Ask the user to replace it: cp {TEMPLATES / 'sync.sh'} ~/vault/sync.sh")
    work = Work()
    work.claude_md(work.links())
    add_hook()
    errors = [sync()]
    if work.conflicts:
        errors.append(f"{work.conflicts} conflict(s), listed above. Both sides are untouched. "
                      "The user must choose for each one, then run this again.")
    if any(errors):
        fail("\n".join(e for e in errors if e))
    print("OK")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    a = sub.add_parser("apply")
    a.add_argument("--case", required=True, choices=["new", "restore", "rerun"])
    args = p.parse_args()
    try:
        if args.cmd == "check":
            check()
        else:
            apply(args.case)
    except OSError as e:
        fail(f"{e}. Fix this, then run it again: work that is done is kept.")


if __name__ == "__main__":
    main()
