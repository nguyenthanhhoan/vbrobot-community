"""53 · HIL real model: the board picks a cube up with the real Franka Panda arm and gripper and places it (industrial-6).

The Panda model is the arm's published description (models/franka_emika_panda:
7 joints plus the two-finger gripper, meshes, masses, joint and torque limits).
The pick-and-place program is firmware code -- pick() in hil/c/vbhil_apps.c, a
table of joint waypoints solved offline with inverse kinematics -- running on
the virtual MCU, an RP2040 / ESP32 / STM32 (--port) or a Raspberry Pi (--udp).
Every 10 ms the board gets the 8 joint angles, the fingertip contact forces and
the wrist force; it commands 8 joint targets (the 8th opens / closes the
gripper). A 4 cm, 100 g cube on the floor is gripped, lifted, carried 0.4 m
sideways and set down on the target spot; the arm returns home.

Run:    python examples/53_hil_real_arm_pick_place.py                     (needs: pip install mujoco)
Live:   mjpython examples/53_hil_real_arm_pick_place.py --view            (macOS; python on Linux / Windows)
Board:  python examples/53_hil_real_arm_pick_place.py --port /dev/ttyACM0 --board pico
        (flash first: PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\"pick\"' pio run -d hil/firmware -e pico -t upload)
"""
import math

from bridge import check
from physics_bridge import finish, physics
from real_models import load, manifest
from view3d import Show, board_link, options

SECONDS = 30.0
START, TARGET = (0.55, -0.20), (0.55, 0.20)
CUBE = dict(name="cube", shape="box", size=(0.02, 0.02, 0.02), mass=0.1, pos=(*START, 0.02),
            friction=(1.0, 0.005, 0.0001), rgba=(0.95, 0.55, 0.1, 1.0))


def main():
    args = options(__doc__, hil=True)
    ph = physics()
    check(hasattr(ph, "import_model"), "vbrobot-core >= 1.3.0 imports real robot models")
    man, model = manifest("panda"), load("panda")
    sim = ph.PhysicsSim(model, seed=5, objects=[CUBE])
    show = Show(sim, args, "53_hil_real_arm_pick_place", view="iso", zoom=1.0)
    link, label = board_link(args, man["app"])
    peak_z, grip = 0.0, 0.0
    with link:
        bridge = ph.HilBridge(sim, link, mode=man["mode"], period_s=man["period_s"], deadline_s=0.5)
        info = bridge.connect(timeout=10)

        def tick(b):
            nonlocal peak_z, grip
            z = b.sim.body_position("cube")[2]
            peak_z = max(peak_z, z)
            if z > 0.1:                                       # carried: both fingers press on it
                grip = max(grip, min(b.sim.sense()["contact"]))
            return show()

        report = bridge.run(SECONDS, on_tick=tick)
    x, y, z = sim.body_position("cube")
    miss = math.hypot(x - TARGET[0], y - TARGET[1])
    home = max(abs(q - h) for q, h in zip(sim.sense()["position"], model.home))
    check(not sim.stopped, f"no safety stop ({sim.reason})")
    check(peak_z > 0.15, f"the cube is lifted off the floor ({peak_z:.2f} m high)")
    check(grip > 1.0, f"both fingertips hold it while carrying ({grip:.1f} N)")
    check(miss < 0.02 and z < 0.03, f"it is set down on the target ({miss * 100:.1f} cm off)")
    check(home < 0.02, f"the arm returns home ({home:.3f} rad off)")
    finish("53_hil_real_arm_pick_place", sim, robot=man["title"], device=label, board=info.get("board"),
           cube_lifted_m=round(peak_z, 3), grip_force_n=round(grip, 1), placement_error_cm=round(miss * 100, 2),
           ticks=report["link"]["ticks"], rtt_ms_p50=report["link"]["rtt_ms_p50"], **show.close())


if __name__ == "__main__":
    main()
