import io
import struct
import unittest
from unittest.mock import patch

from vbrobot_community.worker_protocol import (
    WorkerLimits, encode_frame, read_frame, apply_worker_limits,
)


class WorkerProtocolTests(unittest.TestCase):
    def test_roundtrip(self):
        stream = io.BytesIO(encode_frame(b"{}") + encode_frame(b"x" * 16384))
        self.assertEqual(read_frame(stream), b"{}")
        self.assertEqual(read_frame(stream), b"x" * 16384)

    def test_invalid_payload(self):
        for value in (b"", b"x" * 16385, "text", bytearray(b"x")):
            with self.assertRaises(ValueError):
                encode_frame(value)

    def test_invalid_length(self):
        for size in (0, 16385, 2**32 - 1):
            with self.assertRaises(ValueError):
                read_frame(io.BytesIO(struct.pack("!I", size)))

    def test_truncated_frame(self):
        for value in (b"", b"\x00", struct.pack("!I", 4) + b"x"):
            with self.assertRaises(EOFError):
                read_frame(io.BytesIO(value))

    def test_limits(self):
        self.assertEqual(WorkerLimits().cpu_seconds, 2)
        for kwargs in ({"cpu_seconds": 0}, {"memory_bytes": 2**30},
                       {"wall_seconds": 31}, {"open_files": True}):
            with self.assertRaises(ValueError):
                WorkerLimits(**kwargs)

    @patch("sys.platform", "darwin")
    def test_unsupported_platform(self):
        with self.assertRaises(RuntimeError):
            apply_worker_limits(WorkerLimits())
