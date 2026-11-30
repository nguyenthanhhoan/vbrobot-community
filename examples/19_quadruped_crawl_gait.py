"""Quadruped: statically stable crawl gait (one leg in the air at a time).

Scenario: on rough or slippery ground a quadruped crawls - legs swing one by
one in the order FL, RR, FR, RL while the other three stay on the ground. The
example builds the gait from keyframes and verifies the stability rule at
every simulation step.
Run: python examples/19_quadruped_crawl_gait.py --cycles 2
"""
import argparse

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--cycles", type=int, default=2)
args = parser.parse_args()

LEGS = ("fl", "fr", "rl", "rr")
ORDER = ("fl", "rr", "fr", "rl")
STAND = {leg: (0.0, 0.6, -1.2) for leg in LEGS}
LIFTED = (0.0, 0.85, -1.45)         # thigh forward, knee folded = foot in the air
FORWARD = (0.0, 0.85, -1.2)         # foot placed further forward


def pose(legs):
    return tuple(v for leg in LEGS for v in legs[leg])


def swinging(q):
    return [leg for i, leg in enumerate(LEGS) if q[3 * i + 2] < -1.3]   # knee folded => in the air


cell = Cell("quadruped")
cell.start()
cell.move_to(pose(STAND), speed=0.6)
in_air, steps = [], 0


def watch(c, tel):
    in_air.append(len(swinging(tel["robot"].positions)))


for _ in range(args.cycles):
    for leg in ORDER:
        legs = dict(STAND)
        cell.move_to(pose({**legs, leg: LIFTED}), speed=0.7, on_tick=watch)     # lift
        cell.move_to(pose({**legs, leg: FORWARD}), speed=0.7, on_tick=watch)    # place
        cell.move_to(pose(STAND), speed=0.4, on_tick=watch)                     # body shifts over
        steps += 1
    print(f"cycle done at t={cell.time_s:.1f}s")

max_in_air = max(in_air)
check(max_in_air == 1, "never more than one foot in the air")
check(steps == 4 * args.cycles, "each leg stepped once per cycle")
cell.finish("19_quadruped_crawl_gait", cycles=args.cycles, steps=steps, max_feet_in_air=max_in_air)
