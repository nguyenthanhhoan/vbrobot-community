"""43 · HIL: bringing up a 42-joint humanoid controller on a test stand (humanoid-42).

Before a full-size humanoid can stand, its joint controller is brought up with
the robot hanging on a stand. The physics model mounts the 42-DOF humanoid
(68 kg, 3-DOF wrists, 6-DOF hands, fingertip and foot contact sensors) on a
fixed base and runs the controller board in the loop at 200 Hz.

First the link budget: SENSOR + COMMAND frames for 42 joints decide which
connection can carry which loop rate -- a 921600-baud UART is not enough for
200 Hz, USB full speed or Ethernet/UDP is.

Run:  python examples/43_hil_humanoid42_test_stand.py      (needs: pip install mujoco)
"""
from bridge import check
from physics_bridge import device, finish, model, physics
from vbrobot_community.hil import frame_bytes, max_tick_hz

PERIOD = 0.005           # 200 Hz
LINKS = {"UART 115200": (115200, 10), "UART 921600": (921600, 10), "UART 2 Mbit/s": (2_000_000, 10),
         "USB full speed (~6 Mbit/s usable)": (6_000_000, 8), "Ethernet UDP 100 Mbit/s": (100_000_000, 8)}


def main():
    ph = physics()
    robot = model("humanoid-42")
    sizes = frame_bytes(42, len(robot.contact_sites))
    budget = {name: round(max_tick_hz(42, bps, n_contacts=len(robot.contact_sites), bits_per_byte=bits))
              for name, (bps, bits) in LINKS.items()}
    check(budget["UART 921600"] < 1 / PERIOD < budget["USB full speed (~6 Mbit/s usable)"],
          "200 Hz needs more than a 921600-baud UART")

    sim = ph.PhysicsSim(robot, seed=7, fixed_base=True)
    argv, label = device()
    with ph.ProcessTransport(argv) as link:
        bridge = ph.HilBridge(sim, link, mode="position", period_s=PERIOD, deadline_s=0.5)
        bridge.connect(timeout=10)
        report = bridge.run(3.0)
    stats = report["link"]
    ticks = round(3.0 / PERIOD)
    check(report["stop_code"] is None and not sim.stopped, f"no STOP on the stand ({sim.reason})")
    check(stats["commands"] == ticks, "all 42 joints commanded every tick")
    sense = sim.sense()
    check(len(sense["position"]) == 42 and len(sense["contact"]) == 12, "42 joints, 12 contact sensors")
    finish("43_hil_humanoid42_test_stand", sim, device=label, control_hz=round(1 / PERIOD),
           frame_bytes=sizes, max_rate_hz_by_link=budget, link=stats)


if __name__ == "__main__":
    main()
