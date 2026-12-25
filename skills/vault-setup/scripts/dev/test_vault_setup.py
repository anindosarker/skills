#!/usr/bin/env python3
"""Tests of the vault-setup skill, for people who change it.

Usage: python3 test_vault_setup.py

Each test has its own temporary home folder, a stand-in for gh and a local bare
repo in the place of GitHub. The real home folder, gh and GitHub are not used.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
SETUP = SKILL / "scripts" / "vault_setup.py"
REDACT = SKILL / "templates" / "redact.py"

# The stand-in for gh. $STUB holds remote.git (the repo), visibility and, on wish, broken.
GH = f"""#!{sys.executable}
import os, pathlib, subprocess, sys
stub = pathlib.Path(os.environ["STUB"])
args = sys.argv[1:]
remote = stub / "remote.git"
if (stub / "broken").exists():
    sys.exit("error connecting to api.github.com")
def empty():
    return subprocess.run(["git", "-C", str(remote), "rev-parse", "-q", "--verify", "main"], capture_output=True).returncode != 0
if args[:2] == ["api", "user"]:
    print("ann")
elif args[:2] == ["repo", "view"]:
    if not remote.exists():
        sys.exit("GraphQL: Could not resolve to a Repository with the name 'ann/vault'. (repository)")
    seen = (stub / "visibility").read_text()
    print(seen if "--jq" in args else '{{"visibility": "%s", "isEmpty": %s}}' % (seen, str(empty()).lower()))
elif args[0] == "api" and args[1].endswith("/contents"):
    sys.exit(subprocess.run(["git", "-C", str(remote), "ls-tree", "--name-only", "main"]).returncode)
elif args[:2] == ["repo", "create"]:
    assert "--private" in args
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    (stub / "visibility").write_text("PRIVATE")
elif args[:2] == ["repo", "clone"]:
    sys.exit(subprocess.run(["git", "clone", "-q", "https://github.com/ann/vault.git", args[3]]).returncode)
else:
    sys.exit("gh stand-in: unknown call " + " ".join(args))
"""

FAKE = {  # made-up values in the format of real tokens, put together here so that no scanner reports them
    "github": "ghp_" + "a1B2c3D4e5" * 4,
    "anthropic": "sk-ant-" + "api03-Zz9Yy8Xx7Ww6",
    "plain": "hunter2-correct-horse",
}


class Case(unittest.TestCase):
    def setUp(self):
        self.root = Path(os.path.realpath(tempfile.mkdtemp(prefix="vault-setup-test-")))
        self.addCleanup(shutil.rmtree, self.root)
        self.stub = self.root / "stub"
        (self.stub / "bin").mkdir(parents=True)
        gh = self.stub / "bin" / "gh"
        gh.write_text(GH)
        gh.chmod(0o755)
        self.home = self.new_home("Ann Lee.x")

    def new_home(self, name):
        home = self.root / name
        (home / ".claude" / "projects").mkdir(parents=True)
        (home / ".gitconfig").write_text(
            "[user]\n\tname = Ann\n\temail = ann@example.com\n"
            f'[url "{self.stub}/remote.git"]\n\tinsteadOf = https://github.com/ann/vault.git\n'
        )
        return home

    def env(self, home=None):
        home = home or self.home
        return {
            "HOME": str(home),
            "PATH": f"{self.stub / 'bin'}:{Path(sys.executable).parent}:/usr/bin:/bin",
            "STUB": str(self.stub),
            "GIT_CONFIG_NOSYSTEM": "1",
            "LANG": "en_US.UTF-8",
        }

    def cmd(self, *args, home=None, cwd=None):
        return subprocess.run(args, env=self.env(home), cwd=cwd or home or self.home, capture_output=True, text=True)

    def setup(self, *args, home=None, ok=True):
        r = self.cmd(sys.executable, str(SETUP), *args, home=home)
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode == 0, ok, out)
        self.assertRegex(out, r"\nOK\n\Z" if ok else r"(?m)^ERROR: ")
        return out

    def sync(self, home=None, cwd=None, ok=True):
        r = self.cmd("sh", str((home or self.home) / "vault/sync.sh"), home=home, cwd=cwd)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r.stderr

    def git(self, *args, home=None):
        r = self.cmd("git", "-C", str((home or self.home) / "vault"), *args, home=home)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def remote(self, *args):
        r = self.cmd("git", "-C", str(self.stub / "remote.git"), *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def memory(self, path, text="a fact", home=None):
        """The memory folder of the workspace <home>/<path>."""
        home = home or self.home
        slug = re.sub(r"[^a-zA-Z0-9]", "-", str(home / path if path else home))
        folder = home / ".claude" / "projects" / slug / "memory"
        folder.mkdir(parents=True)
        if text:
            (folder / "MEMORY.md").write_text(text)
        return folder

    def snapshot(self, folder):
        return {
            str(p.relative_to(folder)): os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None
            for p in folder.rglob("*")
            if ".git" not in p.relative_to(folder).parts
        }


class NewVault(Case):
    def test_new_vault_and_rerun(self):
        app = self.memory("code/my app.v2")
        home = self.memory("", "home fact")
        empty = self.memory("code/empty", None)
        md = self.home / ".claude/CLAUDE.md"
        md.write_text("my rules")
        out = self.setup("check")
        self.assertIn("case: new", out)
        self.assertIn("I will create a **private** GitHub repo `vault`, clone it to `~/vault`, and move your Claude "
                      "memory (2 workspaces) and your global `CLAUDE.md` there, with links in their old places.", out)
        self.assertIn("I will add a hook", out)
        self.assertFalse((self.home / "vault").exists())

        self.setup("apply", "--case", "new")
        vault = self.home / "vault"
        self.assertEqual(os.readlink(app), str(vault / "memory/code-my-app-v2"))
        self.assertEqual(os.readlink(home), str(vault / "memory/home"))
        self.assertEqual((home / "MEMORY.md").read_text(), "home fact")
        self.assertFalse(empty.is_symlink())
        self.assertEqual(os.readlink(md), str(vault / "settings/claude/CLAUDE.md"))
        self.assertEqual(md.read_text(), "my rules")
        links = (vault / "links.txt").read_text()
        self.assertIn("~/.claude/projects/{home}-code-my-app-v2/memory -> memory/code-my-app-v2\n", links)
        self.assertIn("~/.claude/projects/{home}/memory -> memory/home\n", links)
        self.assertIn("~/.claude/CLAUDE.md -> settings/claude/CLAUDE.md\n", links)
        self.assertNotIn(str(self.home), links)
        files = self.remote("ls-tree", "-r", "--name-only", "main").split("\n")
        for f in ("README.md", "sync.sh", "redact.py", ".gitignore", "links.txt", "memory/home/MEMORY.md"):
            self.assertIn(f, files)
        self.assertEqual(self.git("status", "--porcelain"), "")

        before, head = self.snapshot(self.home), self.git("rev-parse", "HEAD")
        out = self.setup("check")
        self.assertIn("case: rerun", out)
        self.assertNotIn("I will add a hook", out)
        self.setup("apply", "--case", "rerun")
        self.assertEqual(self.snapshot(self.home), before)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)

    def test_claude_md_symlink_stays(self):
        rules = self.home / "dotfiles.md"
        rules.write_text("rules")
        md = self.home / ".claude/CLAUDE.md"
        md.symlink_to(rules)
        self.assertNotIn("CLAUDE.md", self.setup("check"))
        self.setup("apply", "--case", "new")
        self.assertEqual(os.readlink(md), str(rules))
        self.assertFalse((self.home / "vault/settings/claude/CLAUDE.md").exists())

    def test_claude_md_missing(self):
        self.setup("apply", "--case", "new")
        self.assertFalse(os.path.lexists(self.home / ".claude/CLAUDE.md"))
        self.assertTrue((self.home / ".claude/settings.json").exists())

    def test_existing_settings_kept(self):
        settings = self.home / ".claude/settings.json"
        old = {"model": "opus", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "beep"}]}],
                                          "SessionEnd": [{"hooks": [{"type": "command", "command": "bye é"}]}]}, "z": 1}
        settings.write_text(json.dumps(old))
        self.setup("apply", "--case", "new")
        self.setup("apply", "--case", "rerun")
        new = json.loads(settings.read_text())
        self.assertEqual(len(new["hooks"]["SessionEnd"]), 2)
        self.assertIn("vault/sync.sh", new["hooks"]["SessionEnd"].pop(0)["hooks"][0]["command"])
        self.assertEqual(new, old)
        backups = list((self.home / ".claude").glob("settings.json.backup-*"))
        self.assertEqual([json.loads(b.read_text()) for b in backups], [old])

    def test_broken_settings_stop_before_any_change(self):
        (self.home / ".claude/settings.json").write_text("{ // no json")
        self.setup("apply", "--case", "new", ok=False)
        self.assertFalse((self.home / "vault").exists())
        self.assertFalse((self.stub / "remote.git").exists())

    def test_settings_link_stays_a_link(self):
        real = self.home / "dot.json"
        real.write_text("{}")
        (self.home / ".claude/settings.json").symlink_to(real)
        self.setup("apply", "--case", "new")
        self.assertTrue((self.home / ".claude/settings.json").is_symlink())
        self.assertIn("sync.sh", real.read_text())

    def test_foreign_vault_folder_stops(self):
        (self.home / "vault").mkdir()
        (self.home / "vault/passwords.kdbx").write_text("x")
        self.assertIn("not a git repo", self.setup("check", ok=False))
        self.cmd("git", "init", "-q", str(self.home / "vault"))
        self.assertIn("origin", self.setup("check", ok=False))

    def test_public_or_unknown_repo_stops(self):
        self.cmd("git", "init", "-q", "--bare", "-b", "main", str(self.stub / "remote.git"))
        (self.stub / "visibility").write_text("PUBLIC")
        self.assertIn("must be private", self.setup("check", ok=False))
        (self.stub / "broken").touch()
        self.assertIn("gh auth login", self.setup("check", ok=False))


class Restore(Case):
    def setUp(self):
        super().setUp()
        self.memory("code/my app.v2", "app fact")
        self.memory("", "home fact")
        (self.home / ".claude/CLAUDE.md").write_text("my rules")
        (self.home / ".claude/settings.json").write_text('{"model": "opus"}')
        self.setup("apply", "--case", "new")
        vault = self.home / "vault"
        # plans and a workspace file, moved in the way the README of the vault says
        ws = self.home / "code/my app.v2"
        (ws / ".ai").mkdir(parents=True)
        (vault / "plans/app").mkdir(parents=True)
        (vault / "plans/app/plan.md").write_text("plan")
        (ws / ".ai/plans").symlink_to(vault / "plans/app")
        (vault / "workspaces/app").mkdir(parents=True)
        (vault / "workspaces/app/CLAUDE.md").write_text("app rules")
        (ws / "CLAUDE.md").symlink_to(vault / "workspaces/app/CLAUDE.md")
        with open(vault / "links.txt", "a") as f:
            f.write("~/code/gone/CLAUDE.md -> workspaces/app/CLAUDE.md\n")
        self.sync(cwd=ws)
        self.git("add", "plans")
        self.git("commit", "-qm", "docs: plans", "--", "plans")
        self.sync()
        self.other = self.new_home("other.user")

    def project(self, tail):
        slug = re.sub(r"[^a-zA-Z0-9]", "-", str(self.other)) + tail
        return self.other / ".claude/projects" / slug / "memory"

    def test_restore_under_another_home(self):
        (self.other / "code/my app.v2").mkdir(parents=True)
        out = self.setup("check", home=self.other)
        self.assertIn("case: restore", out)
        self.assertIn("I will clone your vault from GitHub to `~/vault` and recreate its links in your home folder.", out)
        self.project("").mkdir(parents=True)  # an empty folder gives way
        out = self.setup("apply", "--case", "restore", home=self.other)
        vault = self.other / "vault"
        self.assertEqual(os.readlink(self.project("-code-my-app-v2")), str(vault / "memory/code-my-app-v2"))
        self.assertEqual((self.project("") / "MEMORY.md").read_text(), "home fact")
        self.assertEqual((self.other / ".claude/CLAUDE.md").read_text(), "my rules")
        self.assertEqual((self.other / "code/my app.v2/.ai/plans/plan.md").read_text(), "plan")
        self.assertEqual((self.other / "code/my app.v2/CLAUDE.md").read_text(), "app rules")
        self.assertIn("skipped ~/code/gone/CLAUDE.md", out)
        old = "main:settings/previous/claude/settings.json"
        self.assertEqual(json.loads(self.remote("show", old))["model"], "opus")
        self.assertEqual(self.git("diff", "HEAD", "--stat", "--", "links.txt", home=self.other), "")
        self.assertNotIn(str(self.other), (vault / "links.txt").read_text())

    def test_conflicts_touch_nothing(self):
        md = self.other / ".claude/CLAUDE.md"
        md.write_text("rules of this machine")
        folder = self.memory("code/my app.v2", "fact of this machine", home=self.other)
        wrong = self.project("")
        wrong.parent.mkdir(parents=True)
        (self.other / "elsewhere").mkdir()
        wrong.symlink_to(self.other / "elsewhere")
        out = self.setup("apply", "--case", "restore", home=self.other, ok=False)
        self.assertEqual(out.count("conflict ~/"), 3, out)
        self.assertIn("3 conflict(s)", out)
        self.assertEqual(md.read_text(), "rules of this machine")
        self.assertEqual((folder / "MEMORY.md").read_text(), "fact of this machine")
        self.assertEqual(os.readlink(wrong), str(self.other / "elsewhere"))
        self.assertEqual((self.other / "vault/memory/code-my-app-v2/MEMORY.md").read_text(), "app fact")
        # the user keeps the side of the vault, and a new run ends well
        md.rename(md.with_suffix(".old"))
        folder.rename(folder.with_name("memory.old"))
        wrong.unlink()
        self.setup("apply", "--case", "rerun", home=self.other)
        self.assertEqual(md.read_text(), "my rules")

    def test_old_sync_script_stops(self):
        (self.home / "vault/sync.sh").write_text("#!/bin/sh\n")
        self.git("commit", "-qam", "old")
        self.git("push", "-q")
        out = self.setup("apply", "--case", "restore", home=self.other, ok=False)
        self.assertIn("old version", out)
        self.assertFalse((self.other / ".claude/settings.json").exists())


class Sync(Case):
    def setUp(self):
        super().setUp()
        self.setup("apply", "--case", "new")
        self.vault = self.home / "vault"
        self.problem = self.vault / "SYNC-PROBLEM.txt"

    def not_pushed(self, reason):
        self.memory("code/new")
        old = self.remote("rev-parse", "main")
        self.assertIn(reason, self.sync(ok=False))
        self.assertIn(reason, self.problem.read_text())
        self.assertEqual(self.remote("rev-parse", "main"), old)
        self.assertNotEqual(self.git("rev-parse", "HEAD"), old)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_public_remote_is_not_pushed(self):
        (self.stub / "visibility").write_text("PUBLIC")
        self.not_pushed("is PUBLIC on GitHub")
        (self.stub / "visibility").write_text("PRIVATE")
        self.sync()
        self.assertFalse(self.problem.exists())
        self.assertEqual(self.remote("rev-parse", "main"), self.git("rev-parse", "HEAD"))

    def test_internal_remote_is_not_pushed(self):
        (self.stub / "visibility").write_text("INTERNAL")
        self.not_pushed("is INTERNAL on GitHub")

    def test_unconfirmable_remote_is_not_pushed(self):
        (self.stub / "broken").touch()
        self.not_pushed("could not confirm")

    def test_other_host_is_not_pushed(self):
        self.git("config", "remote.origin.pushurl", str(self.stub / "remote.git"))
        self.not_pushed("not a github.com repo")

    def test_plans_stay_out_even_when_staged(self):
        (self.vault / "plans/app").mkdir()
        (self.vault / "plans/app/a.md").write_text("a")
        (self.vault / "plans/app/b.md").write_text("b")
        self.git("add", "plans/app/a.md")
        self.memory("code/new")
        self.sync()
        self.assertNotIn("plans", self.remote("ls-tree", "-r", "--name-only", "main"))
        self.assertIn("A  plans/app/a.md", self.git("status", "--porcelain", "-uall") + "\n")

    def test_plans_in_gitignore(self):
        (self.vault / "plans/app").mkdir()
        (self.vault / "plans/app/a.md").write_text("a")
        with open(self.vault / ".gitignore", "a") as f:
            f.write("plans/\n")
        self.sync()
        self.assertNotIn("plans", self.remote("ls-tree", "-r", "--name-only", "main"))

    def test_ignore_file(self):
        (self.vault / "ignore.txt").write_text("# comment\n\n*Big-App*")
        out = self.memory("code/Big-App/part")
        in_ = self.memory("code/small")
        self.sync()
        self.assertFalse(out.is_symlink())
        self.assertTrue(in_.is_symlink())

    def test_two_paths_one_name(self):
        self.memory("")
        other = self.memory("home")
        self.sync()
        self.assertEqual(os.readlink(other), str(self.vault / "memory/home-2"))

    def test_renamed_vault_folder_updates_its_line(self):
        m = self.memory("code/app")
        self.sync()
        (self.vault / "memory/code-app").rename(self.vault / "memory/app")
        m.unlink()
        m.symlink_to(self.vault / "memory/app")
        self.sync()
        lines = [l for l in (self.vault / "links.txt").read_text().split("\n") if "{home}-code-app/" in l]
        self.assertEqual(lines, ["~/.claude/projects/{home}-code-app/memory -> memory/app"])

    def test_no_codex(self):
        self.assertFalse((self.home / ".codex").exists())
        self.sync()
        self.assertFalse((self.vault / "settings/codex").exists())

    def test_failed_redaction_writes_no_copy(self):
        (self.home / ".codex").mkdir()
        (self.home / ".codex/config.toml").write_text(f'token = "{FAKE["plain"]}\n')
        self.assertIn("config.toml", self.sync(ok=False))
        self.assertFalse((self.vault / "settings/codex/config.toml").exists())
        self.assertNotIn(FAKE["plain"], self.problem.read_text())
        self.assertEqual(self.remote("rev-parse", "main"), self.git("rev-parse", "HEAD"))

    def test_settings_copies_have_no_token(self):
        (self.home / ".codex").mkdir()
        t = FAKE
        settings = json.loads((self.home / ".claude/settings.json").read_text())
        settings["env"] = {"MY_SETTING": t["plain"], "FLAG": "1"}
        settings["apiToken"] = t["plain"]
        settings["hooks"]["Stop"] = [{"hooks": [{"type": "command", "command": f'curl -H "Authorization: Bearer {t["plain"]}" x'}]}]
        (self.home / ".claude/settings.json").write_text(json.dumps(settings))
        (self.home / ".codex/hooks.json").write_text(json.dumps({"hooks": {"Stop": [{"command": f"X_TOKEN={t['github']} run"}]}}))
        (self.home / ".codex/config.toml").write_text(
            f'model = "x"\n[mcp_servers.a]\nargs = ["--api-key", "{t["plain"]}"]\n[mcp_servers.a.env]\nANY = "{t["anthropic"]}"\n')
        self.sync()
        for name in ("claude/settings.json", "codex/hooks.json", "codex/config.toml"):
            text = self.remote("show", f"main:settings/{name}")
            self.assertIn("REDACTED", text)
            for value in t.values():
                self.assertNotIn(value, text, name)
        self.assertEqual(json.loads(self.remote("show", "main:settings/claude/settings.json"))["env"]["FLAG"], "1")


class Redact(Case):
    def redact(self, name, text, ok=True):
        source, copy = self.root / name, self.root / ("copy-" + name)
        source.write_text(text)
        r = self.cmd(sys.executable, str(REDACT), str(source), str(copy))
        self.assertEqual(r.returncode == 0, ok, r.stderr)
        return copy.read_text() if copy.exists() else r.stderr

    def test_strings(self):
        p = FAKE["plain"]
        gone = [
            f"curl -H 'Authorization: Bearer {p}'", f'curl -H "Authorization: {p}"', f"curl -H 'X-Api-Key: {p}'",
            f"run --token {p}", f"run --auth-token={p}", f"PASSWORD='{p}' run", f'DB_PASSWORD="{p} x" run',
            f"curl https://ann:{p}@example.com", f"curl -u ann:{p} x", f"https://x.example.com/?key={p}",
            f'echo "{{\\"token\\": \\"{p}\\"}}"', f"echo {FAKE['github']}", f"echo {FAKE['anthropic']}",
            f"https://hooks.slack.com/services/{p}", f'X=${{MY_TOKEN:-{p}}}', "echo " + "a1b2c3d4" * 5,
        ]
        for s in gone:
            out = self.redact("a.json", json.dumps({"command": s}))
            self.assertIn("REDACTED", out, s)
            for value in (p, FAKE["github"], FAKE["anthropic"], "a1b2c3d4a1b2"):
                self.assertNotIn(value, out, s)
        stays = [
            'curl -H "Authorization: Bearer $TOKEN"', "curl -H 'Authorization: Bearer ${MY_TOKEN}'",
            'if [ -z "${HOOK_TOKEN-}" ]; then exit; fi', 'TOKEN="$(cat ~/x)" run', "run --token $TOKEN",
            "git clone ssh://git@github.com/ann/app.git", "sh \"$HOME/vault/sync.sh\" >/dev/null 2>&1 || true",
            "powershell -EncodedCommand " + "VwByAGkAdABlACAAIgBoAGUAbABsAG8AIAB3AG8AcgBsAGQAIgA=",
        ]
        for s in stays:
            self.assertEqual(json.loads(self.redact("a.json", json.dumps({"command": s})))["command"], s)

    def test_json_keys(self):
        p = FAKE["plain"]
        data = {"accessToken": p, "deep": [{"client_secret": {"a": [p]}}], "mcpServers": {"x": {"headers": {"Any": p}, "args": ["--token", p]}},
                "env": {"A": 12345}, "includeCoAuthoredBy": False, "//npm.example.com/:_authToken": p, "maxTokens": 9000, "model": "opus"}
        out = json.loads(self.redact("a.json", json.dumps(data)))
        self.assertNotIn(p, json.dumps(out))
        self.assertEqual(out["env"], {"A": "REDACTED"})
        self.assertEqual((out["includeCoAuthoredBy"], out["maxTokens"], out["model"]), (False, 9000, "opus"))
        self.assertIn("a.json", self.redact("b" + "a.json", "{", ok=False))

    def test_toml(self):
        p = FAKE["plain"]
        out = self.redact("a.toml", f'''# old: token = "{p}"
model = "x" # keep
tool_output_token_limit = 5000
api_key = '{p}'
"my.password" = """
{p}
"""
notify = ["sh", "-c", "curl -H \\"Authorization: Bearer {p}\\" x"]
servers.a.env = {{ ANY = "{p}", ON = "true" }}

[projects."/home/ann/my app.v2"]
trust_level = "trusted"

[projects."/home/ann/auth-app"]
trust_level = "on"

[mcp_servers.b]
args = [
  "--token", # next line is secret
  "{p}",
]
http_headers = {{ "X-Any" = "{p}" }}
startup = 1.5
when = 2024-01-02 03:04:05

[shell_environment_policy.set]
ANY = "{p}"

[[list]]
secret = 123456
sha = "sha256:{'a1b2c3d4' * 8}"
''')
        self.assertNotIn(p, out)
        self.assertNotIn("123456", out)
        for text in ('model = "x" # keep', "tool_output_token_limit = 5000", '[projects."/home/ann/my app.v2"]', 'trust_level = "trusted"', 'trust_level = "on"',
                     'ON = "true"', "startup = 1.5", "when = 2024-01-02 03:04:05", "sha256:a1b2"):
            self.assertIn(text, out)
        for bad in ('a = "x', "a = [1", "a", '[t\na = 1', 'a = "x" "y"'):
            self.assertIn("bad.toml", self.redact("bad.toml", bad, ok=False))


if __name__ == "__main__":
    unittest.main()
