"""YAML templates must parse as shipped, placeholders included."""
import pathlib
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
AGENT = ROOT / "plugins/create-agent/skills/create-agent/templates/managed-agent-template.yaml"


class Templates(unittest.TestCase):
    def test_every_yaml_template_parses(self):
        files = sorted((ROOT / "plugins").glob("*/skills/*/templates/*.yaml"))
        self.assertTrue(files)
        for f in files:
            with self.subTest(f.name):
                self.assertIsInstance(yaml.safe_load(f.read_text(encoding="utf-8")), dict)

    def test_managed_agent_defaults_are_tight(self):
        toolset = yaml.safe_load(AGENT.read_text(encoding="utf-8"))["tools"][0]
        configs = {c["name"]: c for c in toolset["configs"]}
        self.assertEqual(configs["bash"]["permission_policy"]["type"], "always_ask")
        self.assertIs(configs["web_search"]["enabled"], False)
        self.assertIs(configs["web_fetch"]["enabled"], False)


if __name__ == "__main__":
    unittest.main()
