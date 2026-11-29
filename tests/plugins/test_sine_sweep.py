"""Unit tests for the sine-sweep pure helpers (kept outside the plugin folder)."""
import importlib.util
import json
import pathlib
import unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[2] / "plugins" / "sine-sweep"
spec = importlib.util.spec_from_file_location("sine_sweep_plugin", PLUGIN / "plugin.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)


class SweepTests(unittest.TestCase):
    def test_vector(self):
        v = json.loads((PLUGIN / "test-vector.json").read_text(encoding="utf-8"))
        got = [round(x, 12) + 0.0 for x in plugin.sweep(v["tick"], v["joint_count"])]
        self.assertEqual(got, v["expected"])

    def test_bounded(self):
        for tick in range(100):
            self.assertTrue(all(abs(x) <= 0.25 for x in plugin.sweep(tick, 12)))

    def test_never_below_start(self):
        out = plugin.keep_above_start((-0.2,), (0.001,))
        self.assertGreaterEqual(0.001 + out[0] * 0.02, 0.0)


if __name__ == "__main__":
    unittest.main()
