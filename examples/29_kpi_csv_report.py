"""Evaluation: run a benchmark on every profile, log CSV, compute KPIs.

Scenario: before merging a controller change you want numbers. This benchmark
drives each profile through seeded random waypoints (inside 60 % of the joint
range), writes one CSV per profile and reports KPIs: cycle time, joint travel,
peak velocity utilisation and an energy proxy (sum of |v| dt).
Run: python examples/29_kpi_csv_report.py --profile all --out kpi_out --seed 1
"""
import argparse
import csv
import random
import tempfile
from pathlib import Path

from vbrobot_community.profiles import PROFILES

from bridge import DT, Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--profile", default="all", choices=("all", *PROFILES))
parser.add_argument("--waypoints", type=int, default=6)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--out", help="directory for CSV files (default: temporary)")
args = parser.parse_args()

scratch = None if args.out else tempfile.TemporaryDirectory(prefix="vbrobot-kpi-")
out = Path(args.out or scratch.name)
out.mkdir(parents=True, exist_ok=True)
names = list(PROFILES) if args.profile == "all" else [args.profile]
report = {}
for name in names:
    rng = random.Random(f"{args.seed}:{name}")
    cell = Cell(name)
    cell.start()
    joints = cell.profiles["robot"].joints
    rows, travel, acc = [], [0.0] * len(joints), {"energy": 0.0, "peak": 0.0}

    def log(c, tel):
        v = tel["robot"].velocities
        rows.append([round(c.time_s, 2), *[round(p, 5) for p in tel["robot"].positions]])
        for i, x in enumerate(v):
            travel[i] += abs(x) * DT
        acc["energy"] += sum(abs(x) for x in v) * DT
        acc["peak"] = max(acc["peak"], max(abs(x) / j.max_velocity for x, j in zip(v, joints)))

    for _ in range(args.waypoints):
        target = [rng.uniform(0.6 * j.minimum, 0.6 * j.maximum) for j in joints]
        cell.move_to(target, speed=0.9, on_tick=log)
    cell.move_to([0.0] * len(joints), on_tick=log)
    path = out / f"{name}.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["t_s", *cell.joint_names()])
        writer.writerows(rows)
    energy, peak = acc["energy"], acc["peak"]
    report[name] = {"cycle_s": round(cell.time_s, 2), "joint_travel": round(sum(travel), 2),
                    "peak_velocity_utilisation": round(peak, 3), "energy_proxy": round(energy, 2),
                    "csv": path.name}
    cell.halt("benchmark done")
    print(f"{name:13s} cycle {report[name]['cycle_s']:6.2f}s  travel {report[name]['joint_travel']:7.2f}  "
          f"peak {report[name]['peak_velocity_utilisation']:.0%}")
    check(0.85 <= peak <= 0.9 + 1e-9, "moves run at the requested 90 % speed")
    check(len(rows) == cell.ticks, "one CSV row per simulation step")

print("CSV files in", out, "(temporary, removed at exit)" if scratch else "")
summary = Cell("linear-3")
summary.start()
summary.finish("29_kpi_csv_report", seed=args.seed, profiles=report)
if scratch:
    scratch.cleanup()
