"""Mobile base: warehouse order delivery with nearest-station routing.

Scenario: an AMR receives orders (pick station -> drop station), plans the
order of visits with a nearest-neighbour heuristic, drives there with a
go-to-goal controller and dwells for loading. Reports delivery times and the
wheel-angle budget (the synthetic wheels are limited to +-100 rad of travel).
Run: python examples/15_mobile_warehouse_delivery.py
"""
import math

from bridge import Cell, DiffDrive, check

STATIONS = {"dock": (0.0, 0.0), "A": (0.6, 0.4), "B": (0.8, -0.3), "C": (-0.4, 0.6), "pack": (0.2, -0.5)}
ORDERS = [("A", "pack"), ("C", "pack"), ("B", "pack")]
LOAD_TICKS = 25


def drive_to(cell, base, goal):
    for _ in range(4000):
        dx, dy = goal[0] - base.x, goal[1] - base.y
        distance = math.hypot(dx, dy)
        if distance < 0.02:
            return
        err = math.atan2(math.sin(math.atan2(dy, dx) - base.yaw), math.cos(math.atan2(dy, dx) - base.yaw))
        v = 0.0 if abs(err) > 0.4 else min(0.15, distance)
        left, right = base.wheel_speeds(v, max(-0.8, min(0.8, 2.5 * err)))
        scale = max(1.0, abs(left) / 1.9, abs(right) / 1.9)
        base.update(cell.step((left / scale, right / scale))["robot"])
    raise SystemExit(f"goal {goal} not reached")


cell = Cell("mobile")
cell.start()
base = DiffDrive()
pending, deliveries = list(ORDERS), []
while pending:                                               # nearest pick station first
    order = min(pending, key=lambda o: math.dist((base.x, base.y), STATIONS[o[0]]))
    pending.remove(order)
    started = cell.time_s
    for station in order:
        drive_to(cell, base, STATIONS[station])
        cell.hold(LOAD_TICKS)
    deliveries.append({"order": "->".join(order), "seconds": round(cell.time_s - started, 2)})
    print(f"delivered {order[0]} -> {order[1]} in {deliveries[-1]['seconds']} s")
drive_to(cell, base, STATIONS["dock"])

check(len(deliveries) == len(ORDERS), "all orders delivered")
check(math.hypot(base.x, base.y) < 0.02, "robot back at the dock")
check(max(map(abs, cell.positions())) < 90, "route stays inside the wheel-angle budget")
cell.finish("15_mobile_warehouse_delivery", deliveries=deliveries, distance_m=round(base.distance, 2),
            max_wheel_angle_rad=round(max(map(abs, cell.positions())), 1))
