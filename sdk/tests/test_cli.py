import tempfile
import unittest
from pathlib import Path
from vbrobot_community.cli import main
from vbrobot_community.testing import validate_plugin, test_simulation as simulation_check


class CLITests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plugin = self.root / "example"
        self.assertEqual(main(["new-plugin", "example", "--directory", str(self.root)]), 0)

    def test_scaffold(self):
        self.assertEqual(validate_plugin(self.plugin).name, "example")
        self.assertEqual(main(["validate", str(self.plugin)]), 0)

    def test_no_overwrite(self):
        self.assertEqual(main(["new-plugin", "example", "--directory", str(self.root)]), 1)

    def test_import_denied(self):
        for source in ("import socket", "import subprocess", "import os", "from . import x", "eval('1')"):
            (self.plugin / "plugin.py").write_text(source, encoding="utf-8")
            self.assertEqual(main(["validate", str(self.plugin)]), 1)

    def test_no_execution(self):
        (self.plugin / "plugin.py").write_text("raise RuntimeError('never execute')", encoding="utf-8")
        self.assertEqual(main(["test", str(self.plugin)]), 0)
        self.assertEqual(main(["run", str(self.plugin)]), 3)

    def test_profiles(self):
        for profile in ("mobile", "industrial-6", "quadruped", "linear-3", "humanoid",
                        "humanoid-26", "humanoid-42"):
            self.assertTrue(simulation_check(profile).stopped)

    def test_invalid_name(self):
        self.assertEqual(main(["new-plugin", "../escape", "--directory", str(self.root)]), 1)
