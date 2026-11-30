"""47 · HIL 3D: the crawl gait runs on the controller board and walks the 3D quadruped (quadruped).

The walking controller is firmware code -- crawl() in hil/c/vbhil_apps.c --
running on the device under test: the virtual MCU here, or the same code
flashed to an ESP32 / STM32 / RP2040 (--port) or running on a Raspberry Pi /
Jetson (--udp). Every 10 ms the simulator sends the 12 encoder angles, the
IMU and the four foot-contact forces; the board answers with 12 joint
targets. The robot stands up, sways its body sideways and crawls forward
one leg at a time; the foot-contact sensors show the load moving between
the feet (three_feet_share = share of the time three or more feet push).

Run:    python examples/47_hil_3d_quadruped_crawl.py                     (needs: pip install mujoco)
Live:   mjpython examples/47_hil_3d_quadruped_crawl.py --view            (macOS; python on Linux / Windows)
Board:  python examples/47_hil_3d_quadruped_crawl.py --port /dev/ttyUSB0 --board esp32
        (flash first: PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\"crawl\"' pio run -d hil/firmware -e esp32dev -t upload)
"""
from bridge import check
from physics_bridge import finish, model, physics
from view3d import Show, board_link, options

PERIOD, SECONDS = 0.01, 16.0


def main():
    args = options(__doc__, hil=True)
    ph = physics()
    sim = ph.PhysicsSim(model("quadruped"), seed=7)
    show = Show(sim, args, "47_hil_3d_quadruped_crawl", view="iso", zoom=0.9)
    link, label = board_link(args, "crawl")
    lowest, samples, three_feet = 9.0, 0, 0
    with link:
        bridge = ph.HilBridge(sim, link, mode="position", period_s=PERIOD, deadline_s=0.5)
        info = bridge.connect(timeout=10)

        def tick(b):
            nonlocal lowest, samples, three_feet
            if b.sim.time > 4.0:
                lowest = min(lowest, b.sim.base_height())
                samples += 1
                three_feet += sum(1 for f in b.sim.sense()["contact"] if f > 1.0) >= 3
            return show()

        report = bridge.run(SECONDS, on_tick=tick)
    x, y, _ = sim.body_position("trunk")
    check(not sim.stopped, f"no safety stop ({sim.reason})")
    check(x > 0.5, f"the board's gait walks the robot forward ({x:.2f} m)")
    check(abs(y) < 0.15, f"it walks straight ({y:+.3f} m sideways)")
    check(lowest > 0.3, f"the trunk never sags ({lowest:.3f} m lowest)")
    share = three_feet / max(samples, 1)
    finish("47_hil_3d_quadruped_crawl", sim, device=label, board=info.get("board"), walked_m=round(x, 3),
           sideways_m=round(y, 3), lowest_trunk_m=round(lowest, 3), three_feet_share=round(share, 3), ticks=report["link"]["ticks"],
           rtt_ms_p50=report["link"]["rtt_ms_p50"], **show.close())


if __name__ == "__main__":
    main()
