"""Linear 3-axis gantry: raster (lawn-mower) scan with coverage map.

Scenario: an ultrasonic/inspection probe scans a rectangular area line by line.
Samples are binned into a coverage grid; the example reports coverage and
prints an ASCII heat map - useful for NDT or surface-inspection cells.
Run: python examples/11_linear_raster_scan.py --lines 8
"""
import argparse

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--lines", type=int, default=8)
args = parser.parse_args()

X0, X1, Y0, Y1, Z = -0.8, 0.8, -0.8, 0.8, -0.2
GRID = 8

cell = Cell("linear-3")
cell.start()
hits = [[0] * GRID for _ in range(GRID)]


def sample(c, tel):
    x, y, _ = tel["robot"].positions
    i = min(GRID - 1, int((x - X0) / (X1 - X0) * GRID))
    j = min(GRID - 1, int((y - Y0) / (Y1 - Y0) * GRID))
    if 0 <= i < GRID and 0 <= j < GRID:
        hits[j][i] += 1


cell.move_to((X0, Y0 + (Y1 - Y0) * 0.5 / args.lines, 0.0))
cell.move_to((*cell.positions()[:2], Z), speed=0.5)
for line in range(args.lines):
    y = Y0 + (Y1 - Y0) * (line + 0.5) / args.lines                     # centre of each pass
    cell.move_to((cell.positions()[0], y, Z), on_tick=sample)          # step over
    x_end = X1 if line % 2 == 0 else X0                                 # alternate direction
    cell.move_to((x_end, y, Z), speed=0.8, on_tick=sample)
cell.move_to((*cell.positions()[:2], 0.0))
cell.move_to((0.0, 0.0, 0.0))

covered = sum(1 for row in hits for h in row if h)
for row in reversed(hits):
    print("".join("#" if h > 20 else "+" if h else "." for h in row))
check(args.lines < GRID or covered == GRID * GRID, "the raster covers every cell of the inspection grid")
cell.finish("11_linear_raster_scan", lines=args.lines, coverage=round(covered / GRID ** 2, 3),
            scan_time_s=round(cell.time_s, 1))
