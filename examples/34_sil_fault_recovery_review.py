"""34 · Controller fault, recovery review and a clean restart (quadruped).

A quadruped stands up and shifts its weight through SILSDK commands. Then the
gait planner sends a command the trusted handler cannot execute: the handler
raises, the gate reports ``HANDLER_FAULT``, the bridge latches the Guardian
(cause ``HANDLER_FAULT``) and the core Fleet, and every later command is
``STOPPED``. The operator asks for a recovery review -- it must be explicitly
requested, can be run only once, and is denied (the SIL Guardian never
confirms stop evidence). The review is exported as ``recovery_report``
evidence. The only way forward is a new Guardian + session that re-runs the
start-up sequence from scratch.

Run:  python examples/34_sil_fault_recovery_review.py
"""
from vbrobot import State

from bridge import check, rounded
from sil_bridge import SILCell


def leg_pose(hip, thigh, knee):
    return [hip, thigh, knee] * 4                 # fl, fr, rl, rr x (hip, thigh, knee)


STAND = leg_pose(0.0, 0.45, -0.9)
SHIFT_L = leg_pose(0.15, 0.45, -0.9)
SHIFT_R = leg_pose(-0.15, 0.45, -0.9)


def stand_up(cell):
    for pose in (STAND, SHIFT_L, SHIFT_R, STAND):
        check(cell.move_to(pose, speed=0.8) == "DISPATCHED", "posture command admitted")
    check(cell.hold(10) == "DISPATCHED", "hold admitted")


def main():
    cell = SILCell("quadruped", source="example-34")
    cell.open()
    stand_up(cell)

    # A planner bug: an operation the handler does not implement.
    pose_before = cell.cell.positions("robot")
    check(cell.send("jump", height_m=0.4) == "HANDLER_FAULT", "unknown op faults the handler")
    check(cell.stop_causes() == ["HANDLER_FAULT"], "guardian latched with the fault cause")
    check(cell.cell.fleet.state is State.STOPPED, "core Fleet halted too")
    check(cell.hold(5) == "STOPPED", "nothing is admitted after the fault")
    check(cell.cell.positions("robot") == pose_before, "robot kept its last safe pose")

    # Recovery review: explicit request only, once, and denied.
    try:
        cell.sdk.review_recovery()
        implicit_refused = False
    except Exception as exc:                       # RecoveryRequestError
        implicit_refused = type(exc).__name__
    check(implicit_refused, "review needs requested=True")
    review = cell.sdk.review_recovery(requested=True)
    check(review["phase"] == "RECOVERY_DENIED" and not review["eligible"], "recovery denied")
    check(review["old_session_reactivation_allowed"] is False, "old session never reactivates")
    check(review["command_authority_granted"] is False, "no command authority from a review")
    check(review["predecessor_id"] == cell.link.session_id, "review bound to the faulted session")
    try:
        cell.sdk.review_recovery(requested=True)
        second = "allowed"
    except Exception as exc:                       # RecoveryUnavailableError
        second = type(exc).__name__
    check(second != "allowed", "a review runs only once")
    report = cell.sdk.collect_evidence("recovery_report")
    check(report["body"]["release_gate"] == "BLOCKED", "recovery evidence keeps the gate blocked")
    first = cell.close()

    # Clean restart: new guardian, new session, start-up sequence from zero.
    fresh = SILCell("quadruped", source="example-34-restart")
    fresh.open()
    check(fresh.cell.positions("robot") == (0.0,) * 12, "restart begins from the initial state")
    stand_up(fresh)
    check(rounded(fresh.cell.positions("robot")) == rounded(STAND), "standing again")
    fresh.finish("34_sil_fault_recovery_review", review_phase=review["phase"],
                 review_reasons=review["reasons"], implicit_review_refused=implicit_refused,
                 second_review=second,
                 faulted_session_causes=[c["cause"] for c in first["stop_causes"]])


if __name__ == "__main__":
    main()
