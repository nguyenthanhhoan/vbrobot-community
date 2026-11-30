"""SILSDK layer for the integration examples 31-35 (simulation only).

Needs ``vbrobot-core`` >= 1.1.0 (``vbrobot.create_sil_guardian``).

``SILCell`` puts the vbrobot-core ``SILSDK`` command session in front of the
``Cell`` from ``bridge.py``::

    planner -> CommandLink.envelope(payload)   (session, authority, sequence, TTL, SHA-256)
        -> SILSDK.dispatch                     (admission: exact next sequence, fresh, intact)
        -> handler -> Cell.step / move_to      (Fleet limits + watchdog, then Sandbox)

and binds both safety layers together:

* the SIL ``Guardian`` polls a permit predicate every 5 ms and on every
  dispatch; the predicate is "the core Fleet is not STOPPED" (plus an optional
  extra check such as a light curtain), so a Fleet STOP also stops the SDK;
* a Guardian STOP (``estop``) halts the Fleet and every simulator.

STOP is permanent for the session: recovery means a new Guardian, a new SDK
and a new session, never re-activation. ``physical_release_allowed`` is
always ``False``.
"""
import hashlib
import json
import time
from collections import Counter

from vbrobot import SILSDK, SDKConfig, State, create_sil_guardian

from bridge import Cell, CellStopped, check

ADMITTED = {"DISPATCHED", "EXPIRED_BEFORE_DISPATCH", "HANDLER_FAULT"}   # consumed a sequence


class CommandLink:
    """Planner side of one SILSDK command session: builds and sends envelopes."""

    def __init__(self, sdk, session_id, authority_id, *, ttl_ms=50):
        self.sdk = sdk
        self.session_id = session_id
        self.authority_id = authority_id
        self.ttl_ns = int(ttl_ms * 1_000_000)
        self.sequence = 0                       # last admitted sequence
        self.outcomes = Counter()

    def envelope(self, payload, *, sequence=None, issued_ns=None, ttl_ns=None, digest=None,
                 session_id=None, authority_id=None):
        """Command metadata; keyword overrides exist only to demonstrate rejections."""
        issued = time.monotonic_ns() if issued_ns is None else issued_ns
        return {
            "version": 1,
            "session_id": self.session_id if session_id is None else session_id,
            "authority_id": self.authority_id if authority_id is None else authority_id,
            "sequence": self.sequence + 1 if sequence is None else sequence,
            "issued_ns": issued,
            "expires_ns": issued + (self.ttl_ns if ttl_ns is None else ttl_ns),
            "payload_sha256": digest or hashlib.sha256(payload).hexdigest(),
        }

    def send(self, payload, handler, **overrides):
        metadata = self.envelope(payload, **overrides)
        outcome = self.sdk.dispatch(metadata, payload, handler)
        if outcome in ADMITTED:
            self.sequence = metadata["sequence"]
        self.outcomes[outcome] += 1
        return outcome


def encode(op, **args):
    """Canonical JSON command payload (bytes)."""
    return json.dumps({"op": op, **args}, sort_keys=True, separators=(",", ":")).encode()


class SILCell:
    """A ``Cell`` driven only through a SILSDK command session."""

    def __init__(self, robots, *, source, authority_id="cell-authority", permit=None,
                 observability=True, ttl_ms=50, **cell_options):
        self.cell = Cell(robots, **cell_options)
        extra = permit or (lambda: True)
        self.guardian = create_sil_guardian(
            permit=lambda: self.cell.fleet.state is not State.STOPPED and extra() is True)
        self.sdk = SILSDK(self.guardian, SDKConfig(authority_id))
        self.source = source
        self.authority_id = authority_id
        self.observability = observability
        self.ttl_ms = ttl_ms
        self.link = None
        self.core_stop = None                   # reason if the core Fleet latched STOP
        self.executed = 0
        self.final = None

    # ------------------------------------------------------------ lifecycle
    def open(self):
        self.cell.start()
        session = self.sdk.open()
        if self.observability:
            # source_commit identifies the controller build (any 40-hex id).
            self.sdk.enable_observability(
                source=self.source, source_commit=hashlib.sha1(self.source.encode()).hexdigest())
        self.link = CommandLink(self.sdk, session, self.authority_id, ttl_ms=self.ttl_ms)
        return session

    @property
    def stopped(self):
        return self.guardian.latched.is_set() or self.sdk.lifecycle_state != "OPEN"

    def wait_latched(self, timeout_s=1.0):
        """Wait for the Guardian thread to latch STOP; returns the latency in ms or None."""
        start = time.monotonic()
        if not self.guardian.latched.wait(timeout_s):
            return None
        latency = (time.monotonic() - start) * 1000
        self._mirror_stop()
        return latency

    def _mirror_stop(self):
        """Guardian STOP -> halt the core Fleet and every simulator (idempotent)."""
        if self.cell.fleet.state is not State.STOPPED:
            causes = self.stop_causes()
            self.cell.halt("guardian: " + (causes[0] if causes else "stop"))

    def estop(self, cause="OPERATOR_STOP"):
        """Operator / safety PLC stop: latch the Guardian, the Fleet and the simulators."""
        self.guardian.trip(cause)
        self.cell.halt(cause.lower())

    def stop_causes(self):
        return [c["cause"] for c in self.guardian.stop_causes()]

    # -------------------------------------------------------------- commands
    def _execute(self, payload):
        """Trusted, bounded handler. Malformed commands raise -> HANDLER_FAULT."""
        command = json.loads(payload)
        op = command["op"]
        try:
            if op == "step":
                # heartbeat=False / elapsed_ms simulate a robot-side link drop.
                elapsed = int(command.get("elapsed_ms", 20))
                if not 1 <= elapsed <= 1000:
                    raise ValueError("elapsed_ms out of range")
                self.cell.step({rid: tuple(v) for rid, v in command["velocities"].items()},
                               heartbeat=command.get("heartbeat", True) is True, elapsed_ms=elapsed)
            elif op == "move_to":
                self.cell.move_to({rid: tuple(t) for rid, t in command["targets"].items()},
                                  speed=float(command.get("speed", 0.9)))
            elif op == "hold":
                ticks = int(command["ticks"])
                if not 0 < ticks <= 500:
                    raise ValueError("hold ticks out of range")
                self.cell.hold(ticks)
            else:
                raise ValueError("unknown op " + repr(op))
        except CellStopped as stop:
            # The core Fleet latched STOP; the Guardian permit now denies and the
            # gate reports STOPPED for this and every later command.
            self.core_stop = stop.reason
            return
        self.executed += 1

    def send(self, op, **args):
        outcome = self.link.send(encode(op, **args), self._execute)
        if outcome == "HANDLER_FAULT":
            self.guardian.trip("HANDLER_FAULT")     # a faulted controller stops every layer
        if outcome == "STOPPED":
            # The gate refused synchronously; let the Guardian thread record the cause.
            self.guardian.latched.wait(0.25)
        if outcome in ("STOPPED", "HANDLER_FAULT"):
            self._mirror_stop()
        return outcome

    def move_to(self, targets, *, speed=0.9):
        if not isinstance(targets, dict):
            (only,) = self.cell.robot_ids
            targets = {only: targets}
        return self.send("move_to", targets={k: list(v) for k, v in targets.items()}, speed=speed)

    def step(self, velocities, **link):
        if not isinstance(velocities, dict):
            (only,) = self.cell.robot_ids
            velocities = {only: velocities}
        return self.send("step", velocities={k: list(v) for k, v in velocities.items()}, **link)

    def hold(self, ticks):
        return self.send("hold", ticks=ticks)

    # ---------------------------------------------------------------- close
    def close(self):
        """Close commands, then telemetry, then the Guardian; returns the final report."""
        if self.final is not None:
            return self.final
        self.sdk.close()
        if self.observability:
            self.sdk.close_observability()
        self.guardian.close()
        self.cell.halt("session closed")
        self.final = self.guardian.final_report()
        check(self.final["physical_release_allowed"] is False, "guardian must never release")
        check(self.final["session_confirmed"] is False, "SIL guardian never confirms evidence")
        check(self.sdk.snapshot()["physical_release_allowed"] is False, "SDK must never release")
        return self.final

    def finish(self, example, **metrics):
        final = self.close()
        return self.cell.finish(example, sil={
            "outcomes": dict(sorted(self.link.outcomes.items())) if self.link else {},
            "commands_executed": self.executed,
            "stop_causes": [c["cause"] for c in final["stop_causes"]],
            "guardian_phase": final["phase"],
            "cleanup_status": final["cleanup_status"],
            "sdk_state": self.sdk.lifecycle_state,
        }, **metrics)
