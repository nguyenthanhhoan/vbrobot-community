import json
import os
import struct
import unittest
from unittest.mock import patch

from vbrobot_community.capabilities import Capability, CapabilityPolicy
from vbrobot_community.isolation import HostProtocol
from vbrobot_community.sandbox import Sandbox
from vbrobot_community.worker_protocol import encode_frame
from vbrobot_community.worker_supervisor import WorkerSupervisor, WorkerFailure


@unittest.skipUnless(os.name == "posix", "POSIX pipe transport required")
class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.sim = Sandbox("mobile")
        self.policy = CapabilityPolicy(frozenset({Capability.READ_TELEMETRY,
                                                  Capability.PLAN_MOTION}))
        self.host = HostProtocol(self.sim, self.policy)
        self.supervisor = WorkerSupervisor(self.sim, self.host)
        self.reader, self.writer = os.pipe()
        self.addCleanup(os.close, self.reader)
        self.addCleanup(self.close_writer)
        os.set_blocking(self.reader, False)

    def close_writer(self):
        if self.writer is not None:
            os.close(self.writer)
            self.writer = None

    def test_valid_exchange(self):
        os.write(self.writer, encode_frame(b'{"op":"telemetry"}'))
        result = json.loads(self.supervisor.receive(self.reader))
        self.assertEqual(result["positions"], [0, 0])
        self.assertFalse(result["physical_release_allowed"])

    def test_oversized_frame(self):
        os.write(self.writer, struct.pack("!I", 16385))
        with self.assertRaises(WorkerFailure):
            self.supervisor.receive(self.reader)
        self.assertTrue(self.sim.tick().stopped)

    def test_truncated_frame(self):
        os.write(self.writer, struct.pack("!I", 10) + b"x")
        self.close_writer()
        with self.assertRaises(WorkerFailure):
            self.supervisor.receive(self.reader)
        self.assertTrue(self.sim.tick().stopped)

    def test_expired_deadline(self):
        self.sim.plan_motion([1, 1], self.policy)
        with patch("vbrobot_community.worker_supervisor.time.monotonic",
                   return_value=self.supervisor._deadline + 1):
            with self.assertRaises(WorkerFailure):
                self.supervisor.receive(self.reader)
        state = self.sim.tick()
        self.assertTrue(state.stopped)
        self.assertEqual(state.positions, (0, 0))

    def test_rejected_request_closes_supervisor(self):
        os.write(self.writer, encode_frame(b'{"op":"reset"}'))
        with self.assertRaises(WorkerFailure):
            self.supervisor.receive(self.reader)
        with self.assertRaises(WorkerFailure):
            self.supervisor.receive(self.reader)
        self.assertTrue(self.sim.tick().stopped)

    def test_blocking_pipe_rejected(self):
        os.set_blocking(self.reader, True)
        with self.assertRaises(WorkerFailure):
            self.supervisor.receive(self.reader)
        self.assertTrue(self.sim.tick().stopped)

    def test_mismatched_host_rejected(self):
        with self.assertRaises(ValueError):
            WorkerSupervisor(Sandbox("mobile"), self.host)
