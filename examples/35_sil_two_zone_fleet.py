"""35 · Two safety zones, two SILSDK sessions, one cascading watchdog (multi).

Zone A is an AGV feeding a 6-axis arm; zone B is a humanoid at a packing
table. Each zone has its own Guardian, its own SILSDK session and its own
authority id, so a stop in one zone never stops the other.

* Zone A: the AGV's robot-side link drops (no heartbeat for > 100 ms). The
  vbrobot-core Fleet watchdog latches STOP, the zone A Guardian permit (which
  follows the Fleet) denies, and SILSDK refuses every further command.
* Zone B keeps working, then its operator presses the e-stop.

A command signed for zone A is also replayed into zone B to show that
sessions and authorities are not interchangeable.

Run:  python examples/35_sil_two_zone_fleet.py
"""
from vbrobot import State

from bridge import check, rounded
from sil_bridge import SILCell, encode

ARM_REACH = (0.5, -0.6, 1.0, 0.0, 0.5, 0.0)
# humanoid joints: neck, then left/right shoulder, elbow, hip, knee, ankle
READY = (0.0, 0.3, 0.6, 0.0, 0.0, 0.0, 0.3, 0.6, 0.0, 0.0, 0.0)
PACK = (-0.3, 0.9, 1.1, 0.0, 0.0, 0.0, 0.9, 1.1, 0.0, 0.0, 0.0)   # look down, both hands forward


def main():
    zone_a = SILCell({"agv": "mobile", "arm": "industrial-6"}, source="example-35-zone-a",
                     authority_id="zone-a")
    zone_b = SILCell("humanoid", source="example-35-zone-b", authority_id="zone-b")
    zone_a.open()
    zone_b.open()

    # Normal work in both zones.
    for _ in range(25):
        check(zone_a.step({"agv": (1.5, 1.5)}) == "DISPATCHED", "AGV drives in zone A")
    check(zone_a.move_to({"arm": ARM_REACH, "agv": zone_a.cell.positions("agv")}) == "DISPATCHED",
          "arm reaches in zone A")
    check(zone_b.move_to(READY) == "DISPATCHED", "humanoid moves in zone B")

    # A zone A envelope is worthless in zone B.
    payload = encode("hold", ticks=1)
    foreign = zone_a.link.envelope(payload)
    check(zone_b.sdk.dispatch(foreign, payload, zone_b._execute) == "ADMISSION_REJECTED",
          "zone A command rejected by zone B")

    # Zone A: robot-side link drop -> core watchdog -> Guardian -> SILSDK.
    outcome, lost_steps = "DISPATCHED", 0
    while outcome == "DISPATCHED" and lost_steps < 20:
        outcome = zone_a.step({"agv": (1.5, 1.5)}, heartbeat=False)
        lost_steps += 1
    check(outcome == "STOPPED", "watchdog stop reaches the SDK")
    check(zone_a.core_stop is not None, "core Fleet reported the watchdog stop")
    check(zone_a.stop_causes()[:1] == ["AUTHORITY_DENIED"], "zone A guardian latched")
    check(zone_a.cell.fleet.state is State.STOPPED, "zone A fleet stopped")
    check(lost_steps * 20 >= 100, "stop only after the 100 ms watchdog window")
    check(zone_a.hold(1) == "STOPPED", "zone A stays stopped")

    # Zone B is unaffected and keeps working.
    check(not zone_b.stopped, "zone B still open")
    for _ in range(3):
        check(zone_b.move_to(PACK) == "DISPATCHED", "zone B packs")
        check(zone_b.move_to(READY) == "DISPATCHED", "zone B returns")
    check(rounded(zone_b.cell.positions("robot")) == rounded(READY), "humanoid at its pose")

    # Zone B operator e-stop.
    zone_b.estop("OPERATOR_STOP")
    check(zone_b.move_to(PACK) == "STOPPED", "zone B stopped by its operator")

    summary_a = zone_a.close()
    zone_b.finish("35_sil_two_zone_fleet", zone_a={
        "core_stop_reason": zone_a.core_stop,
        "steps_without_heartbeat": lost_steps,
        "stop_causes": [c["cause"] for c in summary_a["stop_causes"]],
        "outcomes": dict(sorted(zone_a.link.outcomes.items())),
    }, zone_b_stop_causes=zone_b.stop_causes())


if __name__ == "__main__":
    main()
