"""44 · 3D: every robot type standing on the floor in the physics simulator (multi).

Builds the physical model of all seven community profiles -- 6-axis arm,
3-axis gantry, differential-drive base, quadruped and three humanoids -- and
drops each one into the MuJoCo world. After two seconds the floating robots
must rest on the floor with their full weight (m * g) on the feet, and every
model keeps its pose. Each robot is rendered in 3D (vbrobot-3d/*.png), or
shown live with --view.

Run:   python examples/44_3d_robot_gallery.py              (needs: pip install mujoco)
Live:  mjpython examples/44_3d_robot_gallery.py --view     (macOS; python on Linux / Windows)
"""
from pathlib import Path

from bridge import check
from physics_bridge import finish, model, physics
from view3d import no_gl_reason, options

PROFILES = ["industrial-6", "linear-3", "mobile", "quadruped", "humanoid", "humanoid-26", "humanoid-42"]
G = 9.81
READY = {"industrial-6": [0.5, 0.6, 1.0, 0.0, 0.5, 0.0]}   # show the arm in a working pose


def main():
    args = options(__doc__)
    ph = physics()
    out = Path(args.video or "vbrobot-3d")
    rows, sim = [], None
    for profile in PROFILES:
        sim = ph.PhysicsSim(model(profile), seed=1)
        sim.command("position", READY.get(profile, [0.0] * sim.n))
        check(sim.step(2.0), f"{profile}: settles without a safety stop ({sim.reason})")
        sense = sim.sense()
        row = {"profile": profile, "family": sim.robot.family, "joints": sim.n, "mass_kg": round(sim.robot.mass, 2)}
        if sim.robot.family in ("quadruped", "humanoid"):
            load = sum(sense["contact"])
            weight = sim.robot.mass * G
            check(abs(load - weight) < 0.05 * weight, f"{profile}: feet carry the weight ({load:.0f} / {weight:.0f} N)")
            row["feet_load_n"] = round(load, 1)
        if sim.robot.floating:
            row["base_height_m"] = round(sim.base_height(), 3)
            check(sim.base_height() > 0.05, f"{profile}: base above the floor")
        if args.view:
            ok, why = ph.viewer_available()
            if ok:
                with ph.open_viewer(sim, title=profile) as v:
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
                    row["image"] = ph.save_image(r.frame(), out / f"{profile}.png")
            except RuntimeError as e:
                print(f"[3D] {e}")
        rows.append(row)
    finish("44_3d_robot_gallery", sim, robots=rows)


if __name__ == "__main__":
    main()
