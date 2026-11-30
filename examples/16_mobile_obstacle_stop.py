"""Mobile base: protective slow-down and emergency stop on obstacles.

Scenario: a range sensor watches the path. The application ramps speed down
inside the warning field and stops before the obstacle; if an obstacle appears
inside the protective field, it latches an emergency STOP through vbrobot-core
- after which the base refuses every further command until a new session.
Run: python examples/16_mobile_obstacle_stop.py
"""
from bridge import Cell, CellStopped, DiffDrive, check

WARNING, STOP_AT, PROTECTIVE, CRUISE = 0.6, 0.25, 0.12, 0.18     # m, m, m, m/s

cell = Cell("mobile")
cell.start()
base = DiffDrive()
obstacle_x = 1.5

# 1) controlled stop in front of a static obstacle
while True:
    gap = obstacle_x - base.x
    if gap <= STOP_AT:
        break
    speed = CRUISE if gap > WARNING else max(0.02, CRUISE * (gap - STOP_AT) / (WARNING - STOP_AT))
    base.update(cell.step(base.wheel_speeds(min(speed, (gap - STOP_AT) / 0.02), 0.0))["robot"])
cell.hold(10)
gap_after_stop = obstacle_x - base.x
print(f"controlled stop: {gap_after_stop:.3f} m before the obstacle at t={cell.time_s:.2f}s")

# 2) the obstacle is removed, the robot drives on; a person steps in close
obstacle_x, estop_reason = 10.0, None
for tick in range(400):
    if tick == 100:
        obstacle_x = base.x + 0.10                   # sudden intrusion inside the protective field
    if obstacle_x - base.x < PROTECTIVE:
        cell.halt("protective field violated")       # latched in vbrobot-core and the simulator
        estop_reason = cell.fleet.snapshot()["reason"]
        break
    base.update(cell.step(base.wheel_speeds(CRUISE, 0.0))["robot"])
print("emergency stop:", estop_reason)

try:
    cell.step(base.wheel_speeds(0.05, 0.0))
    refused = False
except CellStopped:
    refused = True
check(abs(gap_after_stop - STOP_AT) < 0.01, "controlled stop at the configured distance")
check(estop_reason == "protective field violated", "e-stop reason recorded by the core")
check(refused, "commands are refused after the e-stop")
cell.finish("16_mobile_obstacle_stop", stop_gap_m=round(gap_after_stop, 3), estop_reason=estop_reason)
