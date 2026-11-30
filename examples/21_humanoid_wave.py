"""Humanoid: greeting - turn the head, raise the arm and wave.

Scenario: a reception/service humanoid greets a visitor. The wave is a
sinusoid on the right elbow, kept below the elbow velocity limit so the core
never has to reject it; joints are addressed by name, not by index.
Run: python examples/21_humanoid_wave.py --waves 3
"""
import argparse
import math

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--waves", type=int, default=3)
args = parser.parse_args()

cell = Cell("humanoid")
NAMES = cell.joint_names()


def pose(**joints):
    unknown = set(joints) - set(NAMES)
    check(not unknown, f"unknown joints {unknown}")
    return tuple(joints.get(name, 0.0) for name in NAMES)


ARM_UP = dict(neck=0.4, right_shoulder=1.6, right_elbow=1.0)
PERIOD, AMPLITUDE = 2.2, 0.4

cell.start()
cell.move_to(pose(**ARM_UP), speed=0.7)
t0 = cell.time_s


def wave(t):
    return pose(**{**ARM_UP, "right_elbow": 1.0 + AMPLITUDE * math.sin(2 * math.pi * (t - t0) / PERIOD)})


error = cell.follow("robot", wave, round(args.waves * PERIOD / 0.02))
cell.move_to(pose(), speed=0.7)

print(f"waved {args.waves} times, elbow peak speed {AMPLITUDE * 2 * math.pi / PERIOD:.2f} rad/s (limit 1.2)")
check(error < 1e-9, "wave tracked exactly within limits")
check(max(map(abs, cell.positions())) < 1e-9, "back to the neutral pose")
cell.finish("21_humanoid_wave", waves=args.waves, max_tracking_error_rad=error)
