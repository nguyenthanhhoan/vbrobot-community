"""Run every integration example and check its self-test result."""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"
SCRIPTS = sorted(EXAMPLES.glob("[0-9][0-9]_*.py"))
PROFILES = {"industrial-6", "linear-3", "mobile", "quadruped", "humanoid", "humanoid-26", "humanoid-42"}
HAVE_CORE = importlib.util.find_spec("vbrobot") is not None
REQUIRE_CORE = bool(os.environ.get("VBROBOT_REQUIRE_CORE"))


def core_has_sil():
    """SILSDK examples (31-35) need vbrobot-core >= 1.1.0 (create_sil_guardian)."""
    import vbrobot
    return "create_sil_guardian" in dir(vbrobot)


class CatalogTests(unittest.TestCase):
    def test_catalog_matches_scripts(self):
        catalog = json.loads((EXAMPLES / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual([item["file"] for item in catalog], [p.name for p in SCRIPTS])
        self.assertEqual(len(SCRIPTS), 38)
        for item in catalog:
            with self.subTest(item=item["file"]):
                self.assertEqual(set(item), {"file", "profile", "title", "summary", "tags"})
                self.assertIn(item["profile"], PROFILES | {"multi"})
                for key in ("title", "summary"):
                    self.assertEqual(set(item[key]), {"vi", "en"})
        self.assertEqual({item["profile"] for item in catalog}, PROFILES | {"multi"})
        readme = (EXAMPLES / "README.md").read_text(encoding="utf-8")
        for script in SCRIPTS:
            self.assertIn(f"({script.name})", readme)

    def test_examples_use_public_api_only(self):
        for script in [*SCRIPTS, EXAMPLES / "bridge.py", EXAMPLES / "sil_bridge.py"]:
            source = script.read_text(encoding="utf-8")
            with self.subTest(script=script.name):
                for module in re.findall(r"^\s*(?:from|import)\s+(vbrobot[\w.]*)", source, re.M):
                    self.assertIn(module, {"vbrobot", "vbrobot.telemetry", "vbrobot_community.capabilities",
                                           "vbrobot_community.profiles", "vbrobot_community.sandbox"})


@unittest.skipUnless(HAVE_CORE or REQUIRE_CORE,
                     "vbrobot-core is not installed (see examples/README.md)")
class ExampleRuns(unittest.TestCase):
    def test_every_example(self):
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        sil = REQUIRE_CORE or core_has_sil()
        with tempfile.TemporaryDirectory() as cwd:
            for script in SCRIPTS:
                with self.subTest(example=script.name):
                    if "_sil_" in script.name and not sil:
                        self.skipTest("SILSDK examples need vbrobot-core >= 1.1.0")
                    proc = subprocess.run([sys.executable, str(script)], cwd=cwd, env=env,
                                          capture_output=True, text=True, timeout=120)
                    self.assertEqual(proc.returncode, 0, proc.stdout[-2000:] + proc.stderr[-2000:])
                    self.assertEqual(proc.stdout.strip().splitlines()[-1], "RESULT: OK")
                    self.assertIn('"physical_release_allowed": false', proc.stdout)


if __name__ == "__main__":
    unittest.main()
