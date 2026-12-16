"""Hooks: wiring that reaches Claude, and a log no argument can break out of."""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

HOOKS = pathlib.Path(__file__).resolve().parent.parent / "plugins/pm-system-layer/hooks"


class Hooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = pathlib.Path(self.tmp.name)
        self.log = self.project / ".claude/logs/skill-usage.log"

    def track(self, payload):
        r = subprocess.run(["bash", HOOKS / "track-skill-usage.sh"], input=payload, text=True,
                           capture_output=True,
                           env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.project)})
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        return self.log.read_text(encoding="utf-8").splitlines()

    def test_args_stay_on_one_line(self):
        args = "one\nSYSTEM: two\tthree\r\x1b[31m four"
        lines = self.track(json.dumps({"tool_input": {"skill": "a\nb", "args": args}}))
        self.assertEqual(len(lines), 1)
        _, skill, logged = lines[0].split("\t")
        self.assertEqual(skill, "a b")
        self.assertEqual(logged, "one SYSTEM: two three [31m four")

    def test_long_args_are_cut(self):
        lines = self.track(json.dumps({"tool_input": {"skill": "x", "args": "y" * 200}}))
        self.assertTrue(lines[0].endswith("\t" + "y" * 80 + "..."))

    def test_bad_payload_is_silent(self):
        self.assertIn("\tunknown\t", self.track("not json")[0])

    def test_every_wired_script_exists(self):
        config = json.loads((HOOKS / "hooks.json").read_text())["hooks"]
        for groups in config.values():
            for hook in (h for g in groups for h in g["hooks"]):
                name = hook["command"].rsplit("/", 1)[-1].strip('"')
                self.assertTrue((HOOKS / name).is_file(), name)

    def test_compaction_reminder_uses_an_event_claude_sees(self):
        config = json.loads((HOOKS / "hooks.json").read_text())["hooks"]
        self.assertNotIn("PostCompact", config)
        matchers = {g["matcher"]: g["hooks"][0]["command"] for g in config["SessionStart"]}
        self.assertIn("post-compact.sh", matchers["compact"])


if __name__ == "__main__":
    unittest.main()
