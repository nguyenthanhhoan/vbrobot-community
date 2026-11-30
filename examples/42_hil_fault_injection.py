"""42 · HIL: lossy links and an unplugged controller -- the simulator fails safe (industrial-6).

Two faults a real bench sees:

1. A noisy link: 3 % of frames are lost, 3 % corrupted (CRC-32C rejects them)
   and 3 % duplicated. The lockstep bridge holds the last command for a missed
   tick, ignores duplicates of old ticks and keeps running.
2. The controller board is unplugged mid-motion (its process is killed). As
   soon as the link is lost -- or after ``max_missed`` consecutive ticks without
   a command -- the bridge latches STOP, the simulated drives brake and the arm
   comes to rest: nothing keeps moving on stale commands.

Run:  python examples/42_hil_fault_injection.py      (needs: pip install mujoco)
"""
from bridge import check
from physics_bridge import device, finish, model, physics

PERIOD = 0.004


def main():
    ph = physics()
    argv, label = device()

    # 1. lossy link
    sim = ph.PhysicsSim(model("industrial-6"), seed=6)
    with ph.FaultyTransport(ph.ProcessTransport(argv), drop=0.03, corrupt=0.03, duplicate=0.03, seed=11) as link:
        bridge = ph.HilBridge(sim, link, mode="position", period_s=PERIOD, deadline_s=0.05, max_missed=6)
        bridge.connect(timeout=10)
        lossy = bridge.run(4.0)
        injected = dict(link.injected)
    ticks = round(4.0 / PERIOD)
    check(lossy["stop_code"] is None, "a few lost frames do not stop the session")
    check(lossy["link"]["missed"] > 0 and lossy["link"]["commands"] + lossy["link"]["missed"] == ticks,
          "lost and corrupted frames are counted as missed ticks")
    check(lossy["link"]["max_consecutive_missed"] < 6, "never too many in a row")

    # 2. controller unplugged
    sim = ph.PhysicsSim(model("industrial-6"), seed=6)
    with ph.ProcessTransport(argv) as link:
        bridge = ph.HilBridge(sim, link, mode="torque", period_s=PERIOD, deadline_s=0.05, max_missed=3)
        bridge.connect(timeout=10)
        bridge.run(2.0)
        moving = max(abs(v) for v in sim.true_state()["velocity"])
        link.proc.kill()                                   # pull the plug
        cut = bridge.run(2.0)
    check(cut["stop_code"] == 1 and sim.stopped, "a lost controller latches STOP")
    check(sim.reason in ("link lost", "3 consecutive missed commands"), f"stop reason: {sim.reason}")
    check(cut["link"]["max_consecutive_missed"] <= 3, "STOP no later than max_missed ticks")
    for _ in range(250):                                  # 0.5 s more physics: the drives brake
        sim.step(0.002)
    resting = max(abs(v) for v in sim.true_state()["velocity"])
    check(moving > 0.05 and resting < 0.02, f"the arm brakes to rest ({moving:.3f} -> {resting:.4f} rad/s)")
    finish("42_hil_fault_injection", sim, device=label,
           lossy_link={"injected": injected, **{k: lossy["link"][k] for k in ("commands", "missed", "stale",
                                                                             "max_consecutive_missed")}},
           unplugged={"stop_code": cut["stop_code"], "reason": sim.reason, "speed_before_rad_s": round(moving, 3),
                      "speed_after_brake_rad_s": round(resting, 4)})


if __name__ == "__main__":
    main()
