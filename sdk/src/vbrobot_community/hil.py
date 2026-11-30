"""VBrobot hardware-in-the-loop (HIL) wire protocol, version 1 -- pure Python.

Byte-for-byte compatible with the C99 library in ``hil/c`` (the firmware and
the virtual MCU use that one). A frame is ``COBS(payload) + b"\\x00"`` where::

    payload = header(12) | body | CRC-32C(4, little-endian)
    header  = b"VB" | version | type | session (u32) | seq (u32)

This module only encodes and decodes messages; it never opens a port or
drives hardware. ``hil/sbc/vbhil_client.py`` uses it on Linux single-board
computers, and the VBrobot core uses the same format on the simulator side.
"""
from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field

VERSION = 1
HEADER = struct.Struct("<2sBBII")
MAX_JOINTS = 64
MAX_CONTACTS = 16
BOARD_SIZE = 16

HELLO, CONFIG, READY, SENSOR, COMMAND, STOP, FAULT, HEARTBEAT = range(1, 9)
TYPE_NAMES = {HELLO: "HELLO", CONFIG: "CONFIG", READY: "READY", SENSOR: "SENSOR",
              COMMAND: "COMMAND", STOP: "STOP", FAULT: "FAULT", HEARTBEAT: "HEARTBEAT"}
POSITION, VELOCITY, TORQUE = 0, 1, 2
MODE_NAMES = {POSITION: "position", VELOCITY: "velocity", TORQUE: "torque"}
CAP_POSITION, CAP_VELOCITY, CAP_TORQUE = 1, 2, 4
SENSOR_STOPPED = 0x01
FAULT_BAD_CONFIG, FAULT_UNSUPPORTED_MODE, FAULT_NOT_CONFIGURED = 1, 2, 3

PAYLOAD_MAX = HEADER.size + max(8 + 12 * MAX_JOINTS + 24 + 4 * MAX_CONTACTS, 8 + 16 * MAX_JOINTS) + 4
FRAME_MAX = PAYLOAD_MAX + PAYLOAD_MAX // 254 + 2


class ProtocolError(ValueError):
    """A frame that is not a valid VBrobot HIL v1 message."""


# ---- CRC-32C and COBS --------------------------------------------------------
def _crc_table():
    table = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ (0x82F63B78 if c & 1 else 0)
        table.append(c)
    return tuple(table)


_CRC = _crc_table()


def crc32c(data: bytes) -> int:
    crc = 0xFFFFFFFF
    for b in data:
        crc = (crc >> 8) ^ _CRC[(crc ^ b) & 0xFF]
    return crc ^ 0xFFFFFFFF


def cobs_encode(data: bytes) -> bytes:
    out = bytearray(b"\x00")
    code_at, code = 0, 1
    for b in data:
        if b == 0:
            out[code_at] = code
            code_at, code = len(out), 1
            out.append(0)
        else:
            out.append(b)
            code += 1
            if code == 0xFF:
                out[code_at] = code
                code_at, code = len(out), 1
                out.append(0)
    out[code_at] = code
    return bytes(out)


def cobs_decode(data: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        code = data[i]
        i += 1
        if code == 0 or i + code - 1 > n or 0 in data[i:i + code - 1]:
            raise ProtocolError("cobs")
        out += data[i:i + code - 1]
        i += code - 1
        if code != 0xFF and i < n:
            out.append(0)
    return bytes(out)


# ---- messages ------------------------------------------------------------------
@dataclass
class Hello:
    max_joints: int
    caps: int
    fw_version: int
    board: str
    proto_version: int = VERSION
    TYPE = HELLO


@dataclass
class Config:
    mode: int
    period_us: int
    minimum: list
    maximum: list
    max_velocity: list
    max_effort: list
    n_contacts: int = 0
    flags: int = 0
    TYPE = CONFIG

    @property
    def n_joints(self):
        return len(self.minimum)


@dataclass
class Ready:
    n_joints: int
    mode: int
    TYPE = READY


@dataclass
class Sensor:
    tick: int
    position: list
    velocity: list
    effort: list
    gyro: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    accel: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    contact: list = field(default_factory=list)
    flags: int = 0
    TYPE = SENSOR


@dataclass
class Command:
    tick: int
    mode: int
    value: list
    TYPE = COMMAND


@dataclass
class Stop:
    code: int
    TYPE = STOP


@dataclass
class Fault:
    code: int
    TYPE = FAULT


@dataclass
class Heartbeat:
    uptime_ms: int
    TYPE = HEARTBEAT


@dataclass
class Message:
    session: int
    seq: int
    body: object

    @property
    def type(self):
        return self.body.TYPE


def _floats(values, count, what):
    values = list(values)
    if len(values) != count:
        raise ProtocolError(f"{what}: expected {count} values")
    return values


def _body(body) -> bytes:
    t = body.TYPE
    if t == HELLO:
        board = body.board.encode("ascii")[:BOARD_SIZE - 1].ljust(BOARD_SIZE, b"\x00")
        return struct.pack("<BBHI", body.proto_version, body.max_joints, body.caps, body.fw_version) + board
    if t == CONFIG:
        n = body.n_joints
        if not 1 <= n <= MAX_JOINTS or body.mode not in MODE_NAMES or not 0 <= body.n_contacts <= MAX_CONTACTS:
            raise ProtocolError("range")
        cols = [_floats(c, n, "config") for c in (body.minimum, body.maximum, body.max_velocity, body.max_effort)]
        rows = [v for j in range(n) for v in (cols[0][j], cols[1][j], cols[2][j], cols[3][j])]
        return struct.pack("<BBBBI", n, body.mode, body.n_contacts, body.flags, body.period_us) + \
            struct.pack(f"<{4 * n}f", *rows)
    if t == READY:
        return struct.pack("<BBH", body.n_joints, body.mode, 0)
    if t == SENSOR:
        n, c = len(body.position), len(body.contact)
        if not 1 <= n <= MAX_JOINTS or c > MAX_CONTACTS:
            raise ProtocolError("range")
        vel, eff = _floats(body.velocity, n, "velocity"), _floats(body.effort, n, "effort")
        rows = [v for j in range(n) for v in (body.position[j], vel[j], eff[j])]
        tail = _floats(body.gyro, 3, "gyro") + _floats(body.accel, 3, "accel") + list(body.contact)
        return struct.pack("<IBBBB", body.tick, n, body.flags, c, 0) + struct.pack(f"<{3 * n + 6 + c}f", *rows, *tail)
    if t == COMMAND:
        n = len(body.value)
        if not 1 <= n <= MAX_JOINTS or body.mode not in MODE_NAMES:
            raise ProtocolError("range")
        return struct.pack("<IBBH", body.tick, body.mode, n, 0) + struct.pack(f"<{n}f", *body.value)
    if t in (STOP, FAULT):
        return struct.pack("<HH", body.code, 0)
    if t == HEARTBEAT:
        return struct.pack("<I", body.uptime_ms)
    raise ProtocolError("type")


def encode(msg: Message) -> bytes:
    """Encode one message as a complete frame (with the trailing 0x00)."""
    payload = HEADER.pack(b"VB", VERSION, msg.type, msg.session & 0xFFFFFFFF, msg.seq & 0xFFFFFFFF) + _body(msg.body)
    payload += struct.pack("<I", crc32c(payload))
    return cobs_encode(payload) + b"\x00"


def _unpack(fmt, data, offset):
    return struct.unpack_from(fmt, data, offset)


def _decode_body(t, b):
    n_b = len(b)
    if t == HELLO:
        if n_b != 8 + BOARD_SIZE:
            raise ProtocolError("length")
        pv, mj, caps, fw = _unpack("<BBHI", b, 0)
        board = b[8:].split(b"\x00", 1)[0].decode("ascii", "replace")
        return Hello(max_joints=mj, caps=caps, fw_version=fw, board=board, proto_version=pv)
    if t == CONFIG:
        if n_b < 8:
            raise ProtocolError("length")
        n, mode, nc, flags, period = _unpack("<BBBBI", b, 0)
        if not 1 <= n <= MAX_JOINTS or mode not in MODE_NAMES or nc > MAX_CONTACTS:
            raise ProtocolError("range")
        if n_b != 8 + 16 * n:
            raise ProtocolError("length")
        v = _unpack(f"<{4 * n}f", b, 8)
        return Config(mode=mode, period_us=period, minimum=list(v[0::4]), maximum=list(v[1::4]),
                      max_velocity=list(v[2::4]), max_effort=list(v[3::4]), n_contacts=nc, flags=flags)
    if t == READY:
        if n_b != 4:
            raise ProtocolError("length")
        n, mode, _ = _unpack("<BBH", b, 0)
        return Ready(n_joints=n, mode=mode)
    if t == SENSOR:
        if n_b < 8:
            raise ProtocolError("length")
        tick, n, flags, nc, _ = _unpack("<IBBBB", b, 0)
        if not 1 <= n <= MAX_JOINTS or nc > MAX_CONTACTS:
            raise ProtocolError("range")
        if n_b != 8 + 12 * n + 24 + 4 * nc:
            raise ProtocolError("length")
        v = _unpack(f"<{3 * n + 6 + nc}f", b, 8)
        rows = v[:3 * n]
        return Sensor(tick=tick, position=list(rows[0::3]), velocity=list(rows[1::3]), effort=list(rows[2::3]),
                      gyro=list(v[3 * n:3 * n + 3]), accel=list(v[3 * n + 3:3 * n + 6]),
                      contact=list(v[3 * n + 6:]), flags=flags)
    if t == COMMAND:
        if n_b < 8:
            raise ProtocolError("length")
        tick, mode, n, _ = _unpack("<IBBH", b, 0)
        if not 1 <= n <= MAX_JOINTS or mode not in MODE_NAMES:
            raise ProtocolError("range")
        if n_b != 8 + 4 * n:
            raise ProtocolError("length")
        return Command(tick=tick, mode=mode, value=list(_unpack(f"<{n}f", b, 8)))
    if t in (STOP, FAULT):
        if n_b != 4:
            raise ProtocolError("length")
        return (Stop if t == STOP else Fault)(code=_unpack("<H", b, 0)[0])
    if t == HEARTBEAT:
        if n_b != 4:
            raise ProtocolError("length")
        return Heartbeat(uptime_ms=_unpack("<I", b, 0)[0])
    raise ProtocolError("type")


def decode(frame: bytes) -> Message:
    """Decode one frame given without its trailing 0x00 delimiter."""
    payload = cobs_decode(frame)
    if len(payload) < HEADER.size + 4:
        raise ProtocolError("short")
    if struct.unpack_from("<I", payload, len(payload) - 4)[0] != crc32c(payload[:-4]):
        raise ProtocolError("crc")
    magic, version, t, session, seq = HEADER.unpack_from(payload, 0)
    if magic != b"VB":
        raise ProtocolError("magic")
    if version != VERSION:
        raise ProtocolError("version")
    return Message(session=session, seq=seq, body=_decode_body(t, payload[HEADER.size:-4]))


class Receiver:
    """Splits a byte stream (UART, USB CDC, TCP) into messages."""

    def __init__(self):
        self._buf = bytearray()
        self._overflow = False
        self.errors = 0

    def feed(self, data: bytes):
        """Yield every complete message in ``data``; malformed frames are counted and dropped."""
        for b in data:
            if b:
                if len(self._buf) < FRAME_MAX:
                    self._buf.append(b)
                else:
                    self._overflow = True
                continue
            frame, overflow = bytes(self._buf), self._overflow
            self._buf.clear()
            self._overflow = False
            if overflow:
                self.errors += 1
                continue
            if not frame:
                continue
            try:
                yield decode(frame)
            except (ProtocolError, struct.error):
                self.errors += 1


def finite(values) -> bool:
    return all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)


def frame_bytes(n_joints: int, n_contacts: int = 0) -> dict:
    """Worst-case wire size of SENSOR and COMMAND frames, for link budgeting."""
    def size(body):
        payload = HEADER.size + body + 4
        return payload + payload // 254 + 2
    return {"sensor": size(8 + 12 * n_joints + 24 + 4 * n_contacts), "command": size(8 + 4 * n_joints)}


def max_tick_hz(n_joints: int, bits_per_second: float, *, n_contacts: int = 0, headroom: float = 0.7,
                bits_per_byte: int = 10) -> float:
    """Highest lockstep tick rate a serial link of ``bits_per_second`` can carry (8N1 by default)."""
    sizes = frame_bytes(n_joints, n_contacts)
    return headroom * bits_per_second / (bits_per_byte * (sizes["sensor"] + sizes["command"]))
