"""Publishing gates, run against throwaway repos."""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
# Built in pieces so this file doesn't trip the gate it tests.
URL = "https://claude.ai/" + "code/session_example"


class Gates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = pathlib.Path(self.tmp.name)
        shutil.copytree(SCRIPTS, self.repo / "scripts")
        self.git("init", "-q", "-b", "main")
        self.commit("first")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       cwd=self.repo, check=True, capture_output=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def gate(self, script, *args, **env):
        base = {k: v for k, v in os.environ.items()
                if k not in ("CI", "MARKER_PATTERNS", "PR_BODY")}
        r = subprocess.run(["bash", f"scripts/{script}", *args], cwd=self.repo, text=True,
                           capture_output=True, env={**base, **env})
        return r.returncode, r.stdout + r.stderr

    def test_markers_clean_repo(self):
        code, out = self.gate("check-markers.sh", MARKER_PATTERNS="Ironvine")
        self.assertEqual(code, 0, out)

    def test_markers_cover_scripts_workflows_and_changelog(self):
        for name in ("CHANGELOG.md", "scripts/check-markers.sh", ".github/workflows/x.yml",
                     "new file.txt"):
            with self.subTest(name):
                f = self.repo / name
                f.parent.mkdir(parents=True, exist_ok=True)
                before = f.read_text() if f.exists() else None
                f.write_text((before or "") + "\n# IRONVINE\n")
                code, out = self.gate("check-markers.sh", MARKER_PATTERNS="Ironvine")
                self.assertEqual(code, 1, out)
                self.assertIn(name, out)
                if before is None:
                    f.unlink()
                else:
                    f.write_text(before)

    def test_markers_hide_the_text_in_ci(self):
        (self.repo / "a.md").write_text("IRONVINE roadmap\n")
        code, out = self.gate("check-markers.sh", MARKER_PATTERNS="Ironvine", CI="true")
        self.assertEqual(code, 1, out)
        self.assertIn("a.md:1", out)
        self.assertNotIn("IRONVINE", out)

    def test_markers_invalid_pattern_fails(self):
        code, out = self.gate("check-markers.sh", MARKER_PATTERNS="bad(")
        self.assertEqual(code, 2, out)

    def test_session_url_in_commit(self):
        self.commit("change\n\n" + URL)
        self.assertEqual(self.gate("check-session-urls.sh", "HEAD~1..HEAD")[0], 1)

    def test_session_url_in_pr_body_and_file(self):
        self.commit("change")
        self.assertEqual(self.gate("check-session-urls.sh", "HEAD~1..HEAD")[0], 0)
        self.assertEqual(
            self.gate("check-session-urls.sh", "HEAD~1..HEAD", PR_BODY="see " + URL)[0], 1)
        (self.repo / "a.md").write_text(URL)
        self.assertEqual(self.gate("check-session-urls.sh", "HEAD~1..HEAD")[0], 1)

    def test_session_url_unreadable_range_fails(self):
        self.assertEqual(self.gate("check-session-urls.sh", "nope..HEAD")[0], 2)

    def test_provenance_blocks_later_package_skills(self):
        for name in ("evals", "harness-assistant", "incident-to-rule"):
            d = self.repo / "plugins" / name
            d.mkdir(parents=True)
            self.assertEqual(self.gate("check-provenance.sh")[0], 1, name)
            shutil.rmtree(d)
        self.assertEqual(self.gate("check-provenance.sh")[0], 0)


if __name__ == "__main__":
    unittest.main()
