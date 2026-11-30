"""Industrial 6-axis: welding seam with a weave pattern, logged to CSV.

Scenario: the torch travels along a seam (joint 1 sweeps) while joints 4-6
add a small sinusoidal weave. The trajectory is tracked step by step and the
tracking error is reported, a typical acceptance metric for path programs.
Run: python examples/02_industrial_welding_weave.py [--csv weld.csv]
"""
import argparse
import csv
import math

from bridge import Cell, check

START = (-0.6, 0.2, 1.2, 0.0, 0.6, 0.0)
SEAM_LENGTH = 1.2                 # rad swept by joint 1
TRAVEL = 0.15                     # rad/s along the seam
WEAVE_AMP, WEAVE_HZ = 0.08, 1.0   # weave amplitude (rad) and frequency


def seam(t):
    s = min(TRAVEL * t, SEAM_LENGTH)
    w = WEAVE_AMP * math.sin(2 * math.pi * WEAVE_HZ * t)
    return (START[0] + s, START[1], START[2], w, START[4] + 0.5 * w, -w)


parser = argparse.ArgumentParser()
parser.add_argument("--csv", help="optional CSV output path")
args = parser.parse_args()

cell = Cell("industrial-6")
cell.start()
cell.move_to(START)
rows = []
t_start = cell.time_s
duration_ticks = round(SEAM_LENGTH / TRAVEL / 0.02)


def log(c, tel):
    rows.append([round(c.time_s - t_start, 3), *[round(p, 5) for p in tel["robot"].positions]])


worst = cell.follow("robot", lambda t: seam(t - t_start), duration_ticks, on_tick=log)
if args.csv:
    with open(args.csv, "w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["t_s", *cell.joint_names()])
        writer.writerows(rows)
    print("wrote", args.csv)

check(worst < 1e-6, "weave stays within velocity limits, so tracking is exact")
check(abs(cell.positions()[0] - (START[0] + SEAM_LENGTH)) < 1e-6, "seam end reached")
cell.finish("02_industrial_welding_weave", seam_time_s=round(duration_ticks * 0.02, 2),
            samples=len(rows), max_tracking_error_rad=worst)
