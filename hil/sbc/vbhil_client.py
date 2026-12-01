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


# Joint waypoints of the real-model controllers (inverse kinematics solved offline).
PICK_WAYPOINTS = (
    (-0.1838, 0.2697, -0.1705, -2.0676, 0.0625, 2.3326, -1.1767, 0.04),   # above the cube, gripper open
    (-0.2237, 0.6270, -0.1156, -2.0520, 0.1498, 2.6713, -1.2365, 0.04),   # fingers around the cube
    (-0.2237, 0.6270, -0.1156, -2.0520, 0.1498, 2.6713, -1.2365, 0.0),    # grip
    (-0.1700, 0.2393, -0.1855, -2.0540, 0.0581, 2.2885, -1.1738, 0.0),    # lift
    (0.2651, 0.2359, 0.0867, -2.0542, -0.0269, 2.2891, -0.4182, 0.0),     # above the target
    (0.2852, 0.6116, 0.0589, -2.0573, -0.0741, 2.6670, -0.3859, 0.0),     # lower
    (0.2852, 0.6116, 0.0589, -2.0573, -0.0741, 2.6670, -0.3859, 0.04),    # release
    (0.2611, 0.2673, 0.0906, -2.0678, -0.0330, 2.3337, -0.4140, 0.04),    # clear
    (0.0, 0.0, 0.0, -1.5708, 0.0, 1.5708, -0.7853, 0.04))                 # home
PUSH_WAYPOINTS = (
    (-1.1069, -1.1177, 1.6385, -2.0917, -1.5708, 0.4639),    # above the start
    (-1.1069, -0.8185, 1.7442, -2.4965, -1.5708, 0.4639),    # flange down behind the box
    (-1.2791, -0.9051, 1.9410, -2.6067, -1.5708, 0.2917),    # push 1/4
    (-1.4800, -0.9644, 2.0808, -2.6872, -1.5708, 0.0908),    # push 2/4
    (-1.7002, -0.9961, 2.1583, -2.7330, -1.5708, -0.1294),   # push 3/4
    (-1.9210, -0.9999, 2.1678, -2.7387, -1.5708, -0.3502),   # push 4/4
    (-1.9211, -1.4802, 1.9755, -2.0661, -1.5708, -0.3503),   # lift
    (-1.5708, -1.5708, 1.5708, -1.5708, -1.5708, 0.0))       # home
BALANCE_GAINS = (0.5, 0.04, 0.0, 0.0, 0.5, 0.04)   # ankle, hip pitch, hip roll: rad per rad tilt, per rad/s
#                 hip yaw, roll, pitch, knee, ankle (x2), torso, shoulder pitch, roll, yaw, elbow (x2)
BALANCE_KP = (400, 400, 400, 600, 400) * 2 + (300,) + (100, 100, 50, 50) * 2    # N m / rad
BALANCE_KD = (10, 10, 10, 12, 10) * 2 + (6,) + (2, 2, 1, 1) * 2                  # N m s / rad
WAVE_ARM = -1.2                            # right shoulder roll while waving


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
    THIGH, KNEE = 1.0, 1.0      # joint sign conventions of the robot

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
                out.append(q0 + ramp * (self.STAND[k] - q0) + (self.SWAY * side, self.THIGH * th, self.KNEE * lift)[k])
        return out


class Walk4(Crawl):
    """Unitree Go2 trot: diagonal leg pairs swing together (mirrors walk4() in vbhil_apps.c);
    legs FL, FR, RL, RR x hip, thigh, calf."""
    PERIOD, STRIDE, LIFT, SWAY, DUTY, STAND_S, START_S = 0.4, 0.15, 0.30, 0.0, 0.5, 1.0, 1.5
    STAND, ORDER, THIGH, KNEE = (0.0, 0.9, -1.8), (0.0, 0.5, 0.5, 0.0), 1.0, -1.0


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


class _Waypoints(_App):
    """Joint-space waypoint player: smooth moves at SPEED x the joint speed limit (mirrors wp_play())."""
    WAYPOINTS, SPEED = (), 0.5

    def __init__(self):
        super().__init__()
        self.wp, self.t0, self.dur, self.start = 0, 0.0, 0.0, None

    def _begin(self, cfg, start, t):
        self.start, self.t0 = list(start), t
        self.dur = max([1.0] + [abs(w - q) / (self.SPEED * v) for w, q, v in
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


class Sweep(_Waypoints):
    """6-axis arm sweeps an object aside on the floor, then returns home (mirrors sweep())."""
    joints = 6
    WAYPOINTS = ((-0.70, 0.80, 1.20, 0.0, 0.60, 0.0), (-0.70, 0.90, 1.45, 0.0, 0.60, 0.0),
                 (0.50, 0.90, 1.45, 0.0, 0.60, 0.0), (0.50, 0.60, 1.00, 0.0, 0.60, 0.0),
                 (0.0,) * 6, (0.0,) * 6)


class Pick(_Waypoints):
    """Franka Panda picks a cube up and places it 0.4 m to the side (mirrors pick()); joint 8 = gripper."""
    joints, SPEED = 8, 0.25
    WAYPOINTS = PICK_WAYPOINTS


class Push(_Waypoints):
    """UR5e lowers the flange behind a box and pushes it along the floor (mirrors push())."""
    joints, SPEED = 6, 0.25
    WAYPOINTS = PUSH_WAYPOINTS


class Balance(_App):
    """Unitree H1 balances on its IMU, squats and waves (mirrors balance() in vbhil_apps.c).

    Tilt comes from a complementary filter (gyro + accelerometer); the ankles correct
    forward / backward lean, the hip-roll joints sideways lean."""
    joints, mode = 19, hp.TORQUE
    KA, KDA, KH, KDH, KR, KDR = BALANCE_GAINS
    KP, KD = BALANCE_KP, BALANCE_KD
    SQUAT_T0, SQUAT_S, SQUAT_DEPTH, WAVE_T0, WAVE_HZ = 4.0, 6.0, 0.30, 3.0, 0.6

    def __init__(self):
        super().__init__()
        self.pitch = self.roll = None

    def step(self, cfg, s, t, dt):
        ax, ay, az = s.accel
        if self.pitch is None:
            self.pitch = self.roll = 0.0
        if ax * ax + ay * ay + az * az > 25.0:          # the accelerometer sees gravity
            pa, ra = math.atan2(-ax, az), math.atan2(ay, az)
            self.pitch = 0.98 * (self.pitch + s.gyro[1] * dt) + 0.02 * pa
            self.roll = 0.98 * (self.roll + s.gyro[0] * dt) + 0.02 * ra
        q = list(self.q0)
        u = (t - self.SQUAT_T0) / self.SQUAT_S                      # squat: down and up again
        depth = self.SQUAT_DEPTH * math.sin(math.pi * u) ** 2 if 0.0 < u < 1.0 else 0.0
        for hip, knee, ankle in ((2, 3, 4), (7, 8, 9)):            # feet flat, torso upright
            q[hip] -= depth
            q[knee] += 2 * depth
            q[ankle] -= depth
            q[ankle] += self.KA * self.pitch + self.KDA * s.gyro[1]
            q[hip] += self.KH * self.pitch + self.KDH * s.gyro[1]
        for hip_roll in (1, 6):
            q[hip_roll] += self.KR * self.roll + self.KDR * s.gyro[0]
        w = _smooth((t - self.WAVE_T0) / 1.0)                       # right arm out, elbow waves
        q[16] += w * WAVE_ARM
        q[18] += w * 0.5 * (1 - math.cos(2 * math.pi * self.WAVE_HZ * max(t - self.WAVE_T0, 0.0)))
        q = [min(max(v, lo), hi) for v, lo, hi in zip(q, cfg.minimum, cfg.maximum)]
        # joint PD in torque mode, as the robot's motor drivers would run it
        return [kp * (qt - qm) - kd * dq for kp, kd, qt, qm, dq in zip(self.KP, self.KD, q, s.position, s.velocity)]


APPS = {"sine": Demo, "crawl": Crawl, "drive": Drive, "sweep": Sweep, "walk4": Walk4, "balance": Balance,
        "pick": Pick, "push": Push}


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
