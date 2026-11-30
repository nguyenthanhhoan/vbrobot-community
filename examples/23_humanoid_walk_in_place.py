"""Humanoid: walking in place with counter-swinging arms.

Scenario: a gait warm-up. Legs alternate (hip flexion + knee lift) and each
arm swings opposite to the leg on the same side, as in human walking. The
example checks the contralateral coordination at every step.
Run: python examples/23_humanoid_walk_in_place.py --steps 6
"""
import argparse
import math

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--steps", type=int, default=6)
args = parser.parse_args()

PERIOD, HIP, KNEE, ARM = 2.4, 0.35, 0.35, 0.3
cell = Cell("humanoid")
NAMES = cell.joint_names()
I = {name: i for i, name in enumerate(NAMES)}


def gait(t):
    s = math.sin(2 * math.pi * t / PERIOD)
    q = [0.0] * len(NAMES)
    for side, sign in (("left", 1.0), ("right", -1.0)):
        phase = sign * s
        lift = max(0.0, phase)
        q[I[f"{side}_hip"]] = HIP * lift
        q[I[f"{side}_knee"]] = KNEE * lift ** 2
        q[I[f"{side}_ankle"]] = -0.5 * HIP * lift
        q[I[f"{side}_shoulder"]] = -ARM * phase        # arm opposite to the same-side leg
    return tuple(q)


cell.start()
t0 = cell.time_s
violations = []


def watch(c, tel):
    q = tel["robot"].positions
    for side in ("left", "right"):
        if q[I[f"{side}_hip"]] > 1e-9 and q[I[f"{side}_shoulder"]] > 0:
            violations.append(round(c.time_s, 2))


error = cell.follow("robot", lambda t: gait(t - t0), round(args.steps / 2 * PERIOD / 0.02), on_tick=watch)
cell.move_to(gait(0.0))
print(f"{args.steps} steps in {cell.time_s:.1f} s, tracking error {error:.1e} rad")
check(error < 1e-9, "gait within velocity limits")
check(not violations, "arms always counter-swing")
cell.finish("23_humanoid_walk_in_place", steps=args.steps, cadence_steps_per_min=round(60 / (PERIOD / 2), 1),
            max_tracking_error_rad=error)
