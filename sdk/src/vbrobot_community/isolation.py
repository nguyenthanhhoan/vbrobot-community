"""Host-side protocol for future OS-isolated plugin workers.

No untrusted Python execution is enabled by this module.
"""
import json
from .capabilities import Capability, CapabilityPolicy
from .sandbox import Sandbox

MAX_MESSAGE_BYTES = 16384


class IsolationUnavailable(RuntimeError):
    """No verified execution backend is available."""


def run_plugin(*args, **kwargs):
    """Fail closed until an independently verified OS backend exists."""
    raise IsolationUnavailable("Untrusted plugin execution is disabled")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate protocol field")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Non-finite JSON constant")


class HostProtocol:
    """Owner-controlled capability mediation for bounded JSON requests.

    This is not an OS isolation backend. Never pass this object to plugins.
    """

    def __init__(self, sandbox: Sandbox, policy: CapabilityPolicy):
        if type(sandbox) is not Sandbox or type(policy) is not CapabilityPolicy:
            raise TypeError("Expected owner-controlled sandbox and policy")
        self._sandbox = sandbox
        self._policy = policy

    def handle(self, payload: bytes) -> bytes:
        """Process a single request; latch STOP on malformed or denied input."""
        try:
            if type(payload) is not bytes or not 0 < len(payload) <= MAX_MESSAGE_BYTES:
                raise ValueError("Invalid message size or type")
            request = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique,
                                 parse_constant=_reject_constant)
            if type(request) is not dict:
                raise ValueError("Expected request object")
            operation = request.get("op")
            if operation == "telemetry" and set(request) == {"op"}:
                state = self._sandbox.telemetry(self._policy)
                response = dict(profile=state.profile, tick=state.clock.tick,
                                time_ns=state.clock.time_ns, joint_names=state.joint_names,
                                positions=state.positions, velocities=state.velocities,
                                stopped=state.stopped, physical_release_allowed=False)
            elif operation == "plan_motion" and set(request) == {"op", "velocities"}:
                self._sandbox.plan_motion(request["velocities"], self._policy)
                response = {"accepted": True}
            else:
                raise ValueError("Unsupported operation")
            encoded = json.dumps(response, allow_nan=False, separators=(",", ":")).encode("utf-8")
            if len(encoded) > MAX_MESSAGE_BYTES:
                raise ValueError("Response too large")
            return encoded
        except Exception:
            self._sandbox.stop()
            return b'{"error":"request rejected","stopped":true}'
