#!/usr/bin/env python3
"""VBrobot HIL device client for Linux single-board computers (Raspberry Pi, Jetson).

Runs your controller on the SBC against the VBrobot physics simulator, the
same way the microcontroller firmware does: it answers every SENSOR with a
COMMAND computed by ``control()``. Python 3.8+, standard library only (plus
pyserial for --serial). Copy this file and ``hil.py`` from the community SDK
(``sdk/src/vbrobot_community/hil.py``) next to each other, then:

    python3 vbhil_client.py --udp-listen 9870          # simulator sends UDP to this port
    python3 vbhil_client.py --tcp-listen 9870          # simulator connects over TCP
    python3 vbhil_client.py --serial /dev/ttyACM0      # USB serial / UART link
    python3 vbhil_client.py --stdio                    # child process of the simulator

``--app`` picks a sample controller -- the same ones as hil/c/vbhil_apps.c:
sine (default), crawl (quadruped), drive (mobile base), sweep (6-axis arm).
Replace ``control`` with your own controller.
"""
from __future__ import annotations

import argparse
import math
import socket
import sys
import time

try:
    from vbrobot_community import hil as hp
except ImportError:
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sdk" / "src"))  # inside the repository
    try:
        from vbrobot_community import hil as hp
    except ImportError:  # deployed next to a copy of hil.py
        import hil as hp

FW_VERSION = 0x010000
CAPS = hp.CAP_POSITION | hp.CAP_VELOCITY | hp.CAP_TORQUE


class Demo:
    """Same reference controller as vbhil_demo_control() in the C library."""

    def __init__(self, amplitude=0.3, frequency=0.25, kp=4.0, kd=0.4):
        self.amplitude, self.frequency, self.kp, self.kd = amplitude, frequency, kp, kd
        self.q0, self.tick0 = None, 0

    def __call__(self, cfg, s):
        if self.q0 is None or s.tick == 0:
            self.q0, self.tick0 = list(s.position), s.tick
        t = (s.tick - self.tick0) * cfg.period_us * 1e-6
        w = 2 * math.pi * self.frequency
        ramp = min(t, 1.0)
        out = []
        for j in range(cfg.n_joints):
            lo, hi, q0 = cfg.minimum[j], cfg.maximum[j], self.q0[j]
            amp = min(self.amplitude * 0.5 * (hi - lo), 0.9 * (q0 - lo), 0.9 * (hi - q0))
            amp = max(0.0, min(amp, 0.8 * cfg.max_velocity[j] / (w + 1.0)))
            q_ref = q0 + ramp * amp * math.sin(w * t)
            dq_ref = ramp * amp * w * math.cos(w * t) + (amp * math.sin(w * t) if t < 1 else 0.0)
            if cfg.mode == hp.POSITION:
                out.append(q_ref)
            elif cfg.mode == hp.VELOCITY:
                out.append(dq_ref + 5.0 * (q_ref - s.position[j]))
            else:
                e = cfg.max_effort[j]
                out.append(self.kp * e * (q_ref - s.position[j]) + self.kd * e * (dq_ref - s.velocity[j]))
        return out


control = Demo()


def _smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class _App:
    """Sample controller base: remembers the start pose, holds still if the CONFIG does not fit."""
    joints, mode = 0, hp.POSITION

    def __init__(self):
        self.q0, self.tick0 = None, 0

    def __call__(self, cfg, s):
        if self.q0 is None or s.tick == 0:
            self.__init__()
            self.q0, self.tick0 = list(s.position), s.tick
        dt = cfg.period_us * 1e-6
        t = (s.tick - self.tick0) * dt
        if cfg.n_joints != self.joints or cfg.mode != self.mode:
            return list(self.q0) if cfg.mode == hp.POSITION else [0.0] * cfg.n_joints
        return self.step(cfg, s, t, dt)


class Crawl(_App):
    """Quadruped crawl gait (mirrors crawl() in vbhil_apps.c)."""
    joints, PERIOD, STRIDE, LIFT, SWAY, DUTY, STAND_S, START_S = 12, 3.0, 0.20, 0.25, 0.04, 0.25, 3.0, 3.5
    STAND, ORDER = (0.0, -0.6, 1.2), (0.25, 0.75, 0.0, 0.5)

    def step(self, cfg, s, t, dt):
        ramp, tg = _smooth(t / self.STAND_S), t - self.START_S
        side = math.sin(2 * math.pi * ((tg / self.PERIOD) % 1.0 - 0.125)) if tg > 0 else 0.0
        out = []
        for leg in range(4):
            th = lift = 0.0
            if tg > 0:
                p = (tg / self.PERIOD - self.ORDER[leg] + 1.0) % 1.0
                if p < self.DUTY:
                    th = self.STRIDE - 2 * self.STRIDE * _smooth(p / self.DUTY)
                    lift = self.LIFT * math.sin(math.pi * p / self.DUTY)
                else:
                    th = -self.STRIDE + 2 * self.STRIDE * (p - self.DUTY) / (1 - self.DUTY)
            for k in range(3):
                q0 = self.q0[leg * 3 + k]
                out.append(q0 + ramp * (self.STAND[k] - q0) + (self.SWAY * side, th, lift)[k])
        return out


class Drive(_App):
    """Differential base drives a square, closing the heading loop on the gyro (mirrors drive())."""
    joints, mode, SPEED, SIDE_S, TURN_MAX, TURN_MIN = 2, hp.VELOCITY, 1.6, 3.0, 1.6, 0.9

    def __init__(self):
        super().__init__()
        self.yaw = self.yaw_goal = self.seg_t0 = 0.0
        self.seg = 0

    def step(self, cfg, s, t, dt):
        self.yaw += s.gyro[2] * dt
        ts, left, right = t - self.seg_t0, 0.0, 0.0
        if self.seg < 8:
            if self.seg % 2 == 0:
                v = self.SPEED * _smooth(ts / 0.5) * _smooth((self.SIDE_S - ts) / 0.5)
                dv = 2.0 * (self.yaw_goal - self.yaw)
                left, right = v - dv, v + dv
                if ts >= self.SIDE_S:
                    self.seg, self.seg_t0 = self.seg + 1, t
                    self.yaw_goal += math.pi / 2
            else:
                err = self.yaw_goal - self.yaw
                w = min(self.TURN_MAX, max(-self.TURN_MAX, 4.0 * err))
                if abs(w) < self.TURN_MIN:
                    w = self.TURN_MIN if err > 0 else -self.TURN_MIN
                left, right = -w, w
                if abs(err) < 0.03 and ts > 0.3:
                    self.seg, self.seg_t0 = self.seg + 1, t
        return [left, right]


class Sweep(_App):
    """6-axis arm sweeps an object aside on the floor, then returns home (mirrors sweep())."""
    joints = 6
    WAYPOINTS = ((-0.70, 0.80, 1.20, 0.0, 0.60, 0.0), (-0.70, 0.90, 1.45, 0.0, 0.60, 0.0),
                 (0.50, 0.90, 1.45, 0.0, 0.60, 0.0), (0.50, 0.60, 1.00, 0.0, 0.60, 0.0),
                 (0.0,) * 6, (0.0,) * 6)

    def __init__(self):
        super().__init__()
        self.wp, self.t0, self.dur, self.start = 0, 0.0, 0.0, None

    def _begin(self, cfg, start, t):
        self.start, self.t0 = list(start), t
        self.dur = max([1.0] + [abs(w - q) / (0.5 * v) for w, q, v in
                                zip(self.WAYPOINTS[self.wp], start, cfg.max_velocity) if v > 0])

    def step(self, cfg, s, t, dt):
        if self.start is None:
            self._begin(cfg, self.q0, t)
        a = _smooth((t - self.t0) / self.dur)
        out = [q + a * (w - q) for q, w in zip(self.start, self.WAYPOINTS[self.wp])]
        if t - self.t0 >= self.dur + 0.3 and self.wp < len(self.WAYPOINTS) - 1:
            self.wp += 1
            self._begin(cfg, self.WAYPOINTS[self.wp - 1], t)
        return out


APPS = {"sine": Demo, "crawl": Crawl, "drive": Drive, "sweep": Sweep}


class Device:
    """Device-side state machine (mirrors hil/c/vbhil_device.c)."""

    def __init__(self, board, controller):
        self.board, self.controller = board, controller
        self.session, self.seq = 0, 0
        self.cfg, self.configured, self.stopped = None, False, False
        self.rx = hp.Receiver()
        self.commands = 0

    def _emit(self, body):
        self.seq += 1
        return hp.encode(hp.Message(self.session, self.seq, body))

    def hello(self):
        return self._emit(hp.Hello(max_joints=hp.MAX_JOINTS, caps=CAPS, fw_version=FW_VERSION, board=self.board))

    def feed(self, data):
        out = b""
        for m in self.rx.feed(data):
            out += self._handle(m)
        return out

    def _handle(self, m):
        b = m.body
        if m.type == hp.CONFIG:
            self.session, self.configured, self.stopped = m.session, False, True
            ok = 100 <= b.period_us <= 1_000_000 and all(
                hp.finite([lo, hi, v, e]) and lo < hi and v > 0 and e > 0
                for lo, hi, v, e in zip(b.minimum, b.maximum, b.max_velocity, b.max_effort))
            if not ok:
                return self._emit(hp.Fault(code=hp.FAULT_BAD_CONFIG))
            if not CAPS & (1 << b.mode):
                return self._emit(hp.Fault(code=hp.FAULT_UNSUPPORTED_MODE))
            self.cfg, self.configured, self.stopped = b, True, False
            return self._emit(hp.Ready(n_joints=b.n_joints, mode=b.mode))
        if m.type == hp.SENSOR:
            if not self.configured:
                return self._emit(hp.Fault(code=hp.FAULT_NOT_CONFIGURED))
            if m.session != self.session:
                return b""
            if b.flags & hp.SENSOR_STOPPED:
                self.stopped = True
            if self.stopped or len(b.position) != self.cfg.n_joints:
                return b""
            values = list(self.controller(self.cfg, b))
            c = self.cfg
            for j, v in enumerate(values):
                if not hp.finite([v]):
                    v = b.position[j] if c.mode == hp.POSITION else 0.0
                if c.mode == hp.POSITION:
                    v = min(max(v, c.minimum[j]), c.maximum[j])
                elif c.mode == hp.VELOCITY:
                    v = min(max(v, -c.max_velocity[j]), c.max_velocity[j])
                else:
                    v = min(max(v, -c.max_effort[j]), c.max_effort[j])
                values[j] = v
            self.commands += 1
            return self._emit(hp.Command(tick=b.tick, mode=c.mode, value=values))
        if m.type == hp.STOP and m.session == self.session:
            self.stopped = True
        return b""


def serve_stdio(dev):
    out, inp = sys.stdout.buffer, sys.stdin.buffer
    out.write(dev.hello())
    out.flush()
    while True:
        chunk = inp.read1(4096) if hasattr(inp, "read1") else inp.read(1)
        if not chunk:
            return
        reply = dev.feed(chunk)
        if reply:
            out.write(reply)
            out.flush()


def serve_udp(dev, port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", port))
    print(f"vbhil: listening on UDP {port}", file=sys.stderr)
    while True:
        data, peer = sock.recvfrom(65536)
        reply = dev.feed(data)
        if reply:
            sock.sendto(reply, peer)


def serve_tcp(dev, port):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(1)
    print(f"vbhil: listening on TCP {port}", file=sys.stderr)
    while True:
        conn, _ = srv.accept()
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        with conn:
            conn.sendall(dev.hello())
            while True:
                data = conn.recv(65536)
                if not data:
                    break
                reply = dev.feed(data)
                if reply:
                    conn.sendall(reply)


def serve_serial(dev, port, baud):
    import serial  # pyserial
    link = serial.Serial(port, baudrate=baud, timeout=0.05)
    last_hello = 0.0
    while True:
        if not dev.configured and time.monotonic() - last_hello > 0.5:
            link.write(dev.hello())
            last_hello = time.monotonic()
        data = link.read(link.in_waiting or 1)
        if data:
            reply = dev.feed(data)
            if reply:
                link.write(reply)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--stdio", action="store_true")
    g.add_argument("--udp-listen", type=int, metavar="PORT")
    g.add_argument("--tcp-listen", type=int, metavar="PORT")
    g.add_argument("--serial", metavar="DEVICE")
    p.add_argument("--baud", type=int, default=921600)
    p.add_argument("--board", default="linux-sbc")
    p.add_argument("--app", choices=sorted(APPS), default="sine", help="sample controller")
    a = p.parse_args(argv)
    dev = Device(a.board, APPS[a.app]() if a.app != "sine" else control)
    try:
        if a.stdio:
            serve_stdio(dev)
        elif a.udp_listen:
            serve_udp(dev, a.udp_listen)
        elif a.tcp_listen:
            serve_tcp(dev, a.tcp_listen)
        else:
            serve_serial(dev, a.serial, a.baud)
    except KeyboardInterrupt:
        pass
    print(f"vbhil: {dev.commands} commands, {dev.rx.errors} bad frames", file=sys.stderr)


if __name__ == "__main__":
    main()
