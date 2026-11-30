"""46 · 3D: a Cartesian gantry draws a rectangle and a circle with its tool (linear-3).

The 3-axis gantry (prismatic x / y / z with geared motors and carriage
masses) lowers its tool and traces a 0.6 x 0.4 m rectangle, then a circle,
with smooth position commands that respect the axis speed limits. The tool
position measured in the physics must follow the drawn path within a few
millimetres -- the servo, motor and mass models decide how closely.

Run:   python examples/46_3d_gantry_drawing.py              (needs: pip install mujoco)
Live:  mjpython examples/46_3d_gantry_drawing.py --view     (macOS; python on Linux / Windows)
"""
import math

from bridge import check
from physics_bridge import finish, model, physics
from view3d import Show, options

DT = 0.002
SPEED = 0.15           # m/s along the path
Z_DOWN = -0.35         # quill position while drawing


def path():
    """(x, y, z) waypoints every DT: approach, rectangle, circle, retract."""
    pts = []

    def line(a, b):
        n = max(1, round(math.dist(a, b) / SPEED / DT))
        for k in range(1, n + 1):
            s = k / n
            s = s * s * (3 - 2 * s)
            pts.append(tuple(p + s * (q - p) for p, q in zip(a, b)))

    corners = [(-0.3, -0.2), (0.3, -0.2), (0.3, 0.2), (-0.3, 0.2), (-0.3, -0.2)]
    line((0, 0, 0), (-0.3, -0.2, 0))
    line((-0.3, -0.2, 0), (-0.3, -0.2, Z_DOWN))
    for a, b in zip(corners, corners[1:]):
        line((*a, Z_DOWN), (*b, Z_DOWN))
    line((-0.3, -0.2, Z_DOWN), (0.2, 0.0, Z_DOWN))
    n = round(2 * math.pi * 0.2 / SPEED / DT)
    for k in range(1, n + 1):
        a = 2 * math.pi * k / n
        pts.append((0.2 * math.cos(a), 0.2 * math.sin(a), Z_DOWN))
    line((0.2, 0.0, Z_DOWN), (0, 0, 0))
    return pts


def main():
    args = options(__doc__)
    ph = physics()
    sim = ph.PhysicsSim(model("linear-3"), seed=3)
    show = Show(sim, args, "46_3d_gantry_drawing", view="iso", zoom=1.3)
    worst, drawn = 0.0, 0
    for target in path():
        sim.command("position", list(target))
        check(sim.step(DT), f"no safety stop ({sim.reason})")
        q = sim.true_state()["position"]
        if abs(target[2] - Z_DOWN) < 1e-9:
            worst = max(worst, math.dist(q, target))
            drawn += 1
        if not show():
            break
    sim.step(0.5)
    check(drawn > 1000, "the tool drew the rectangle and the circle")
    check(worst < 0.005, f"the tool follows the drawing within 5 mm ({worst * 1000:.2f} mm)")
    finish("46_3d_gantry_drawing", sim, worst_path_error_mm=round(worst * 1000, 2),
           path_length_m=round(2 * (0.6 + 0.4) + 2 * math.pi * 0.2, 3), **show.close())


if __name__ == "__main__":
    main()
