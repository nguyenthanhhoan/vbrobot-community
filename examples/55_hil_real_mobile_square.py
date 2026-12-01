"""55 · HIL real model: the board drives the real PAL TIAGo mobile robot around a square on its gyro (mobile).

The TIAGo model is the robot's published description (models/pal_tiago: 73 kg,
two drive wheels, four passive casters, torso, head and arm). The two wheels
are driven; torso, head and arm are locked in their home pose and the casters
roll freely. The controller is the same firmware code as example 48 -- drive()
in hil/c/vbhil_apps.c -- on the virtual MCU, an STM32 / ESP32 (--port) or the
robot's on-board computer (--udp): every 10 ms it reads the wheel encoders and
the IMU, drives straight with a heading correction and turns 90 degrees on the
integrated gyro yaw rate, four times, closing the square.

Run:    python examples/55_hil_real_mobile_square.py                      (needs: pip install mujoco)
Live:   mjpython examples/55_hil_real_mobile_square.py --view             (macOS; python on Linux / Windows)
Board:  python examples/55_hil_real_mobile_square.py --udp 192.168.1.50:9870
        (on the SBC: python3 vbhil_client.py --udp-listen 9870 --app drive)
"""
import math

from bridge import check
from physics_bridge import finish, physics
from real_models import load, manifest
from view3d import Show, board_link, options

SECONDS = 28.0


def main():
    args = options(__doc__, hil=True)
    ph = physics()
    check(hasattr(ph, "import_model"), "vbrobot-core >= 1.3.0 imports real robot models")
    man, model = manifest("tiago"), load("tiago")
    sim = ph.PhysicsSim(model, seed=8)
    base = model.bodies[0].name
    show = Show(sim, args, "55_hil_real_mobile_square", view="iso", zoom=0.6)
    link, label = board_link(args, man["app"])
    xs, ys = [], []
    with link:
        bridge = ph.HilBridge(sim, link, mode=man["mode"], period_s=man["period_s"], deadline_s=0.5)
        info = bridge.connect(timeout=10)

        def tick(b):
            x, y, _ = b.sim.body_position(base)
            xs.append(x)
            ys.append(y)
            return show()

        report = bridge.run(SECONDS, on_tick=tick)
    x, y, _ = sim.body_position(base)
    side_x, side_y = max(xs) - min(xs), max(ys) - min(ys)
    check(not sim.stopped, f"no safety stop ({sim.reason})")
    check(0.3 < side_x < 0.6 and 0.3 < side_y < 0.6, f"it drives a square ({side_x:.2f} x {side_y:.2f} m)")
    check(math.hypot(x, y) < 0.05, f"the gyro loop brings it back to the start ({math.hypot(x, y) * 100:.1f} cm off)")
    finish("55_hil_real_mobile_square", sim, robot=man["title"], device=label, board=info.get("board"),
           square_m=[round(side_x, 3), round(side_y, 3)], closing_error_m=round(math.hypot(x, y), 3),
           locked_joints=len(model.locked), ticks=report["link"]["ticks"], rtt_ms_p50=report["link"]["rtt_ms_p50"],
           **show.close())


if __name__ == "__main__":
    main()
