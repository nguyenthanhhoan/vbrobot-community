"""33 · Observability and tamper-evident evidence from a SILSDK session (mobile).

An AGV drives a delivery route through SILSDK. After every leg the controller
polls component health (authority, watchdog, guardian, cleanup); at the end it
reads the bounded event journal, collects ``health_snapshot`` and
``event_journal`` evidence, exports them to JSON files and re-verifies each
file's SHA-256 (canonical JSON of the body) -- a forged field is detected.
Evidence always reports ``release_gate: BLOCKED`` -- it documents a SIL run,
it never authorises a physical one.

Run:  python examples/33_sil_observability_evidence.py [--out DIR]
"""
import argparse
import hashlib
import json
import math
import tempfile
from pathlib import Path

from bridge import POLICY, DiffDrive, check
from sil_bridge import SILCell

ROUTE = [("dock", 0.0, 0.0), ("rack-A", 1.2, 0.0), ("rack-B", 1.2, 0.8), ("pack", 0.0, 0.8)]


def canonical_sha256(body):
    """Evidence digest: SHA-256 of the body as canonical JSON."""
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def drive_leg(cell, base, gx, gy):
    """Turn on the spot, then drive straight; one SILSDK command per 20 ms step."""
    count = 0
    for phase in ("turn", "drive"):
        for _ in range(2000):
            dx, dy = gx - base.x, gy - base.y
            dist, heading = math.hypot(dx, dy), math.atan2(dy, dx)
            err = math.atan2(math.sin(heading - base.yaw), math.cos(heading - base.yaw))
            if phase == "turn" and abs(err) < 0.01:
                break
            if phase == "drive" and dist < 0.01:
                break
            v, w = (0.0, max(-0.8, min(0.8, 3 * err))) if phase == "turn" else (
                min(0.18, 1.5 * dist), max(-0.8, min(0.8, 3 * err)))
            check(cell.step(base.wheel_speeds(v, w)) == "DISPATCHED", "drive command admitted")
            base.update(cell.cell.sims["robot"].telemetry(POLICY))
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="directory for the evidence files")
    args = parser.parse_args()

    cell = SILCell("mobile", source="example-33")
    cell.open()
    base = DiffDrive()
    legs = []
    for name, gx, gy in ROUTE[1:] + ROUTE[:1]:
        steps = drive_leg(cell, base, gx, gy)
        health = cell.sdk.poll()
        check(all(health.values()), f"all components healthy after leg to {name}")
        check(math.hypot(base.x - gx, base.y - gy) < 0.02, f"arrived at {name}")
        legs.append({"to": name, "commands": steps, "pose": [round(base.x, 3), round(base.y, 3)]})

    snapshot = cell.sdk.health()
    check(snapshot["physical_release_allowed"] is False, "health never allows release")
    components = snapshot["components"]["components"]
    check(components["guardian"]["state"] == "stop_not_observed", "guardian running, no stop")

    journal = cell.sdk.events()
    # The journal is a bounded ring: old events are dropped, never silently lost.
    check(journal["retained"] <= journal["capacity"], "journal stays within capacity")
    check(journal["total"] == journal["retained"] + journal["dropped"], "drops are counted")
    check(journal["events"][-1]["code"] == "DISPATCHED", "latest command is journalled")

    with tempfile.TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(parents=True, exist_ok=True)
        exported = {}
        for kind in ("health_snapshot", "event_journal"):
            evidence = cell.sdk.collect_evidence(kind)
            check(evidence["body"]["release_gate"] == "BLOCKED", f"{kind}: release gate blocked")
            check(evidence["body"]["provenance"]["session_id"] == cell.link.session_id,
                  f"{kind}: bound to this session")
            path = out / f"{kind}.json"
            digest = cell.sdk.export_evidence(kind, str(path))
            document = json.loads(path.read_text(encoding="utf-8"))
            check(document["sha256"] == digest == canonical_sha256(document["body"]),
                  f"{kind}: exported file verifies")
            forged = json.loads(json.dumps(document["body"]))
            forged["release_gate"] = "OPEN"
            check(canonical_sha256(forged) != digest, f"{kind}: tampering is detectable")
            exported[kind] = {"file": path.name, "sha256": digest[:16] + "…",
                              "bytes": path.stat().st_size, "verified": True}

    cell.finish("33_sil_observability_evidence", legs=legs,
                odometry_m=round(base.distance, 3),
                journal={k: journal[k] for k in ("capacity", "total", "retained", "dropped")},
                evidence=exported)


if __name__ == "__main__":
    main()
