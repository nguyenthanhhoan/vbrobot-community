import unittest
from vbrobot_community.sandbox import Sandbox
from vbrobot_community.capabilities import Capability, CapabilityPolicy

READ = CapabilityPolicy(frozenset({Capability.READ_TELEMETRY}))
MOVE = CapabilityPolicy(frozenset({Capability.PLAN_MOTION}))


class SandboxTests(unittest.TestCase):
    def test_default_deny(self):
        sim = Sandbox("mobile")
        with self.assertRaises(PermissionError):
            sim.telemetry()
        with self.assertRaises(PermissionError):
            sim.plan_motion([1, 1])
        with self.assertRaises(PermissionError):
            sim.plan_motion([1, 1], READ)
        with self.assertRaises(PermissionError):
            sim.telemetry(MOVE)

    def test_initial_profiles(self):
        for name, count in (("mobile", 2), ("industrial-6", 6), ("quadruped", 12), ("linear-3", 3), ("humanoid", 11)):
            sim = Sandbox(name)
            state = sim.telemetry(READ)
            self.assertEqual(state.positions, (0,) * count)
            self.assertEqual(state.clock.tick, 0)
            self.assertFalse(state.physical_release_allowed)
            self.assertFalse(sim.physical_release_allowed)

    def test_one_shot_motion(self):
        sim = Sandbox("mobile")
        sim.plan_motion([1, -1], MOVE)
        state = sim.tick()
        self.assertEqual(state.positions, (0.02, -0.02))
        self.assertEqual(state.velocities, (1, -1))
        self.assertEqual(sim.tick().positions, state.positions)
        self.assertEqual(sim.telemetry(READ).velocities, (0, 0))

    def test_invalid_commands_atomic(self):
        sim = Sandbox("mobile")
        sim.plan_motion([1, 1], MOVE)
        for values in ([1], [3, 0], [0, float("nan")], [0, float("inf")],
                       [True, 0], ["1", 0], None):
            with self.subTest(values=values), self.assertRaises(ValueError):
                sim.plan_motion(values, MOVE)
        self.assertEqual(sim.tick().positions, (0.02, 0.02))

    def test_position_boundary(self):
        sim = Sandbox("industrial-6", step_ns=1_000_000_000)
        for _ in range(3):
            sim.plan_motion([1] * 6, MOVE)
            sim.tick()
        with self.assertRaises(ValueError):
            sim.plan_motion([1] * 6, MOVE)
        self.assertEqual(sim.tick().positions, (3,) * 6)
        sim.plan_motion([-1] * 6, MOVE)
        self.assertEqual(sim.tick().positions, (2,) * 6)

    def test_stop_cancels_pending_motion(self):
        sim = Sandbox("mobile")
        sim.plan_motion([1, 1], MOVE)
        sim.stop()
        for _ in range(5):
            sim.stop()
            state = sim.tick()
            self.assertTrue(state.stopped)
            self.assertEqual(state.positions, (0, 0))
            self.assertEqual(state.velocities, (0, 0))
            with self.assertRaises(PermissionError):
                sim.plan_motion([0, 0], MOVE)
        self.assertEqual(state.clock.tick, 5)
        self.assertFalse(hasattr(sim, "reset"))

    def test_determinism(self):
        def trace():
            sim = Sandbox("mobile")
            result = []
            for i in range(20):
                sim.plan_motion([i / 20, -i / 20], MOVE)
                result.append(sim.tick())
            return result
        self.assertEqual(trace(), trace())

    def test_invalid_step(self):
        for step in (0, -1, True, 1.5, 1_000_000_001):
            with self.assertRaises(ValueError):
                Sandbox(step_ns=step)


if __name__ == "__main__":
    unittest.main()
