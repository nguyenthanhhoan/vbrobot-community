"""Humanoid: squat repetitions with an upright-torso constraint.

Scenario: an exercise/balance routine. Hip, knee and ankle move together so
that hip + ankle - knee = 0 (the torso stays vertical) at every step; the
example computes pelvis height from leg geometry and reports squat depth.
Run: python examples/22_humanoid_squat.py --reps 3
"""
import argparse
import math

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--reps", type=int, default=3)
args = parser.parse_args()

THIGH = SHANK = 0.4                     # synthetic link lengths (m)
cell = Cell("humanoid")
NAMES = cell.joint_names()
I = {name: i for i, name in enumerate(NAMES)}


def legs(hip, knee, ankle):
    q = [0.0] * len(NAMES)
    for side in ("left", "right"):
        q[I[f"{side}_hip"]], q[I[f"{side}_knee"]], q[I[f"{side}_ankle"]] = hip, knee, ankle
    q[I["left_shoulder"]] = q[I["right_shoulder"]] = 0.8 * knee      # arms forward for balance
    return tuple(q)


def pelvis_height(q):
    ankle, knee = q[I["left_ankle"]], q[I["left_knee"]]
    return SHANK * math.cos(ankle) + THIGH * math.cos(ankle - knee)


def torso_pitch(q):
    return q[I["left_hip"]] + q[I["left_ankle"]] - q[I["left_knee"]]


STAND, DEEP = legs(0.0, 0.0, 0.0), legs(0.55, 1.1, 0.55)
cell.start()
pitches, heights = [], []


def watch(c, tel):
    q = tel["robot"].positions
    pitches.append(abs(torso_pitch(q)))
    heights.append(pelvis_height(q))


for rep in range(args.reps):
    cell.move_to(DEEP, speed=0.6, on_tick=watch)
    cell.hold(10, on_tick=watch)
    cell.move_to(STAND, speed=0.6, on_tick=watch)
    print(f"rep {rep + 1}: depth {(max(heights) - min(heights)) * 100:.1f} cm")

check(max(pitches) < 1e-9, "torso stays upright during every squat")
cell.finish("22_humanoid_squat", reps=args.reps, squat_depth_m=round(max(heights) - min(heights), 3),
            max_torso_pitch_rad=max(pitches))
