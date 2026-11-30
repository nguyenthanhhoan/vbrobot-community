"""Fleet: AGV + gantry + 6-axis arm in one work cell under one core Fleet.

Scenario: an AGV brings a tote, the gantry picks the part from the tote, the
arm takes it to a fixture. All three robots share one vbrobot-core Fleet, so
coordinated moves arrive together and a single fault stops the whole cell
(global STOP) - exactly the behaviour you want in a real multi-robot cell.
Run: python examples/25_fleet_mixed_cell.py
"""
from bridge import Cell, CellStopped, DiffDrive, check

cell = Cell({"agv": "mobile", "gantry": "linear-3", "arm": "industrial-6"})
cell.start()
agv = DiffDrive()
ARM_HOME = (0.0, -0.5, 1.0, 0.0, 0.5, 0.0)

# 1) AGV drives 1.2 m to the docking point while gantry and arm go home in parallel
cell.move_to({"gantry": (0.0, 0.0, 0.4), "arm": ARM_HOME}, speed=0.8)
for _ in range(round(1.2 / 0.15 / 0.02)):
    agv.update(cell.step({"agv": agv.wheel_speeds(0.15, 0.0)})["agv"])
print(f"AGV docked at x={agv.x:.3f} m, t={cell.time_s:.2f}s")

# 2) gantry picks from the tote; 3) hand-over: gantry and arm meet at the same time
for _ in range(2):
    cell.move_to({"gantry": (-0.6, 0.5, 0.4)})
    cell.move_to({"gantry": (-0.6, 0.5, -0.3)}, speed=0.5)
    cell.hold(10)
    cell.move_to({"gantry": (-0.6, 0.5, 0.4)})
    ticks = cell.move_to({"gantry": (0.6, -0.2, 0.2), "arm": (0.9, 0.1, 1.4, 0.0, 0.4, 0.0)})
    cell.hold(10)
    cell.move_to({"arm": (-1.0, 0.0, 1.3, 0.0, 0.5, 1.57), "gantry": (0.0, 0.0, 0.4)})
    cell.hold(10)
    cell.move_to({"arm": ARM_HOME})
    print(f"part delivered to fixture, hand-over move {ticks * 0.02:.2f}s (both robots arrived together)")

# 4) a fault on one robot stops every robot
try:
    cell.step({"gantry": (0.0, 0.0, 0.5)}, clamp=False)      # 0.5 m/s on z exceeds 0.25 m/s
    stopped = False
except CellStopped as exc:
    stopped = True
    print("global STOP:", exc.reason)
states = {rid: sim.tick().stopped for rid, sim in cell.sims.items()}

check(abs(agv.x - 1.2) < 1e-6, "AGV docked at the exact position")
check(stopped and all(states.values()), "one fault latches STOP for the whole cell")
cell.finish("25_fleet_mixed_cell", robots=list(cell.robot_ids), stopped_robots=states)
