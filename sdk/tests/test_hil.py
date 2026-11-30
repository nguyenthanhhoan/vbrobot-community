import random
import struct
import unittest
from pathlib import Path

from vbrobot_community import hil

GOLDEN = Path(__file__).resolve().parents[2] / "hil" / "c" / "golden_vectors.txt"


def sample(t):
    """Same messages as sample() in hil/c/test_vbhil.c."""
    f32 = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
    bodies = {
        hil.HELLO: hil.Hello(max_joints=64, caps=7, fw_version=0x010203, board="esp32-devkit"),
        hil.CONFIG: hil.Config(mode=hil.TORQUE, period_us=2000, n_contacts=2,
                               minimum=[-1.5 - j for j in range(3)], maximum=[1.25 + j for j in range(3)],
                               max_velocity=[2.0] * 3, max_effort=[40.0 + j for j in range(3)]),
        hil.READY: hil.Ready(n_joints=3, mode=hil.TORQUE),
        hil.SENSOR: hil.Sensor(tick=42, position=[0.125 * (j + 1) for j in range(3)],
                               velocity=[-0.5 * j for j in range(3)], effort=[3.0 + j for j in range(3)],
                               gyro=[0.0, 0.0, f32(0.01)], accel=[0.0, 0.0, f32(9.81)], contact=[12.5, 0.0]),
        hil.COMMAND: hil.Command(tick=42, mode=hil.TORQUE, value=[1.0, -2.0, 0.0]),
        hil.STOP: hil.Stop(code=3),
        hil.FAULT: hil.Fault(code=1),
        hil.HEARTBEAT: hil.Heartbeat(uptime_ms=123456),
    }
    return hil.Message(session=0xA1B2C3D4, seq=7, body=bodies[t])


class TestPrimitives(unittest.TestCase):
    def test_crc32c_check_value(self):
        self.assertEqual(hil.crc32c(b"123456789"), 0xE3069283)

    def test_cobs(self):
        self.assertEqual(hil.cobs_encode(bytes([0x11, 0, 0, 0x22, 0])), bytes([2, 0x11, 1, 2, 0x22, 1]))
        rng = random.Random(1)
        for n in (0, 1, 253, 254, 255, 600, 1100):
            data = bytes(rng.choice([0, 1, 7, 255]) if rng.random() < 0.3 else rng.randrange(256) for _ in range(n))
            enc = hil.cobs_encode(data)
            self.assertNotIn(0, enc)
            self.assertEqual(hil.cobs_decode(enc), data)
        with self.assertRaises(hil.ProtocolError):
            hil.cobs_decode(bytes([5, 1, 2]))


class TestMessages(unittest.TestCase):
    def test_golden_vectors_match_the_c_library(self):
        lines = GOLDEN.read_text().split()
        golden = {int(t): bytes.fromhex(h) for t, h in zip(lines[0::2], lines[1::2])}
        self.assertEqual(sorted(golden), list(range(1, 9)))
        for t, frame in golden.items():
            self.assertEqual(hil.encode(sample(t)), frame, hil.TYPE_NAMES[t])
            self.assertEqual(hil.decode(frame[:-1]), sample(t))

    def test_every_bit_flip_is_rejected(self):
        for t in range(1, 9):
            frame = hil.encode(sample(t))[:-1]
            for i in range(len(frame)):
                for bit in range(8):
                    bad = bytearray(frame)
                    bad[i] ^= 1 << bit
                    with self.assertRaises((hil.ProtocolError, struct.error)):
                        hil.decode(bytes(bad))

    def test_range_checks(self):
        with self.assertRaises(hil.ProtocolError):
            hil.encode(hil.Message(1, 1, hil.Command(tick=0, mode=hil.TORQUE, value=[])))
        with self.assertRaises(hil.ProtocolError):
            hil.encode(hil.Message(1, 1, hil.Command(tick=0, mode=9, value=[1.0])))
        with self.assertRaises(hil.ProtocolError):
            hil.encode(hil.Message(1, 1, hil.Sensor(tick=0, position=[0.0] * 65, velocity=[0.0] * 65,
                                                    effort=[0.0] * 65)))

    def test_42_joint_humanoid_frame_fits(self):
        n = 42
        msg = hil.Message(9, 1, hil.Sensor(tick=1, position=[0.1] * n, velocity=[0.0] * n, effort=[1.0] * n,
                                           contact=[0.0] * 4))
        frame = hil.encode(msg)
        self.assertLessEqual(len(frame), hil.frame_bytes(n, 4)["sensor"])  # worst-case COBS bound
        self.assertLessEqual(len(frame), hil.FRAME_MAX)
        self.assertEqual(hil.decode(frame[:-1]).body.position[41], struct.unpack("<f", struct.pack("<f", 0.1))[0])

    def test_link_budget(self):
        # 42 joints over 921600-baud UART: well under 100 Hz; a 6-axis arm runs several hundred Hz.
        self.assertLess(hil.max_tick_hz(42, 921600, n_contacts=4), 100)
        self.assertGreater(hil.max_tick_hz(6, 921600), 300)
        self.assertGreater(hil.max_tick_hz(42, 12e6, bits_per_byte=8), 500)


class TestReceiver(unittest.TestCase):
    def test_stream_with_noise_and_split_reads(self):
        rx = hil.Receiver()
        stream = b"\x13\x37\x00" + hil.encode(sample(hil.SENSOR)) + b"\x00" + hil.encode(sample(hil.HEARTBEAT))
        got = []
        for i in range(0, len(stream), 7):
            got += list(rx.feed(stream[i:i + 7]))
        self.assertEqual([m.type for m in got], [hil.SENSOR, hil.HEARTBEAT])
        self.assertEqual(rx.errors, 1)

    def test_overflow_is_dropped_then_recovers(self):
        rx = hil.Receiver()
        self.assertEqual(list(rx.feed(b"\x55" * (hil.FRAME_MAX + 3) + b"\x00")), [])
        self.assertEqual(rx.errors, 1)
        self.assertEqual(len(list(rx.feed(hil.encode(sample(hil.COMMAND))))), 1)


if __name__ == "__main__":
    unittest.main()
