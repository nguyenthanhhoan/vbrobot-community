"""Owner-side synthetic simulator. Never expose this object to untrusted code."""
from math import isfinite
from threading import RLock

from .capabilities import Capability, CapabilityPolicy
from .profiles import get_profile
from .telemetry import SimulationClock, Telemetry


class Sandbox:
    """Discrete joint simulation with atomic commands and irreversible STOP.

    This is a simulation state machine, not an execution isolation boundary.
    A future isolated runner must mediate every plugin request.
    """

    def __init__(self, profile: str = "industrial-6", *, step_ns: int = 20_000_000):
        self._profile = get_profile(profile)
        if type(step_ns) is not int or not 1 <= step_ns <= 1_000_000_000:
            raise ValueError("Simulation step must be between 1 ns and 1 s")
        self._clock = SimulationClock(step_ns=step_ns)
        self._positions = (0.0,) * len(self._profile.joints)
        self._velocities = self._positions
        self._stopped = False
        self._lock = RLock()

    @property
    def physical_release_allowed(self) -> bool:
        return False

    def _snapshot(self) -> Telemetry:
        return Telemetry(self._profile.name, self._clock,
                         tuple(j.name for j in self._profile.joints),
                         self._positions, self._velocities, self._stopped)

    def telemetry(self, policy: CapabilityPolicy = CapabilityPolicy()) -> Telemetry:
        """Return a snapshot only with an owner-issued telemetry grant."""
        policy.require(Capability.READ_TELEMETRY)
        with self._lock:
            return self._snapshot()

    def plan_motion(self, velocities, policy: CapabilityPolicy = CapabilityPolicy()) -> None:
        """Set a velocity vector for the next tick, rejecting invalid requests."""
        policy.require(Capability.PLAN_MOTION)
        with self._lock:
            if self._stopped:
                raise PermissionError("STOP latched")
            if type(velocities) not in (list, tuple):
                raise ValueError("Expected velocity vector")
            values = tuple(velocities)
            if len(values) != len(self._profile.joints):
                raise ValueError("Wrong velocity vector length")
            for value, joint in zip(values, self._profile.joints):
                if type(value) not in (int, float) or abs(value) > joint.max_velocity or not isfinite(value):
                    raise ValueError("Invalid or excessive velocity")
            dt = self._clock.step_ns / 1_000_000_000
            self._profile.validate_positions(tuple(
                p + v * dt for p, v in zip(self._positions, values)))
            self._velocities = values

    def stop(self) -> None:
        """Latch STOP permanently for this simulation instance."""
        with self._lock:
            self._stopped = True
            self._velocities = (0.0,) * len(self._positions)

    def tick(self) -> Telemetry:
        """Advance owner-controlled virtual time by one step.

        Commands are one-shot. An idle or stopped tick cannot move the robot.
        Returned velocities describe the completed step.
        """
        with self._lock:
            if not self._stopped:
                dt = self._clock.step_ns / 1_000_000_000
                self._positions = self._profile.validate_positions(tuple(
                    p + v * dt for p, v in zip(self._positions, self._velocities)))
            self._clock = self._clock.advance()
            result = self._snapshot()
            self._velocities = (0.0,) * len(self._positions)
            return result
