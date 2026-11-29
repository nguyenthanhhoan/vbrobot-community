import json
import unittest
from pathlib import Path
from vbrobot_community.testing import validate_plugin, test_simulation as simulation_check


class SampleCatalogTests(unittest.TestCase):
    def test_catalog(self):
        root = Path(__file__).resolve().parents[2] / "plugins"
        expected = {
            "joint-limit-monitor": {"read_telemetry"},
            "waypoint-planner": {"read_telemetry", "plan_motion"},
            "telemetry-dashboard-panel": {"read_telemetry", "ui_panel"},
        }
        for name, grants in expected.items():
            with self.subTest(name=name):
                directory = root / name
                manifest = validate_plugin(directory)
                self.assertEqual({c.value for c in manifest.capabilities}, grants)
                fixture = json.loads((directory / "test-vector.json").read_text(encoding="utf-8"))
                self.assertIn("expected", fixture)
                self.assertFalse(simulation_check().physical_release_allowed)
