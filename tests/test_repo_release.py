"""repo-release: audit verdicts, and the kit applied to real throwaway repos."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

SKILL = pathlib.Path(__file__).resolve().parent.parent / "plugins/repo-release/skills/repo-release"
AUDIT, APPLY = SKILL / "scripts/audit.py", SKILL / "scripts/apply-kit.sh"
CHANGELOG = "# Changelog\n\n## [Unreleased]\n\n### Added\n- A thing.\n"


class Repos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.env = {**os.environ, "REPO_RELEASE_CONFIG": str(self.root / "config.json")}

    def git(self, repo, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-C", repo, *args],
                       check=True, capture_output=True)

    def repo(self, name, files, branch="main"):
        path = self.root / "src" / name
        path.mkdir(parents=True)
        self.git(path, "init", "-q", "-b", branch)
        self.write(path, files)
        return path

    def write(self, path, files):
        for rel, text in files.items():
            f = path / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
        self.git(path, "add", "-A")
        self.git(path, "commit", "-qm", "change")

    def audit(self, *args):
        r = subprocess.run([sys.executable, AUDIT, "--json", *args], capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return {i["name"]: i for i in json.loads(r.stdout)}


class Audit(Repos):
    def verdict(self, path):
        return self.audit(path)[path.name]["verdict"]

    def test_verdicts(self):
        r = self.repo("a", {"VERSION": "0.1.0\n"})
        self.assertEqual(self.verdict(r), "NO-TAGS")
        self.git(r, "tag", "v0.1.0")
        self.assertEqual(self.verdict(r), "OK")
        self.write(r, {"README.md": "docs", "docs/x.txt": "x", "tests/t.py": "t"})
        self.assertEqual(self.verdict(r), "OK")
        self.write(r, {"app.py": "x"})
        self.assertEqual(self.verdict(r), "RELEASE-DUE")
        self.write(r, {"VERSION": "0.0.9\n"})
        self.assertEqual(self.verdict(r), "MISMATCH")
        self.assertEqual(self.verdict(self.repo("b", {"x": "y"})), "NO-VERSION")

    def test_skill_markdown_is_releasable(self):
        r = self.repo("a", {"VERSION": "0.1.0\n"})
        self.git(r, "tag", "v0.1.0")
        self.write(r, {"plugins/x/skills/x/SKILL.md": "new"})
        self.assertEqual(self.verdict(r), "RELEASE-DUE")

    def test_version_comes_from_release_json(self):
        r = self.repo("a", {".github/release.json": '{"versionFiles": [".claude-plugin/plugin.json"]}',
                            ".claude-plugin/plugin.json": '{"version": "0.3.1"}'})
        info = self.audit(r)["a"]
        self.assertEqual((info["version_file"], info["version"]), (".claude-plugin/plugin.json", "0.3.1"))

    def test_config_picks_owned_repos(self):
        for name, slug in (("mine", "acme/mine"), ("site", "acme/site"), ("other", "someone/other")):
            self.git(self.repo(name, {"VERSION": "0.1.0\n"}), "remote", "add", "origin", f"https://github.com/{slug}.git")
        (self.root / "config.json").write_text(json.dumps(
            {"roots": [str(self.root / "src")], "owned": ["acme"], "exempt": {"acme/site": "deployed from main"}}))
        found = self.audit()
        self.assertEqual(set(found), {"mine", "site"})
        self.assertEqual(found["site"]["verdict"], "EXEMPT")

    def test_no_config_and_no_path_says_so(self):
        r = subprocess.run([sys.executable, AUDIT], capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 2)
        self.assertIn("config.example.json", r.stderr)


@unittest.skipUnless(shutil.which("node"), "the kit needs node")
class Kit(Repos):
    def apply(self, path, *args):
        return subprocess.run(["bash", APPLY, path, *args], capture_output=True, text=True)

    def node(self, path, *args):
        r = subprocess.run(["node", *args], cwd=path, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout.strip()

    def workflows(self, path):
        return {f.name: yaml.safe_load(f.read_text()) for f in (path / ".github/workflows").glob("*.yml")}

    def test_new_repo_on_another_default_branch(self):
        r = self.repo("a", {"package.json": '{\n  "name": "a",\n  "version": "0.1.0"\n}\n'}, branch="trunk")
        done = self.apply(r, "--branch", "trunk")
        self.assertEqual(done.returncode, 0, done.stderr)
        wf = self.workflows(r)
        # PyYAML reads the `on` key as True.
        self.assertEqual(wf["release-pr.yml"][True]["push"]["branches"], ["trunk"])
        self.assertEqual(wf["release-tag.yml"][True]["pull_request"]["branches"], ["trunk"])
        self.assertNotIn("needs", wf["release.yml"]["jobs"]["release"])
        self.assertNotIn("ci", wf["release.yml"]["jobs"])
        for f in (r / ".github").rglob("*"):
            if f.is_file():
                self.assertNotIn("__BRANCH__", f.read_text(), f.name)
        self.node(r, "--test", "scripts/release-pr.test.mjs")
        self.assertIn("no ci.yml", done.stdout)

    def test_callable_ci_is_kept(self):
        r = self.repo("a", {"VERSION": "0.1.0\n",
                            ".github/workflows/ci.yml": "on:\n  workflow_call:\n  workflow_dispatch:\njobs: {}\n"})
        self.assertEqual(self.apply(r).returncode, 0)
        self.assertEqual(self.workflows(r)["release.yml"]["jobs"]["release"]["needs"], "ci")

    def test_release_bumps_every_version_file(self):
        manifest = '{\n  "name": "%s",\n  "version": "0.3.1"\n}\n'
        r = self.repo("a", {"plugins/a/plugin.json": manifest % "a", "plugins/b/plugin.json": manifest % "b",
                            "CHANGELOG.md": CHANGELOG + "\n## [0.3.1] - 2026-01-01\n\n### Fixed\n- Old.\n",
                            ".github/release.json": '{"versionFiles": ["plugins/a/plugin.json", "plugins/b/plugin.json"]}'})
        self.git(r, "tag", "v0.3.1")
        self.assertEqual(self.apply(r).returncode, 0)
        self.assertEqual(self.node(r, "scripts/release-pr.mjs", "--date", "2026-02-01"), "0.4.0")
        for p in "ab":
            self.assertEqual((r / f"plugins/{p}/plugin.json").read_text(), (manifest % p).replace("0.3.1", "0.4.0"))
        self.assertIn("## [0.4.0] - 2026-02-01", (r / "CHANGELOG.md").read_text())
        self.assertIn("- A thing.", self.node(r, "scripts/release-pr.mjs", "--check", "v0.4.0"))

    def test_existing_files_and_automation_are_left_alone(self):
        r = self.repo("a", {"VERSION": "0.1.0\n", "CHANGELOG.md": "mine\n"})
        out = self.apply(r).stdout
        self.assertEqual((r / "CHANGELOG.md").read_text(), "mine\n")
        self.assertIn("Keep a Changelog", out)
        other = self.repo("b", {"release-please-config.json": "{}"})
        self.assertEqual(self.apply(other).returncode, 1)
        self.assertFalse((other / "scripts").exists())

    def test_bad_branch_name_is_refused(self):
        r = self.repo("a", {"VERSION": "0.1.0\n"})
        self.assertEqual(self.apply(r, "--branch", "x#e id#").returncode, 2)


if __name__ == "__main__":
    unittest.main()
