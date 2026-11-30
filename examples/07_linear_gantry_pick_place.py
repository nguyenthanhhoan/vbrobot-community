"""Linear 3-axis gantry: pick-and-place with safe Z travel height.

Scenario: a Cartesian gantry (x, y in metres, z vertical) moves parts between
bins. Rule used by real gantry programs: always lift Z to a safe travel height
before moving in XY, then descend.
Run: python examples/07_linear_gantry_pick_place.py
"""
from bridge import Cell, check

SAFE_Z = 0.4
BINS = {"in": (-0.7, -0.5), "qc": (0.0, 0.6), "out": (0.7, -0.5)}
PICK_Z = -0.3
ROUTE = [("in", "qc"), ("qc", "out"), ("in", "out")]

cell = Cell("linear-3")
cell.start()
max_z_in_travel = []


def watch_travel(c, tel):
    x, y, z = tel["robot"].positions
    if any(abs(v) > 1e-12 for v in tel["robot"].velocities[:2]):   # XY moving
        max_z_in_travel.append(z)


def go(bin_name, z):
    x, y = BINS[bin_name]
    cell.move_to((cell.positions()[0], cell.positions()[1], SAFE_Z))          # lift
    cell.move_to((x, y, SAFE_Z), on_tick=watch_travel)                         # travel
    cell.move_to((x, y, z), speed=0.5)                                         # descend


for source, target in ROUTE:
    go(source, PICK_Z)
    cell.hold(10)                         # vacuum gripper on
    go(target, PICK_Z)
    cell.hold(10)                         # vacuum off
    print(f"moved part {source} -> {target} at t={cell.time_s:.2f}s")
cell.move_to((0.0, 0.0, SAFE_Z))
cell.move_to((0.0, 0.0, 0.0))

check(min(max_z_in_travel) >= SAFE_Z - 1e-9, "XY travel only happens at the safe Z height")
cell.finish("07_linear_gantry_pick_place", transfers=len(ROUTE), safe_z_m=SAFE_Z)
