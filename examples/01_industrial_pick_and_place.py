"""Industrial 6-axis: pick-and-place cycle with cycle-time report.

Scenario: a 6-axis arm moves parts from an input conveyor to an output tray.
Every move is a coordinated joint move; each step is checked by the compiled
vbrobot-core Fleet (limits + heartbeat) before the simulator moves.
Run: python examples/01_industrial_pick_and_place.py
"""
from bridge import Cell, check, rounded

HOME = (0.0, -0.5, 1.0, 0.0, 0.5, 0.0)
PICK_ABOVE = (0.8, -0.2, 1.3, 0.0, 0.4, 0.0)
PICK = (0.8, 0.1, 1.5, 0.0, 0.2, 0.0)
PLACE_ABOVE = (-0.9, -0.2, 1.3, 0.0, 0.4, 1.57)
PLACE = (-0.9, 0.1, 1.5, 0.0, 0.2, 1.57)
CYCLE = [("approach pick", PICK_ABOVE, 0.9), ("pick", PICK, 0.3), ("retract", PICK_ABOVE, 0.3),
         ("approach place", PLACE_ABOVE, 0.9), ("place", PLACE, 0.3), ("retract", PLACE_ABOVE, 0.3),
         ("home", HOME, 0.9)]
PARTS = 3

cell = Cell("industrial-6")
cell.start()
cell.move_to(HOME)
cycle_times = []
for part in range(1, PARTS + 1):
    t0 = cell.time_s
    for name, pose, speed in CYCLE:
        cell.move_to(pose, speed=speed)              # slow near the part, fast in free space
        if name in ("pick", "place"):
            cell.hold(10)                            # 0.2 s gripper dwell
    cycle_times.append(round(cell.time_s - t0, 2))
    print(f"part {part}: cycle {cycle_times[-1]} s")

error = max(abs(a - b) for a, b in zip(cell.positions(), HOME))
check(error < 1e-9, "arm must return home")
check(len(set(cycle_times)) == 1, "a deterministic simulator gives identical cycles")
cell.finish("01_industrial_pick_and_place", parts=PARTS, cycle_time_s=cycle_times[0],
            throughput_parts_per_min=round(60 / cycle_times[0], 1), final_pose=rounded(cell.positions()))
