"""Mobile base: closed-loop go-to-goal navigation through waypoints.

Scenario: an AGV follows a list of waypoints with a classic go-to-goal
controller (rotate toward the goal, drive, slow down on approach). Wheel speeds
are scaled to respect the profile limit; the core gate checks every step.
Run: python examples/13_mobile_waypoint_navigation.py
"""
import math

from bridge import Cell, DiffDrive, check

WAYPOINTS = [(1.0, 0.0), (1.0, 1.0), (0.0, 1.5), (-0.5, 0.5), (0.0, 0.0)]
TOLERANCE, V_MAX, W_MAX, MAX_WHEEL = 0.02, 0.15, 0.8, 1.9


def command(base, goal):
    dx, dy = goal[0] - base.x, goal[1] - base.y
    distance = math.hypot(dx, dy)
    heading = math.atan2(math.sin(math.atan2(dy, dx) - base.yaw), math.cos(math.atan2(dy, dx) - base.yaw))
    w = max(-W_MAX, min(W_MAX, 2.0 * heading))
    v = 0.0 if abs(heading) > 0.5 else min(V_MAX, 0.8 * distance)
    left, right = base.wheel_speeds(v, w)
    scale = max(1.0, abs(left) / MAX_WHEEL, abs(right) / MAX_WHEEL)
    return (left / scale, right / scale), distance


cell = Cell("mobile")
cell.start()
base = DiffDrive()
arrivals = []
for goal in WAYPOINTS:
    for _ in range(3000):
        wheels, distance = command(base, goal)
        if distance < TOLERANCE:
            break
        base.update(cell.step(wheels)["robot"])
    arrivals.append(round(cell.time_s, 2))
    print(f"reached {goal} at t={cell.time_s:.2f}s  pose=({base.x:+.3f}, {base.y:+.3f})")
    check(math.hypot(goal[0] - base.x, goal[1] - base.y) < TOLERANCE, f"waypoint {goal} reached")

cell.finish("13_mobile_waypoint_navigation", waypoints=len(WAYPOINTS), arrival_times_s=arrivals,
            path_length_m=round(base.distance, 3))
