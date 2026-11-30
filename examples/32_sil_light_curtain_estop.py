"""32 · Light curtain as the Guardian permit: stop and stay stopped (linear-3).

A gantry runs a pick-and-place loop. A simulated safety light curtain is wired
into ``create_sil_guardian(permit=...)``: while it is clear the Guardian
permits commands; the moment an operator breaks the beam the Guardian thread
latches STOP (cause ``AUTHORITY_DENIED``), the core Fleet and the simulator
halt, every later command returns ``STOPPED`` and the old session can never be
re-opened -- even after the curtain is clear again. Restarting needs a brand
new Guardian + SDK session, which this example also shows.

Run:  python examples/32_sil_light_curtain_estop.py
"""
import threading

from vbrobot import State

from bridge import check, rounded
from sil_bridge import SILCell

SAFE_Z = 0.0
PICK, PLACE = (0.5, 0.4, -0.3), (-0.5, -0.4, -0.3)


class LightCurtain:
    def __init__(self):
        self._broken = threading.Event()

    def clear(self):
        return not self._broken.is_set()

    def break_beam(self):
        self._broken.set()

    def restore(self):
        self._broken.clear()


def cycle(cell):
    """One pick-and-place cycle with safe-Z travel; returns the last outcome."""
    for x, y, z in (PICK, PLACE):
        for target in ((*cell.cell.positions("robot")[:2], SAFE_Z), (x, y, SAFE_Z), (x, y, z)):
            outcome = cell.move_to(target)
            if outcome != "DISPATCHED":
                return outcome
    return "DISPATCHED"


def main():
    curtain = LightCurtain()
    cell = SILCell("linear-3", source="example-32", permit=curtain.clear)
    cell.open()

    cycles = 0
    while cycles < 2:
        check(cycle(cell) == "DISPATCHED", "cycles run while the curtain is clear")
        cycles += 1

    # Operator reaches into the cell.
    curtain.break_beam()
    latency_ms = cell.wait_latched()
    check(latency_ms is not None and latency_ms < 250, "guardian latches STOP promptly")
    check(cell.stop_causes()[0] == "AUTHORITY_DENIED", "cause recorded")
    frozen = cell.cell.positions("robot")
    check(cell.move_to(PICK) == "STOPPED", "commands after the beam break are refused")
    check(cell.cell.fleet.state is State.STOPPED, "core Fleet halted with the guardian")
    check(cell.cell.positions("robot") == frozen, "gantry did not move after STOP")

    # Clearing the curtain does NOT resume the old session.
    curtain.restore()
    check(cell.move_to(PICK) == "STOPPED", "STOP is permanent for the session")
    try:
        cell.sdk.open()
        reopened = True
    except Exception as exc:                       # LifecycleError from vbrobot-core
        reopened, refusal = False, type(exc).__name__
    check(not reopened, "a stopped session can never be re-opened")
    first = cell.close()

    # Restart = new Guardian, new SDK, new session, new sequence numbers.
    fresh = SILCell("linear-3", source="example-32-restart", permit=curtain.clear)
    fresh.open()
    check(fresh.link.session_id != cell.link.session_id, "new session id")
    check(cycle(fresh) == "DISPATCHED", "new session runs a full cycle")
    fresh.finish("32_sil_light_curtain_estop", cycles_before_stop=cycles,
                 stop_latency_ms=round(latency_ms, 2), reopen_refused_with=refusal,
                 first_session_stop_causes=[c["cause"] for c in first["stop_causes"]],
                 frozen_position=rounded(frozen))


if __name__ == "__main__":
    main()
