"""31 · SILSDK command session: every move is a signed-off envelope (industrial-6).

A cell controller drives a 6-axis arm only through ``SILSDK.dispatch``. Each
command carries the session id, the authority id, the exact next sequence
number, a short TTL and the SHA-256 of its payload. The example then plays the
attacks and mistakes the admission check must refuse -- replayed, tampered,
out-of-order, expired, foreign-session and over-long-TTL commands -- and proves
that none of them moved the robot and that the session stays usable.

Run:  python examples/31_sil_command_session.py
"""
import hashlib
import time

from bridge import check, rounded
from sil_bridge import SILCell, encode

HOME = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
PICK = (0.6, -0.5, 0.9, 0.0, 0.4, 0.0)
PLACE = (-0.7, -0.4, 0.8, 0.0, 0.5, 1.2)


def main():
    cell = SILCell("industrial-6", source="example-31")
    session = cell.open()
    link, rid = cell.link, "robot"

    # 1. Normal operation: three admitted moves.
    for target in (PICK, PLACE, HOME):
        check(cell.move_to(target) == "DISPATCHED", "normal move must be dispatched")
    check(rounded(cell.cell.positions(rid)) == list(HOME), "arm back home")
    check(link.sequence == 3, "three sequences consumed")

    # 2. Rejections. Each one must leave the arm exactly where it is.
    payload = encode("move_to", targets={rid: list(PICK)}, speed=0.9)
    handler = cell._execute
    last = link.envelope(payload, sequence=3)              # replay of an old sequence
    attempts = {
        "replayed sequence": dict(sequence=3),
        "sequence gap": dict(sequence=link.sequence + 5),
        "tampered payload": dict(digest=hashlib.sha256(b"something else").hexdigest()),
        "foreign session": dict(session_id="f" * 64),
        "wrong authority": dict(authority_id="intruder"),
        "already expired": dict(issued_ns=time.monotonic_ns() - 200_000_000),
        "TTL beyond limit": dict(ttl_ns=60_000_000_000),
    }
    rejected = {}
    before = cell.cell.positions(rid)
    for name, override in attempts.items():
        outcome = link.send(payload, handler, **override)
        rejected[name] = outcome
        check(outcome == "ADMISSION_REJECTED", f"{name} must be rejected, got {outcome}")
        check(cell.cell.positions(rid) == before, f"{name} must not move the arm")
    check(cell.sdk.dispatch(dict(last, version=2), payload, handler) == "SCHEMA_REJECTED",
          "unknown envelope version is a schema error")
    check(cell.sdk.dispatch(link.envelope(b"x" * 70_000), b"x" * 70_000, handler)
          == "PAYLOAD_REJECTED", "oversized payload is rejected before admission")
    check(link.sequence == 3, "rejections never consume a sequence")

    # 3. The session is still healthy: the next correct command is admitted.
    check(cell.move_to(PICK) == "DISPATCHED", "session continues after rejections")
    check(rounded(cell.cell.positions(rid)) == list(PICK), "arm reached the pick pose")

    events = cell.sdk.events()["events"]
    codes = [e["code"] for e in events if e["source"] == "command_gate"]
    check(codes.count("DISPATCHED") == 4 and codes.count("ADMISSION_REJECTED") == 7,
          "every outcome is journalled")
    cell.finish("31_sil_command_session", session_id=session[:16] + "…",
                rejected=rejected, last_sequence=link.sequence)


if __name__ == "__main__":
    main()
