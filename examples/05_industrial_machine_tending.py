"""Industrial 6-axis: CNC machine tending with a shift KPI report.

Scenario: the arm loads a raw part into a machine, waits for the machining
cycle, unloads the finished part and reports OEE-style KPIs (robot
utilisation, parts per hour) for a simulated shift.
Run: python examples/05_industrial_machine_tending.py --parts 4
"""
import argparse

from bridge import Cell, check

STOCK = (1.2, 0.2, 1.4, 0.0, 0.3, 0.0)
MACHINE_DOOR = (0.0, -0.3, 0.9, 0.0, 0.9, 0.0)
CHUCK = (0.0, 0.3, 1.6, 0.0, 0.3, 0.0)
OUTPUT = (-1.2, 0.2, 1.4, 0.0, 0.3, 0.0)
MACHINING_TICKS = 150            # 3 s machining cycle (virtual)

parser = argparse.ArgumentParser()
parser.add_argument("--parts", type=int, default=4)
args = parser.parse_args()

cell = Cell("industrial-6")
cell.start()
ticks = {"busy": 0, "idle": 0}


def count(kind):
    def _tick(c, tel):
        ticks[kind] += 1
    return _tick


for part in range(args.parts):
    for pose in (STOCK, MACHINE_DOOR, CHUCK, MACHINE_DOOR):     # load raw part
        cell.move_to(pose, on_tick=count("busy"))
    cell.hold(MACHINING_TICKS, on_tick=count("idle"))            # machine runs
    for pose in (CHUCK, MACHINE_DOOR, OUTPUT):                   # unload
        cell.move_to(pose, on_tick=count("busy"))
cell.move_to((0,) * 6, on_tick=count("busy"))

busy, idle = ticks["busy"], ticks["idle"]
total = busy + idle
utilisation = busy / total
parts_per_hour = args.parts / cell.time_s * 3600
print(f"robot busy {busy * 0.02:.1f} s, waiting {idle * 0.02:.1f} s")
check(total == cell.ticks, "every tick is accounted for")
check(0 < utilisation < 1, "utilisation is a ratio")
cell.finish("05_industrial_machine_tending", parts=args.parts, robot_utilisation=round(utilisation, 3),
            parts_per_hour=round(parts_per_hour, 1))
