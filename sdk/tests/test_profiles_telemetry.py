import unittest
from dataclasses import FrozenInstanceError

from vbrobot_community.profiles import JointLimit, RobotProfile, PROFILES, get_profile
from vbrobot_community.telemetry import SimulationClock, Telemetry


class ProfileTests(unittest.TestCase):
    def test_profiles(self):
        for name, count in (("industrial-6", 6), ("mobile", 2), ("quadruped", 12), ("linear-3", 3), ("humanoid", 11),
                            ("humanoid-26", 26), ("humanoid-42", 42)):
            with self.subTest(name=name):
                profile = get_profile(name)
                self.assertEqual(len(profile.joints), count)
                self.assertEqual(profile.validate_positions([0] * count), (0,) * count)

    def test_unknown_profile(self):
        with self.assertRaises(ValueError):
            get_profile("hardware")

    def test_registry_read_only(self):
        with self.assertRaises(TypeError):
            PROFILES["new"] = get_profile("mobile")

    def test_invalid_limits(self):
        for limits in ((1, -1, 1), (-1, 1, 0), (-1, 1, float("inf")),
                       (1, 2, 1), (False, 1, 1)):
            with self.subTest(limits=limits), self.assertRaises(ValueError):
                JointLimit("joint", *limits)

    def test_duplicate_joints(self):
        joint = JointLimit("a", -1, 1, 1)
        with self.assertRaises(ValueError):
            RobotProfile("duplicate", (joint, joint))

    def test_invalid_positions(self):
        profile = get_profile("mobile")
        for values in ([0], [0, 101], [float("nan"), 0],
                       [0, float("inf")], [True, 0]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                profile.validate_positions(values)


class TelemetryTests(unittest.TestCase):
    def test_clock_determinism(self):
        clock = SimulationClock()
        for _ in range(50):
            clock = clock.advance()
        self.assertEqual(clock.tick, 50)
        self.assertEqual(clock.time_ns, 1_000_000_000)
        self.assertEqual(clock, SimulationClock(50))

    def test_invalid_clock(self):
        for tick, step in ((-1, 1), (0, 0), (True, 1), (0, 1.5)):
            with self.assertRaises(ValueError):
                SimulationClock(tick, step)

    def test_snapshot_copy_and_freeze(self):
        positions = [0, 0]
        snapshot = Telemetry("mobile", SimulationClock(), ["left", "right"],
                             positions, [0, 0])
        positions[0] = 10
        self.assertEqual(snapshot.positions, (0, 0))
        self.assertFalse(snapshot.physical_release_allowed)
        with self.assertRaises(FrozenInstanceError):
            snapshot.stopped = True

    def test_invalid_snapshot(self):
        for names, positions, velocities, stopped in (
            (["a", "a"], [0, 0], [0, 0], False),
            (["a"], [0, 0], [0], False),
            (["a"], [float("nan")], [0], False),
            (["a"], [0], [float("inf")], False),
            (["a"], [0], [1], True),
        ):
            with self.assertRaises(ValueError):
                Telemetry("test", SimulationClock(), names, positions, velocities, stopped)


if __name__ == "__main__":
    unittest.main()


class WebsiteProfileTests(unittest.TestCase):
    def test_site_profiles_match_sdk(self):
        import json
        from pathlib import Path
        path = Path(__file__).resolve().parents[2] / "site" / "profiles.json"
        if not path.is_file():
            self.skipTest("website sources not present")
        site = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual([p["name"] for p in site], list(PROFILES))
        for entry in site:
            with self.subTest(profile=entry["name"]):
                expected = [[j.name, j.minimum, j.maximum, j.max_velocity]
                            for j in PROFILES[entry["name"]].joints]
                self.assertEqual(entry["joints"], expected)
