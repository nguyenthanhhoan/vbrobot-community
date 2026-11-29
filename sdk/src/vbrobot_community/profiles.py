"""Synthetic simulation profiles; not physical robot specifications."""
from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType


@dataclass(frozen=True)
class JointLimit:
    name: str
    minimum: float
    maximum: float
    max_velocity: float

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("Invalid joint name")
        values = (self.minimum, self.maximum, self.max_velocity)
        if any(type(x) not in (int, float) or not isfinite(x) for x in values):
            raise ValueError("Non-finite or invalid joint limit")
        if not self.minimum < self.maximum or self.max_velocity <= 0:
            raise ValueError("Invalid joint range")
        if not self.minimum <= 0 <= self.maximum:
            raise ValueError("Synthetic joint must admit zero initial position")


@dataclass(frozen=True)
class RobotProfile:
    name: str
    joints: tuple[JointLimit, ...]

    def __post_init__(self):
        joints = tuple(self.joints)
        if not isinstance(self.name, str) or not self.name or not joints:
            raise ValueError("Invalid profile")
        if any(not isinstance(j, JointLimit) for j in joints):
            raise ValueError("Invalid joint")
        if len({j.name for j in joints}) != len(joints):
            raise ValueError("Duplicate joint")
        object.__setattr__(self, "joints", joints)

    def validate_positions(self, positions):
        """Return an immutable validated vector in profile order."""
        values = tuple(positions)
        if len(values) != len(self.joints):
            raise ValueError("Wrong vector length")
        for value, joint in zip(values, self.joints):
            if type(value) not in (int, float) or not isfinite(value):
                raise ValueError("Invalid position")
            if not joint.minimum <= value <= joint.maximum:
                raise ValueError("Position outside simulation limits")
        return values


PROFILES = MappingProxyType({
    "industrial-6": RobotProfile("industrial-6", tuple(
        JointLimit(f"joint_{i}", -3.0, 3.0, 1.0) for i in range(1, 7))),
    "linear-3": RobotProfile("linear-3", (
        JointLimit("x_axis", -1.0, 1.0, 0.5),
        JointLimit("y_axis", -1.0, 1.0, 0.5),
        JointLimit("z_axis", -0.5, 0.5, 0.25))),
    "mobile": RobotProfile("mobile", tuple(
        JointLimit(f"{side}_wheel", -100.0, 100.0, 2.0)
        for side in ("left", "right"))),
    "quadruped": RobotProfile("quadruped", tuple(
        JointLimit(f"{leg}_{axis}", -1.5, 1.5, 0.8)
        for leg in ("fl", "fr", "rl", "rr")
        for axis in ("hip", "thigh", "knee"))),
    "humanoid": RobotProfile("humanoid", (
        JointLimit("neck", -1.0, 1.0, 1.0),
        *(JointLimit(f"{side}_{part}", low, high, speed)
          for side in ("left", "right")
          for part, low, high, speed in (
              ("shoulder", -2.0, 2.0, 1.2), ("elbow", 0.0, 2.4, 1.2),
              ("hip", -1.2, 1.2, 1.0), ("knee", 0.0, 2.2, 1.0),
              ("ankle", -0.6, 0.6, 0.8))))),
})


def get_profile(name: str) -> RobotProfile:
    """Return a predefined synthetic profile or reject an unknown name."""
    try:
        return PROFILES[name]
    except KeyError:
        raise ValueError("Unknown simulation profile") from None
