"""Linear 3-axis gantry: palletizing a grid of boxes, layer by layer.

Scenario: boxes arrive at a fixed pick point and are stacked on a pallet in a
rows x cols x layers pattern. Each layer is placed higher (z), the pattern is
generated from parameters - the core of any palletizing recipe.
Run: python examples/08_linear_palletizing.py --rows 2 --cols 3 --layers 2
"""
import argparse

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--rows", type=int, default=2)
parser.add_argument("--cols", type=int, default=3)
parser.add_argument("--layers", type=int, default=2)
args = parser.parse_args()

PICK = (-0.8, 0.0)
ORIGIN, PITCH = (0.1, -0.4), 0.3        # pallet corner and box pitch (m)
FLOOR_Z, BOX_H, SAFE_Z = -0.45, 0.1, 0.45

cell = Cell("linear-3")
cell.start()
placed = []
for layer in range(args.layers):
    for row in range(args.rows):
        for col in range(args.cols):
            x, y = ORIGIN[0] + col * PITCH, ORIGIN[1] + row * PITCH
            z = FLOOR_Z + (layer + 1) * BOX_H
            for pose in ((*PICK, SAFE_Z), (*PICK, FLOOR_Z + BOX_H), (*PICK, SAFE_Z),
                         (x, y, SAFE_Z), (x, y, z), (x, y, SAFE_Z)):
                cell.move_to(pose, speed=0.95)
            placed.append((round(x, 3), round(y, 3), round(z, 3)))
    print(f"layer {layer + 1} complete: {len(placed)} boxes, t={cell.time_s:.1f}s")
cell.move_to((0.0, 0.0, 0.0))

expected = args.rows * args.cols * args.layers
check(len(placed) == expected == len(set(placed)), "every slot used exactly once")
cell.finish("08_linear_palletizing", boxes=expected, pattern=f"{args.rows}x{args.cols}x{args.layers}",
            seconds_per_box=round(cell.time_s / expected, 2))
