import json
import tempfile
import time
import unittest
from pathlib import Path
from vbrobot_community.local_runner import run_local


class LocalFailureTests(unittest.TestCase):
    def check_failure(self, body, grants):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example"
            path.mkdir()
            (path / "manifest.json").write_text(json.dumps(dict(
                name="example", version="0.1.0", author="Test",
                description="Failure fixture", capabilities=grants,
                sdk_version="0.1.0", license="Apache-2.0")), encoding="utf-8")
            (path / "plugin.py").write_text(
                "from vbrobot_community.plugin import Plugin\n"
                "class Example(Plugin):\n"
                "    def on_tick(self, context):\n        " + body + "\n",
                encoding="utf-8")
            report = run_local(path, ticks=2)
            self.assertTrue(report["violations"])
            self.assertTrue(report["stopped"])
            self.assertFalse(report["physical_release_allowed"])
            self.assertEqual(report["ticks"], 0)
            return report

    def test_crash(self):
        self.check_failure("raise RuntimeError('fixture')", [])

    def test_denied_motion(self):
        self.check_failure("context.plan_motion([0.1] * 6)", [])

    def test_excessive_motion(self):
        self.check_failure("context.plan_motion([1000] * 6)", ["plan_motion"])

    def test_timeout(self):
        start = time.monotonic()
        report = self.check_failure('while True: pass', [])
        self.assertIn('timeout', ' '.join(report['violations']).lower())
        self.assertLess(time.monotonic() - start, 20)
