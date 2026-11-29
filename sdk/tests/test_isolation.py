import json
import unittest

from vbrobot_community.capabilities import Capability, CapabilityPolicy
from vbrobot_community.isolation import HostProtocol, IsolationUnavailable, run_plugin
from vbrobot_community.sandbox import Sandbox


class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.sim = Sandbox("mobile")
        self.policy = CapabilityPolicy(frozenset({
            Capability.READ_TELEMETRY, Capability.PLAN_MOTION}))
        self.host = HostProtocol(self.sim, self.policy)

    def test_execution_disabled(self):
        with self.assertRaises(IsolationUnavailable):
            run_plugin("anything")

    def test_telemetry(self):
        result = json.loads(self.host.handle(b'{"op":"telemetry"}'))
        self.assertEqual(result["positions"], [0, 0])
        self.assertIs(result["physical_release_allowed"], False)

    def test_motion(self):
        result = json.loads(self.host.handle(b'{"op":"plan_motion","velocities":[1,1]}'))
        self.assertTrue(result["accepted"])
        self.assertEqual(self.sim.tick().positions, (0.02, 0.02))

    def test_denied_capability(self):
        host = HostProtocol(self.sim, CapabilityPolicy())
        self.assertIn("error", json.loads(host.handle(b'{"op":"telemetry"}')))
        self.assertTrue(self.sim.tick().stopped)

    def test_invalid_requests(self):
        for payload in (b"", b"x", b"[]", b" " * 16385, b"\xff",
                        b'{"op":"telemetry","op":"telemetry"}',
                        b'{"op":"reset"}', b'{"op":"hardware"}',
                        b'{"op":"telemetry","grants":[]}',
                        b'{"op":"plan_motion","velocities":[NaN,0]}',
                        b'{"op":"plan_motion","velocities":[1e999,0]}'):
            with self.subTest(payload=payload[:80]):
                sim = Sandbox("mobile")
                host = HostProtocol(sim, self.policy)
                sim.plan_motion([1, 1], self.policy)
                self.assertIn("error", json.loads(host.handle(payload)))
                state = sim.tick()
                self.assertTrue(state.stopped)
                self.assertEqual(state.positions, (0, 0))

    def test_stop_cannot_be_reversed(self):
        self.sim.stop()
        self.assertIn("error", json.loads(self.host.handle(
            b'{"op":"plan_motion","velocities":[1,1]}')))
        self.assertTrue(self.sim.tick().stopped)


if __name__ == "__main__":
    unittest.main()
