"""51 · HIL real model: the board trots the real Unitree Go2 quadruped forward in 3D (quadruped).

The Go2 model comes from its maker's published description (models/unitree_go2:
meshes, 15.2 kg, measured inertias, joint limits and motor torques). The trot
controller is firmware code -- walk4() in hil/c/vbhil_apps.c -- running on the
device under test: the virtual MCU here, or the same code flashed to an ESP32 /
STM32 / RP2040 (--port) or running on a Raspberry Pi / Jetson (--udp). Every
10 ms the simulator sends the 12 encoder angles, the IMU and the four foot
forces; the board answers with 12 joint targets. The robot stands up in its
home pose and trots: diagonal leg pairs (front-left + rear-right, front-right +
rear-left) swing together every 0.2 s.

Run:    python examples/51_hil_real_quadruped_trot.py                     (needs: pip install mujoco)
Live:   mjpython examples/51_hil_real_quadruped_trot.py --view            (macOS; python on Linux / Windows)
Board:  python examples/51_hil_real_quadruped_trot.py --port /dev/ttyUSB0 --board esp32
        (flash first: PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\"walk4\"' pio run -d hil/firmware -e esp32dev -t upload)
"""
from bridge import check
from physics_bridge import finish, physics
from real_models import load, manifest
from view3d import Show, board_link, options

SECONDS = 10.0


def main():
    args = options(__doc__, hil=True)
    ph = physics()
    check(hasattr(ph, "import_model"), "vbrobot-core >= 1.3.0 imports real robot models")
    man, model = manifest("go2"), load("go2")
    sim = ph.PhysicsSim(model, seed=7)
    show = Show(sim, args, "51_hil_real_quadruped_trot", view="iso", zoom=0.8)
    link, label = board_link(args, man["app"])
    lowest = 9.0
    with link:
        bridge = ph.HilBridge(sim, link, mode=man["mode"], period_s=man["period_s"], deadline_s=0.5)
        info = bridge.connect(timeout=10)

        def tick(b):
            nonlocal lowest
            if b.sim.time > 1.0:
                lowest = min(lowest, b.sim.base_height())
            return show()

        report = bridge.run(SECONDS, on_tick=tick)
    x, y, _ = sim.body_position("base")
    check(not sim.stopped, f"no safety stop ({sim.reason})")
    check(x > 1.5, f"the board's trot moves the robot forward ({x:.2f} m)")
    check(abs(y) < 0.2, f"it trots straight ({y:+.3f} m sideways)")
    check(lowest > 0.2, f"the trunk never sags ({lowest:.3f} m lowest)")
    finish("51_hil_real_quadruped_trot", sim, robot=man["title"], device=label, board=info.get("board"),
           walked_m=round(x, 3), speed_m_s=round(x / (SECONDS - 1.5), 3), sideways_m=round(y, 3),
           lowest_trunk_m=round(lowest, 3), ticks=report["link"]["ticks"], rtt_ms_p50=report["link"]["rtt_ms_p50"],
           **show.close())


if __name__ == "__main__":
    main()
