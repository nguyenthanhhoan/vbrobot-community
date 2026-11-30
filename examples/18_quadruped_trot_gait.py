"""Quadruped: trot gait generator (diagonal leg pairs).

Scenario: a central pattern generator drives the trot - front-left with
rear-right, front-right with rear-left, half a period apart. The gait is
tracked step by step; the example verifies diagonal symmetry and that the
trajectory never exceeds the joint velocity limits (zero tracking error).
Run: python examples/18_quadruped_trot_gait.py --cycles 4
"""
import argparse
import math

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--cycles", type=int, default=4)
parser.add_argument("--period", type=float, default=2.5)
args = parser.parse_args()

STAND_THIGH, STAND_KNEE = 0.6, -1.2
SWING, LIFT = 0.25, 0.28
PHASE = {"fl": 0.0, "rr": 0.0, "fr": math.pi, "rl": math.pi}


def gait(t):
    q = []
    for leg in ("fl", "fr", "rl", "rr"):
        s = math.sin(2 * math.pi * t / args.period + PHASE[leg])
        q += [0.0, STAND_THIGH + SWING * s, STAND_KNEE - LIFT * max(0.0, s) ** 2]
    return tuple(q)


cell = Cell("quadruped")
cell.start()
cell.move_to(gait(0.0), speed=0.6)                   # stand in the gait's start posture
t0 = cell.time_s
asymmetry = []


def watch(c, tel):
    q = tel["robot"].positions
    asymmetry.append(max(abs(q[i] - q[9 + i]) + abs(q[3 + i] - q[6 + i]) for i in range(3)))


ticks = round(args.cycles * args.period / 0.02)
error = cell.follow("robot", lambda t: gait(t - t0), ticks, on_tick=watch)
cell.move_to(gait(0.0), speed=0.6)

print(f"trot: {args.cycles} cycles, {2 * args.cycles} diagonal steps, tracking error {error:.1e} rad")
check(error < 1e-9, "gait stays inside velocity limits")
check(max(asymmetry) < 1e-12, "diagonal legs move identically")
cell.finish("18_quadruped_trot_gait", cycles=args.cycles, period_s=args.period, steps=2 * args.cycles,
            max_tracking_error_rad=error)
