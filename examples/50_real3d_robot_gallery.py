"""50 · Real 3D models: five real robots, imported from their makers' files, in the physics simulator (multi).

The robots in models/ are the published MuJoCo descriptions of real machines
(MuJoCo Menagerie: mesh geometry, measured masses, inertias and joint limits):
Unitree Go2 quadruped, Unitree H1 humanoid, Universal Robots UR5e arm,
Franka Emika Panda arm with gripper and the PAL TIAGo mobile robot.
``import_model`` (vbrobot-core >= 1.3) drives the joints listed in each
model's vbrobot.json through the VBrobot motor, servo, sensor and safety
models. After two seconds every robot holds its home pose: the Go2 stands on
its four feet with its full weight m * g on the foot sensors, the TIAGo rests
on its wheels, the arms hold their joints; the H1 hangs on a test stand -- it
only stands with its balance controller running (example 52). Each robot is
rendered in 3D (vbrobot-3d/real-*.png), or shown live with --view.

Run:   python examples/50_real3d_robot_gallery.py              (needs: pip install mujoco)
Live:  mjpython examples/50_real3d_robot_gallery.py --view     (macOS; python on Linux / Windows)
Sources and licenses: models/README.md
"""
from pathlib import Path

from bridge import check
from physics_bridge import finish, physics
from real_models import load, manifest
from view3d import no_gl_reason, options

ROBOTS = ["go2", "h1", "ur5e", "panda", "tiago"]
G = 9.81


def main():
    args = options(__doc__)
    ph = physics()
    check(hasattr(ph, "import_model"), "vbrobot-core >= 1.3.0 imports real robot models")
    out = Path(args.video or "vbrobot-3d")
    rows, sim = [], None
    for name in ROBOTS:
        man = manifest(name)
        model = load(name)
        on_stand = name == "h1"
        sim = ph.PhysicsSim(model, seed=1, fixed_base=on_stand)
        mode = "velocity" if man["mode"] == "velocity" else "position"
        sim.command(mode, [0.0] * sim.n if mode == "velocity" else list(model.home))
        check(sim.step(2.0), f"{name}: holds its home pose without a safety stop ({sim.reason})")
        s = sim.sense()
        row = {"robot": man["title"], "model": name, "family": model.family, "joints": sim.n,
               "mass_kg": round(model.mass, 2), "meshes": model.notes["meshes"], "license": man["source"]["license"]}
        if mode == "position":
            err = max(abs(q - h) for q, h in zip(s["position"], model.home))
            check(err < 0.03, f"{name}: joints hold the home pose ({err:.4f} rad off)")
            row["pose_error_rad"] = round(err, 4)
        if name == "go2":
            load_n, weight = sum(s["contact"]), model.mass * G
            check(abs(load_n - weight) < 0.05 * weight, f"go2: the feet carry its weight ({load_n:.0f} / {weight:.0f} N)")
            check(sim.base_height() > 0.25, f"go2: trunk at standing height ({sim.base_height():.3f} m)")
            row["feet_load_n"] = round(load_n, 1)
        if name == "tiago":
            x, y, _ = sim.body_position(model.bodies[0].name)
            check(abs(x) < 0.01 and abs(y) < 0.01, "tiago: rests on its wheels without rolling away")
            row["locked_joints"] = len(model.locked)
        if on_stand:
            check(max(s["contact"]) < 1.0, "h1: feet clear of the floor on the test stand")
            row["on_test_stand"] = True
        if args.view:
            ok, why = ph.viewer_available()
            if ok:
                with ph.open_viewer(sim, title=man["title"]) as v:
                    v.hold(4.0)
            else:
                print(f"[3D] live window unavailable: {why}")
                args.view = False
        if not args.view and not args.no_video:
            try:
                if no_gl_reason():
                    raise RuntimeError(no_gl_reason())
                w, h = (int(v) for v in (args.size or ("960x540" if args.hd else "640x360")).split("x"))
                with ph.Renderer3D(sim, w, h) as r:
                    row["image"] = ph.save_image(r.frame(), out / f"real-{name}.png")
            except RuntimeError as e:
                print(f"[3D] {e}")
        rows.append(row)
    finish("50_real3d_robot_gallery", sim, robots=rows)


if __name__ == "__main__":
    main()
