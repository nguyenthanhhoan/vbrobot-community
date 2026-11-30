"""Testing: a unittest regression suite for your integration, on all profiles.

Scenario: put tests like these in your own repository's CI. They check the
invariants every integration must keep - targets are reached, runs are
deterministic, the core rejects limit violations, the watchdog fires and
STOP is final - for every robot profile.
Run: python examples/30_regression_tests.py   (or: python -m unittest)
"""
import hashlib
import json
import sys
import unittest

from vbrobot_community.profiles import PROFILES

from bridge import Cell, CellStopped


def run_trajectory(profile):
    cell = Cell(profile)
    cell.start()
    target = [0.5 * j.maximum if j.maximum > 0 else 0.5 * j.minimum for j in cell.profiles["robot"].joints]
    digest = hashlib.sha256()
    cell.move_to(target, on_tick=lambda c, tel: digest.update(repr(tel["robot"].positions).encode()))
    return cell, target, digest.hexdigest()


class IntegrationRegression(unittest.TestCase):
    def test_targets_reached(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                cell, target, _ = run_trajectory(profile)
                self.assertLess(max(abs(a - b) for a, b in zip(cell.positions(), target)), 1e-9)

    def test_deterministic(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                self.assertEqual(run_trajectory(profile)[2], run_trajectory(profile)[2])

    def test_core_rejects_limit_violation(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                cell = Cell(profile)
                cell.start()
                joint = cell.profiles["robot"].joints[0]
                cell.move_to([joint.maximum * 0.999] + [0.0] * (len(cell.profiles["robot"].joints) - 1))
                with self.assertRaises(CellStopped):
                    for _ in range(50):
                        cell.step([joint.max_velocity] + [0.0] * (len(cell.profiles["robot"].joints) - 1), clamp=False)
                self.assertEqual(cell.fleet.state.value, "stopped")

    def test_watchdog(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                cell = Cell(profile)
                cell.start()
                with self.assertRaises(CellStopped):
                    cell.step(elapsed_ms=150)

    def test_stop_is_final(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                cell, _, _ = run_trajectory(profile)
                before = cell.positions()
                cell.halt("test")
                with self.assertRaises(CellStopped):
                    cell.step()
                self.assertFalse(cell.fleet.start(cell.now_ms, permit=True))
                self.assertEqual(cell.positions(), before)

    def test_never_physical(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                cell, _, _ = run_trajectory(profile)
                self.assertFalse(cell.sims["robot"].physical_release_allowed)


if __name__ == "__main__":
    result = unittest.main(argv=[sys.argv[0], "-v"], exit=False).result
    if not result.wasSuccessful():
        sys.exit(1)
    print(json.dumps({"example": "30_regression_tests", "tests_run": result.testsRun,
                      "profiles": list(PROFILES), "physical_release_allowed": False}, indent=2))
    print("RESULT: OK")
