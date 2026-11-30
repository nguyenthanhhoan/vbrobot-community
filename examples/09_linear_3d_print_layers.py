"""Linear 3-axis gantry: 3D-printer style layered toolpath.

Scenario: print a square tube - each layer traces a square perimeter at a
constant feed rate, then Z steps up by the layer height. Reports the extruded
path length and the feed-rate accuracy, as a slicer preview would.
Run: python examples/09_linear_3d_print_layers.py --layers 5
"""
import argparse
import math

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--layers", type=int, default=5)
args = parser.parse_args()

SIDE, LAYER_H, FEED = 0.4, 0.02, 0.2          # m, m, m/s
CORNERS = [(-SIDE / 2, -SIDE / 2), (SIDE / 2, -SIDE / 2), (SIDE / 2, SIDE / 2), (-SIDE / 2, SIDE / 2)]

cell = Cell("linear-3")
cell.start()
cell.move_to((*CORNERS[0], 0.0))
path = 0.0
speeds = []


def feed(c, tel):
    vx, vy, _ = tel["robot"].velocities
    if vx or vy:
        speeds.append(math.hypot(vx, vy))


for layer in range(args.layers):
    z = layer * LAYER_H
    cell.move_to((*CORNERS[0], z), speed=0.5)
    for corner in CORNERS[1:] + CORNERS[:1]:
        start = cell.positions()
        distance = math.dist(start[:2], corner)
        ticks = round(distance / FEED / 0.02)
        dx, dy = (corner[0] - start[0]) / (ticks * 0.02), (corner[1] - start[1]) / (ticks * 0.02)
        for _ in range(ticks):
            feed(cell, cell.step((dx, dy, 0.0)))
        path += distance
cell.move_to((0.0, 0.0, cell.positions()[2]))
cell.move_to((0.0, 0.0, 0.0))

feed_error = max(abs(s - FEED) for s in speeds)
check(abs(path - 4 * SIDE * args.layers) < 1e-9, "perimeter length per layer")
check(feed_error < 1e-9, "constant feed rate while printing")
cell.finish("09_linear_3d_print_layers", layers=args.layers, extruded_path_m=round(path, 3),
            feed_rate_m_s=FEED, max_feed_error=feed_error)
