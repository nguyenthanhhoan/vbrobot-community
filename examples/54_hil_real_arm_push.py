"""54 · HIL real model: the board drives the real UR5e arm to push a box across the floor (industrial-6).

The UR5e model is the arm's published description (models/universal_robots_ur5e:
6 joints, meshes, masses, joint and torque limits). The push program is
firmware code -- push() in hil/c/vbhil_apps.c, joint waypoints solved offline
with inverse kinematics -- running on the virtual MCU, an Arduino Mega /
ESP32 / STM32 (--port) or a Raspberry Pi (--udp). Every 10 ms the board gets
the 6 joint angles and the wrist force-torque; it commands 6 joint targets.
The flange comes down behind a 1 kg box and pushes it 0.3 m along the floor
in four straight segments at 6 cm height, then lifts clear and goes home.

Run:    python examples/54_hil_real_arm_push.py                           (needs: pip install mujoco)
Live:   mjpython examples/54_hil_real_arm_push.py --view                  (macOS; python on Linux / Windows)
Board:  python examples/54_hil_real_arm_push.py --port /dev/ttyACM0 --board mega
        (flash first: PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\"push\"' pio run -d hil/firmware -e megaatmega2560 -t upload)
"""
import math

from bridge import check
from physics_bridge import finish, physics
from real_models import load, manifest
from view3d import Show, board_link, options

SECONDS = 25.0
BOX = dict(name="box", shape="box", size=(0.05, 0.05, 0.05), mass=1.0, pos=(-0.20, 0.50, 0.05),
           rgba=(0.2, 0.55, 0.9, 1.0))


def main():
    args = options(__doc__, hil=True)
    ph = physics()
    check(hasattr(ph, "import_model"), "vbrobot-core >= 1.3.0 imports real robot models")
    man, model = manifest("ur5e"), load("ur5e")
    sim = ph.PhysicsSim(model, seed=6, objects=[BOX])
    show = Show(sim, args, "54_hil_real_arm_push", view="iso", zoom=1.0)
    link, label = board_link(args, man["app"])
    wrist = 0.0
    with link:
        bridge = ph.HilBridge(sim, link, mode=man["mode"], period_s=man["period_s"], deadline_s=0.5)
        info = bridge.connect(timeout=10)

        def tick(b):
            nonlocal wrist
            wrist = max(wrist, math.hypot(*b.sim.sense()["tool_force"]))
            return show()

        report = bridge.run(SECONDS, on_tick=tick)
    x, y, z = sim.body_position("box")
    moved, drift = x - BOX["pos"][0], y - BOX["pos"][1]
    home = max(abs(q - h) for q, h in zip(sim.sense()["position"], model.home))
    check(not sim.stopped, f"no safety stop ({sim.reason})")
    check(moved > 0.25, f"the box is pushed along the floor ({moved:.2f} m)")
    check(abs(drift) < 0.05 and abs(z - 0.05) < 0.01, f"it slides straight and stays upright ({drift * 100:+.1f} cm)")
    check(home < 0.02, f"the arm returns home ({home:.3f} rad off)")
    finish("54_hil_real_arm_push", sim, robot=man["title"], device=label, board=info.get("board"),
           box_moved_m=round(moved, 3), box_drift_cm=round(drift * 100, 2), wrist_force_peak_n=round(wrist, 1),
           ticks=report["link"]["ticks"], rtt_ms_p50=report["link"]["rtt_ms_p50"], **show.close())


if __name__ == "__main__":
    main()
