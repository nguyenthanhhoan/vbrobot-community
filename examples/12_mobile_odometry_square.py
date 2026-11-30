"""Mobile base: drive a 1 m square open-loop and check wheel odometry.

Scenario: commissioning test for a differential-drive AGV - drive a square
(straight, turn 90 deg in place, x4) and verify that wheel odometry closes the
loop back at the start pose.
Run: python examples/12_mobile_odometry_square.py
"""
import math

from bridge import DT, Cell, DiffDrive, check

SIDE, SPEED, TURN_RATE = 1.0, 0.1, 0.5          # m, m/s, rad/s

cell = Cell("mobile")
cell.start()
base = DiffDrive()


def drive(v, w, ticks):
    for _ in range(ticks):
        base.update(cell.step(base.wheel_speeds(v, w))["robot"])


for side in range(4):
    drive(SPEED, 0.0, round(SIDE / SPEED / DT))
    ticks = round((math.pi / 2) / TURN_RATE / DT)
    drive(0.0, (math.pi / 2) / (ticks * DT), ticks)      # exact 90 deg in whole ticks
    print(f"corner {side + 1}: x={base.x:+.3f} y={base.y:+.3f} yaw={math.degrees(base.yaw):+.1f} deg")

closure = math.hypot(base.x, base.y)
check(closure < 1e-6, "odometry closes the square")
check(abs(base.yaw) < 1e-6, "heading returns to zero")
check(abs(base.distance - 4 * SIDE) < 1e-6, "travelled distance equals the perimeter")
cell.finish("12_mobile_odometry_square", closure_error_m=closure, distance_m=round(base.distance, 4),
            wheel_angles_rad=[round(p, 2) for p in cell.positions()])
