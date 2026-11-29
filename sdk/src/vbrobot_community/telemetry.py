"""Immutable simulation snapshots and integer-tick virtual time."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class SimulationClock:
    tick: int = 0
    step_ns: int = 20_000_000

    def __post_init__(self):
        if type(self.tick) is not int or self.tick < 0:
            raise ValueError("Invalid tick")
        if type(self.step_ns) is not int or self.step_ns <= 0:
            raise ValueError("Invalid step")

    @property
    def time_ns(self) -> int:
        return self.tick * self.step_ns

    def advance(self) -> "SimulationClock":
        return SimulationClock(self.tick + 1, self.step_ns)


@dataclass(frozen=True)
class Telemetry:
    """Read-only value snapshot; contains no simulator or hardware handle."""
    profile: str
    clock: SimulationClock
    joint_names: tuple[str, ...]
    positions: tuple[float, ...]
    velocities: tuple[float, ...]
    stopped: bool = False

    def __post_init__(self):
        if not isinstance(self.profile, str) or not self.profile:
            raise ValueError("Invalid profile")
        if not isinstance(self.clock, SimulationClock) or type(self.stopped) is not bool:
            raise ValueError("Invalid telemetry metadata")
        names, positions, velocities = map(tuple, (
            self.joint_names, self.positions, self.velocities))
        if not names or any(not isinstance(n, str) or not n for n in names):
            raise ValueError("Invalid joint names")
        if len(set(names)) != len(names) or len(names) != len(positions) or len(names) != len(velocities):
            raise ValueError("Invalid telemetry dimensions")
        if any(type(v) not in (int, float) or not isfinite(v)
               for v in positions + velocities):
            raise ValueError("Invalid telemetry value")
        if self.stopped and any(velocities):
            raise ValueError("Stopped snapshot must have zero velocity")
        for key, value in (("joint_names", names), ("positions", positions),
                           ("velocities", velocities)):
            object.__setattr__(self, key, value)

    @property
    def physical_release_allowed(self) -> bool:
        """Community snapshots never authorize physical operation."""
        return False
