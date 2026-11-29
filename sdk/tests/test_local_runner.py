import unittest
from pathlib import Path
from vbrobot_community.local_runner import run_local

ROOT = Path(__file__).resolve().parents[2] / "plugins"


class LocalRunnerTests(unittest.TestCase):
    def test_samples(self):
        for name in ("joint-limit-monitor", "waypoint-planner", "telemetry-dashboard-panel"):
            with self.subTest(name=name):
                report = run_local(ROOT / name, ticks=5, seed=42)
                self.assertEqual(report["violations"], [])
                self.assertEqual(report["ticks"], 5)
                self.assertTrue(report["stopped"])
                self.assertFalse(report["physical_release_allowed"])
                if name == "waypoint-planner":
                    self.assertGreater(report["telemetry"]["positions"][0], 0)
                if name == "telemetry-dashboard-panel":
                    self.assertTrue(report["panels"])

    def test_determinism(self):
        path = ROOT / "waypoint-planner"
        self.assertEqual(run_local(path, ticks=3, seed=42),
                         run_local(path, ticks=3, seed=42))
