"""41 · HIL: a controller board drives the simulated arm in torque mode (industrial-6).

Hardware-in-the-loop as used before the real robot exists: the controller
under test runs on a device -- here the virtual MCU (the same C99 code that is
flashed to an ESP32 / STM32 / Arduino / RP2040) or the Python SBC client -- and
talks to the physics simulator through the VBrobot HIL protocol. Every 4 ms
the simulator sends SENSOR (encoder angles, velocities, motor torques, IMU)
and the device answers with joint torques; the simulator applies them through
the motor model and advances the physics (lockstep). With a real board, only
the transport changes: SerialTransport("/dev/ttyUSB0") instead of a process.

Run:  python examples/41_hil_arm_torque_control.py      (needs: pip install mujoco)
"""
from bridge import check
from physics_bridge import device, finish, model, physics

PERIOD = 0.004          # 250 Hz control loop
SECONDS = 6.0


def main():
    ph = physics()
    sim = ph.PhysicsSim(model("industrial-6"), seed=5)
    argv, label = device()
    efforts = [j.effort for j in sim.joints]
    peak_effort, lo, hi = 0.0, list(sim.true_state()["position"]), list(sim.true_state()["position"])
    with ph.ProcessTransport(argv) as link:
        bridge = ph.HilBridge(sim, link, mode="torque", period_s=PERIOD, deadline_s=0.5)
        info = bridge.connect(timeout=10)

        def watch(b):
            nonlocal peak_effort
            q = b.sim.true_state()["position"]
            for k, v in enumerate(q):
                lo[k], hi[k] = min(lo[k], v), max(hi[k], v)
            peak_effort = max(peak_effort, max(abs(t) / e for t, e in zip(b.sim.applied, efforts)))

        report = bridge.run(SECONDS, on_tick=watch)
    link_stats = report["link"]
    ticks = round(SECONDS / PERIOD)
    check(report["stop_code"] is None and not sim.stopped, f"no STOP ({sim.reason})")
    check(link_stats["ticks"] == ticks and link_stats["commands"] == ticks, "one command per tick, none missed")
    check(link_stats["bad_frames"] == 0 and link_stats["stale"] == 0, "clean link")
    swing = [h - l for h, l in zip(hi, lo)]
    check(min(swing) > 0.05, "the device's torque controller moves every joint")
    check(peak_effort <= 1.0 + 1e-9, "torques stay within each motor's limit")
    finish("41_hil_arm_torque_control", sim, device=label, board=(info or {}).get("board"),
           firmware=(info or {}).get("firmware"), control_hz=round(1 / PERIOD), link=link_stats,
           joint_swing_rad=[round(s, 3) for s in swing], peak_torque_share=round(peak_effort, 3))


if __name__ == "__main__":
    main()
