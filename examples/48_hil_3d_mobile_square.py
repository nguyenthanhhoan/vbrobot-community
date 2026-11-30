"""48 · HIL 3D: the board drives the mobile base around a square using only its gyro (mobile).

drive() in hil/c/vbhil_apps.c runs on the device under test and commands the
two wheel velocities. It knows nothing about positions: it integrates the
IMU yaw rate the simulator sends every 10 ms, drives each 0.45 m side with a
heading correction and turns 90 degrees on the gyro. The 3D physics decides
what really happens -- wheel friction, scrub while turning, motor limits --
and the base has to come back to where it started.

Run:    python examples/48_hil_3d_mobile_square.py                     (needs: pip install mujoco)
Live:   mjpython examples/48_hil_3d_mobile_square.py --view            (macOS; python on Linux / Windows)
Board:  python examples/48_hil_3d_mobile_square.py --port COM5 --board stm32
        (flash first: PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\"drive\"' pio run -d hil/firmware -e nucleo_f446re -t upload)
"""
import math

from bridge import check
from physics_bridge import finish, model, physics
from view3d import Show, board_link, options

PERIOD, SECONDS = 0.01, 28.0


def main():
    args = options(__doc__, hil=True)
    ph = physics()
    sim = ph.PhysicsSim(model("mobile"), seed=8)
    show = Show(sim, args, "48_hil_3d_mobile_square", view="iso", zoom=0.6)
    link, label = board_link(args, "drive")
    xs, ys = [], []
    with link:
        bridge = ph.HilBridge(sim, link, mode="velocity", period_s=PERIOD, deadline_s=0.5)
        info = bridge.connect(timeout=10)

        def tick(b):
            x, y, _ = b.sim.body_position("chassis")
            xs.append(x)
            ys.append(y)
            return show()

        report = bridge.run(SECONDS, on_tick=tick)
    x, y, _ = sim.body_position("chassis")
    side_x, side_y = max(xs) - min(xs), max(ys) - min(ys)
    check(not sim.stopped, f"no safety stop ({sim.reason})")
    check(0.3 < side_x < 0.6 and 0.3 < side_y < 0.6, f"it drives a square ({side_x:.2f} x {side_y:.2f} m)")
    check(math.hypot(x, y) < 0.1, f"the gyro loop brings it back to the start ({math.hypot(x, y) * 100:.1f} cm off)")
    finish("48_hil_3d_mobile_square", sim, device=label, board=info.get("board"),
           square_m=[round(side_x, 3), round(side_y, 3)], closing_error_m=round(math.hypot(x, y), 3),
           ticks=report["link"]["ticks"], rtt_ms_p50=report["link"]["rtt_ms_p50"], **show.close())


if __name__ == "__main__":
    main()
