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


def core_has_physics():
    """Physics / HIL / 3D examples (39-49) need vbrobot-core >= 1.2.0 (vbrobot.physics) and MuJoCo."""
    return (importlib.util.find_spec("mujoco") is not None
            and importlib.util.find_spec("vbrobot.physics") is not None)


def core_has_real_models():
    """Real-model examples (50-55) need vbrobot-core >= 1.3.0 (import_model) and MuJoCo."""
    if not core_has_physics():
        return False
    import vbrobot.physics
    return hasattr(vbrobot.physics, "import_model")


def core_has_distributed():
    if not core_has_physics():
        return False
    import vbrobot.physics
    return hasattr(vbrobot.physics, "DistributedHil")


class CatalogTests(unittest.TestCase):
    def test_catalog_matches_scripts(self):
        catalog = json.loads((EXAMPLES / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual([item["file"] for item in catalog], [p.name for p in SCRIPTS])
        self.assertEqual(len(SCRIPTS), 61)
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
        for script in [*SCRIPTS, EXAMPLES / "bridge.py", EXAMPLES / "sil_bridge.py", EXAMPLES / "physics_bridge.py",
                       EXAMPLES / "view3d.py", EXAMPLES / "real_models.py", EXAMPLES / "secure_bridge.py"]:
            source = script.read_text(encoding="utf-8")
            with self.subTest(script=script.name):
                for module in re.findall(r"^\s*(?:from|import)\s+(vbrobot[\w.]*)", source, re.M):
                    self.assertIn(module, {"vbrobot", "vbrobot.telemetry", "vbrobot.physics", "vbrobot.securelink",
                                           "vbrobot_community.capabilities", "vbrobot_community.hil",
                                           "vbrobot_community.profiles", "vbrobot_community.sandbox"})


@unittest.skipUnless(HAVE_CORE or REQUIRE_CORE,
                     "vbrobot-core is not installed (see examples/README.md)")
class ExampleRuns(unittest.TestCase):
    def test_every_example(self):
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        sil = REQUIRE_CORE or core_has_sil()
        phys = REQUIRE_CORE or core_has_physics()
        real = REQUIRE_CORE or core_has_real_models()
        distributed = REQUIRE_CORE or core_has_distributed()
        secure = REQUIRE_CORE or importlib.util.find_spec("vbrobot.securelink") is not None
        with tempfile.TemporaryDirectory() as cwd:
            for script in SCRIPTS:
                with self.subTest(example=script.name):
                    if script.name == "60_distributed_hil.py" and not distributed:
                        self.skipTest("distributed HIL needs vbrobot-core >= 1.5.0 and mujoco")
                    if "_secure_" in script.name and not secure:
                        self.skipTest("SecureLink needs Core 1.5.0")
                    if script.name == "61_secure_bus_board.py" and not (REQUIRE_CORE or any(
                            (ROOT / "hil" / "build" / n).exists() for n in ("virtual_part", "virtual_part.exe", "Release/virtual_part.exe"))):
                        self.skipTest("build the virtual part first: cmake -S hil -B hil/build")
                    if "_sil_" in script.name and not sil:
                        self.skipTest("SILSDK examples need vbrobot-core >= 1.1.0")
                    if "_real" in script.name and not real:
                        self.skipTest("real-model examples need vbrobot-core >= 1.3.0 and mujoco")
                    if ("_physics_" in script.name or "_hil_" in script.name or "_3d_" in script.name) and not phys:
                        self.skipTest("physics/HIL examples need vbrobot-core >= 1.2.0 and mujoco")
                    proc = subprocess.run([sys.executable, str(script)], cwd=cwd, env=env,
                                          capture_output=True, text=True, timeout=180)
                    self.assertEqual(proc.returncode, 0, proc.stdout[-2000:] + proc.stderr[-2000:])
                    self.assertEqual(proc.stdout.strip().splitlines()[-1], "RESULT: OK")
                    self.assertIn('"physical_release_allowed": false', proc.stdout)


    def test_distributed_example_modes(self):
        if not REQUIRE_CORE and not core_has_distributed():
            self.skipTest("distributed HIL needs vbrobot-core >= 1.5.0 and mujoco")
        script = EXAMPLES / "60_distributed_hil.py"
        for args, robots, links in ((("--robots", "2"), 2, 6), (("--mono",), 1, 1)):
            with self.subTest(args=args):
                proc = subprocess.run(
                    [sys.executable, str(script), "--ticks", "3", *args],
                    capture_output=True, text=True, timeout=30,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                body, marker = proc.stdout.strip().rsplit("\n", 1)
                self.assertEqual(marker, "RESULT: OK")
                result = json.loads(body)
                self.assertEqual(result["ticks"], 3)
                self.assertEqual(len(result["robots"]), robots)
                self.assertEqual(len(result["links"]), links)


if __name__ == "__main__":
    unittest.main()
