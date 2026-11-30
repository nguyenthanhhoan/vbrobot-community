"""49 · HIL 3D: the board moves the 6-axis arm to sweep a box across the floor (industrial-6).

sweep() in hil/c/vbhil_apps.c runs on the device under test and plays a
joint-space motion: reach above the floor, lower the flange, sweep across,
lift clear and return home -- each segment timed from the joint speed limits
in CONFIG. A 0.5 kg box lies in its way; the 3D physics pushes it with real
contact forces and friction. The box must end up far from where it was, and
the arm must be back home with no safety stop.

Run:    python examples/49_hil_3d_arm_sweep.py                     (needs: pip install mujoco)
Live:   mjpython examples/49_hil_3d_arm_sweep.py --view            (macOS; python on Linux / Windows)
Board:  python examples/49_hil_3d_arm_sweep.py --port /dev/ttyACM0 --board arduino-uno
        (flash first: PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\"sweep\"' pio run -d hil/firmware -e uno -t upload)
"""
import math

from bridge import check
from physics_bridge import finish, model, physics
from view3d import Show, board_link, options

PERIOD, SECONDS = 0.01, 15.0
BOX = dict(name="box", shape="box", size=(0.04, 0.04, 0.04), mass=0.5, pos=(0.74, -0.1, 0.04),
           rgba=(0.15, 0.45, 0.9, 1))


def main():
    args = options(__doc__, hil=True)
    ph = physics()
    sim = ph.PhysicsSim(model("industrial-6"), seed=9, objects=[BOX])
    show = Show(sim, args, "49_hil_3d_arm_sweep", view="iso", zoom=1.1, contacts=True)
    link, label = board_link(args, "sweep")
    start = sim.body_position("box")
    with link:
        bridge = ph.HilBridge(sim, link, mode="position", period_s=PERIOD, deadline_s=0.5)
        info = bridge.connect(timeout=10)
        report = bridge.run(SECONDS, on_tick=show)
    end = sim.body_position("box")
    moved = math.dist(start[:2], end[:2])
    home = max(abs(q) for q in sim.true_state()["position"])
    check(not sim.stopped, f"no safety stop ({sim.reason})")
    check(moved > 0.25, f"the arm swept the box aside ({moved:.2f} m)")
    check(sim.max_contact_force > 5, f"the push shows up as contact force ({sim.max_contact_force:.0f} N)")
    check(home < 0.02, f"the arm is back home ({home:.3f} rad)")
    finish("49_hil_3d_arm_sweep", sim, device=label, board=info.get("board"), box_moved_m=round(moved, 3),
           box_end=[round(v, 3) for v in end], peak_contact_n=round(sim.max_contact_force, 1),
           ticks=report["link"]["ticks"], rtt_ms_p50=report["link"]["rtt_ms_p50"], **show.close())


if __name__ == "__main__":
    main()
