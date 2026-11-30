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


_HEAD_WAIST = (
    ("head_yaw", -1.2, 1.2, 1.5), ("head_pitch", -0.6, 0.6, 1.5),
    ("waist_yaw", -1.5, 1.5, 1.0), ("waist_pitch", -0.5, 0.8, 0.8))
_ARM = (
    ("shoulder_pitch", -2.8, 2.8, 2.0), ("shoulder_roll", -1.5, 1.5, 2.0),
    ("shoulder_yaw", -2.0, 2.0, 2.0), ("elbow", 0.0, 2.6, 2.0), ("wrist_yaw", -1.6, 1.6, 2.5))
_WRIST = (("wrist_pitch", -1.0, 1.0, 2.5), ("wrist_roll", -1.5, 1.5, 2.5))
_LEG = (
    ("hip_yaw", -0.8, 0.8, 1.5), ("hip_roll", -0.5, 0.5, 1.5), ("hip_pitch", -2.0, 1.2, 2.0),
    ("knee", 0.0, 2.4, 2.5), ("ankle_pitch", -0.8, 0.6, 2.0), ("ankle_roll", -0.4, 0.4, 1.5))
_HAND = (
    ("thumb_yaw", 0.0, 1.5, 3.0), ("thumb_flex", 0.0, 1.6, 3.0), ("index", 0.0, 1.7, 3.0),
    ("middle", 0.0, 1.7, 3.0), ("ring", 0.0, 1.7, 3.0), ("little", 0.0, 1.7, 3.0))


def _full_humanoid(name, *, dexterous):
    """Generic full-size humanoid layout (synthetic, not any vendor's robot)."""
    arm = _ARM + _WRIST if dexterous else _ARM
    groups = [_HEAD_WAIST]
    groups += [tuple((f"{side}_{j}", *rest) for j, *rest in arm) for side in ("left", "right")]
    groups += [tuple((f"{side}_{j}", *rest) for j, *rest in _LEG) for side in ("left", "right")]
    if dexterous:
        groups += [tuple((f"{side}_{j}", *rest) for j, *rest in _HAND) for side in ("left", "right")]
    return RobotProfile(name, tuple(JointLimit(*j) for group in groups for j in group))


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
    "humanoid-26": _full_humanoid("humanoid-26", dexterous=False),
    "humanoid-42": _full_humanoid("humanoid-42", dexterous=True),
})


def get_profile(name: str) -> RobotProfile:
    """Return a predefined synthetic profile or reject an unknown name."""
    try:
        return PROFILES[name]
    except KeyError:
        raise ValueError("Unknown simulation profile") from None
