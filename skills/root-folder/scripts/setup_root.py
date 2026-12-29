#!/usr/bin/env python3
"""Set up the current folder as a root folder around one project.

Usage:
  setup_root.py scan
      Prints JSON: the root name, whether it is a git repo, whether it has a
      remote, the repos inside it and the project repos named in CLAUDE.md.

  setup_root.py apply [--repo NAME ...] [--init] [--plans root|repo] [--plans-repo NAME]
      --repo        a project repo (a subfolder with its own .git). Repeat for
                    several. Not needed on a rerun: read from CLAUDE.md.
      --init        create each --repo that is missing as an empty git repo
                    (branch main, one empty init commit, no remote).
      --plans       root: plans in <root>/.ai/plans/.
                    repo: plans in <repo>/.ai/plans/.
                    Not needed on a rerun.
      --plans-repo  the repo that holds the plans, when --plans repo and
                    there are several project repos.

  Every other repo in the folder is a reference repo: it gets a .gitignore
  line only. Files that exist are kept, never overwritten. The root files are
  committed to the root repo at the end.

Prints one line per action, then "OK" or "ERROR: <reason>" (exit code 1).
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
# The templates are the approved demo roots, verbatim. These are the names
# used in them, replaced on render.
DEMO_REPO = "my-app"
DEMO_ROOT = {"root": "demo-root-plans-in-root", "repo": "demo-root-plans-in-repo"}
TEMPLATE_DIR = {"root": "plans-in-root", "repo": "plans-in-repo"}
SKIP_DIRS = {"tmp"}
READ_FIRST = re.compile(r"^- Read first: @(.+?)/CLAUDE\.md$", re.M)


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


def git(root, *args, check=True):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        fail(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r


def find_repos(root):
    repos = []
    for d in sorted(root.iterdir()):
        if not d.is_dir() or d.name.startswith(".") or d.name in SKIP_DIRS:
            continue
        if d.name.endswith(".worktrees"):
            continue
        if (d / ".git").exists():
            repos.append(d.name)
    return repos


def configured_repos(root):
    f = root / "CLAUDE.md"
    return READ_FIRST.findall(f.read_text()) if f.exists() else []


def scan(root):
    is_git = (root / ".git").exists()
    remotes = git(root, "remote", check=False).stdout.split() if is_git else []
    return {
        "root": root.name,
        "root_is_git": is_git,
        "root_has_remote": bool(remotes),
        "repos": [{"name": r, "has_ai": (root / r / ".ai").exists()} for r in find_repos(root)],
        "configured_repos": configured_repos(root),
    }


def read_template(plans, name):
    path = TEMPLATES / TEMPLATE_DIR[plans] / name
    if not path.exists():
        fail(f"template missing: {path}")
    return path.read_text()


def must_replace(text, old, new, what):
    if old not in text:
        fail(f"template {what} changed: '{old}' not found")
    return text.replace(old, new, 1)


def render_claude(root, repos, plans, plans_repo):
    t = read_template(plans, "CLAUDE.md")
    t = must_replace(t, f"# {DEMO_ROOT[plans]}", f"# {root.name}", "CLAUDE.md")
    t = must_replace(
        t,
        f"- Read first: @{DEMO_REPO}/CLAUDE.md",
        "\n".join(f"- Read first: @{r}/CLAUDE.md" for r in repos),
        "CLAUDE.md",
    )
    worktrees = ", ".join(f"`{r}.worktrees/`" for r in repos)
    t = must_replace(t, f"`{DEMO_REPO}.worktrees/`", worktrees, "CLAUDE.md")
    if plans == "repo" and len(repos) > 1:
        # One repo: plans are where its own CLAUDE.md says. Several: name it.
        t = must_replace(t, ". Throwaway:", f". Plans: `{plans_repo}/.ai/plans/`. Throwaway:", "CLAUDE.md")
    return t


def render_workspace(plans, repos):
    t = read_template(plans, f"{DEMO_ROOT[plans]}.code-workspace")
    line = f'    {{ "name": "{DEMO_REPO}", "path": "{DEMO_REPO}" }},'
    new = "\n".join(f'    {{ "name": "{r}", "path": "{r}" }},' for r in repos)
    return must_replace(t, line, new, "workspace")


def ignore_lines(repos, refs):
    lines = []
    for r in repos:
        lines += [f"{r}/", f"{r}.worktrees/"]
    return lines + [f"{r}/" for r in refs]


def render_gitignore(plans, repos, refs):
    t = read_template(plans, ".gitignore")
    old = f"{DEMO_REPO}/\n{DEMO_REPO}.worktrees/\n"
    return must_replace(t, old, "\n".join(ignore_lines(repos, refs)) + "\n", ".gitignore")


def write_new(path, text, done):
    if path.exists():
        print(f"kept    {path.name}")
        return
    path.write_text(text)
    print(f"created {path.name}")
    done.append(path.name)


def apply(root, args):
    info = scan(root)
    if info["root_has_remote"]:
        fail("this folder is a git repo with a remote: a project repo, not a root folder. Run in the folder around it.")
    found = [r["name"] for r in info["repos"]]
    repos = args.repo or info["configured_repos"]
    if not repos:
        fail(f"no project repo given. Repos found: {', '.join(found) or 'none'}. Pass --repo NAME.")
    missing = [r for r in repos if r not in found]
    if args.init and not args.repo:
        fail("--init needs --repo NAME.")
    if args.init:
        for r in missing:
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._-]*", r) or r in SKIP_DIRS or r.endswith(".worktrees"):
                fail(f"not a usable repo name: {r}")
            if (root / r).exists():
                fail(f"{r} exists but is not a git repo. Ask the user before running git init in it.")
        for r in missing:
            git(root, "init", "-q", "-b", "main", r)
            git(root / r, "commit", "-q", "--allow-empty", "-m", "chore: init")
            print(f"created {r}/ (empty git repo, init commit)")
    elif missing and args.repo:
        fail(f"not a repo in this folder: {', '.join(missing)}. Repos found: {', '.join(found) or 'none'}. Pass --init to create it.")
    else:
        for r in missing:  # named in CLAUDE.md, e.g. the root was moved to a new machine
            print(f"missing {r}/ (named in CLAUDE.md, clone it under this name)")
    refs = [r for r in found if r not in repos]

    plans = args.plans
    claude = root / "CLAUDE.md"
    if not claude.exists() and not plans:
        fail("--plans root|repo is needed on the first run.")
    plans_repo = args.plans_repo or repos[0]
    if plans == "repo" and len(repos) > 1 and not args.plans_repo:
        fail(f"several project repos: pass --plans-repo, one of {', '.join(repos)}.")
    if plans_repo not in repos:
        fail(f"--plans-repo {plans_repo} is not a project repo.")
    tpl = plans or "root"  # on a rerun only .gitignore can change; both templates share it

    changed = []
    if plans:
        write_new(claude, render_claude(root, repos, plans, plans_repo), changed)
    else:
        print("kept    CLAUDE.md")

    workspaces = list(root.glob("*.code-workspace"))
    if workspaces:
        print(f"kept    {workspaces[0].name}")
    else:
        write_new(root / f"{root.name}.code-workspace", render_workspace(tpl, repos), changed)

    gi = root / ".gitignore"
    if gi.exists():
        have = set(gi.read_text().splitlines())
        add = [l for l in ignore_lines(repos, refs) + ["tmp/"] if l not in have]
        if add:
            text = gi.read_text()
            gi.write_text(text + ("" if text.endswith("\n") else "\n") + "\n".join(add) + "\n")
            print(f"updated .gitignore: {', '.join(add)}")
            changed.append(".gitignore")
        else:
            print("kept    .gitignore")
    else:
        write_new(gi, render_gitignore(tpl, repos, refs), changed)

    for d in ["tmp", *(f"{r}.worktrees" for r in repos)]:
        if not (root / d).exists():
            (root / d).mkdir()
            print(f"created {d}/")

    if plans == "root":
        ai = root / ".ai"
        (ai / "plans").mkdir(parents=True, exist_ok=True)
        if not any(p.is_file() for p in ai.rglob("*")):
            (ai / ".gitkeep").touch()
            print("created .ai/.gitkeep")
            changed.append(".ai")
    elif plans == "repo" and not (root / plans_repo).exists():
        print(f"skipped {plans_repo}/.ai/plans/ (repo is missing)")
    elif plans == "repo" and not (root / plans_repo / ".ai").exists():
        (root / plans_repo / ".ai" / "plans").mkdir(parents=True)
        print(f"created {plans_repo}/.ai/plans/ (not committed to {plans_repo})")

    first = not info["root_is_git"]
    if first:
        git(root, "init", "-q")
        print("created root git repo")
    if changed:
        git(root, "add", "--", *changed)
        if git(root, "diff", "--cached", "--quiet", check=False).returncode != 0:
            no_head = git(root, "rev-parse", "-q", "--verify", "HEAD", check=False).returncode != 0
            msg = "chore: root folder setup" if no_head else "chore: update root folder"
            git(root, "commit", "-q", "-m", msg)
            print(f"committed {git(root, 'rev-parse', '--short', 'HEAD').stdout.strip()} {msg}")
    print("OK")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan")
    a = sub.add_parser("apply")
    a.add_argument("--repo", action="append")
    a.add_argument("--init", action="store_true")
    a.add_argument("--plans", choices=["root", "repo"])
    a.add_argument("--plans-repo")
    args = p.parse_args()
    root = Path.cwd()
    if args.cmd == "scan":
        print(json.dumps(scan(root), indent=2))
    else:
        apply(root, args)


if __name__ == "__main__":
    main()
