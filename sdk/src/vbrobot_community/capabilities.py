"""Public simulation capability declarations, not an OS security boundary."""
from dataclasses import dataclass
from enum import Enum


class Capability(str, Enum):
    READ_TELEMETRY = "read_telemetry"
    PLAN_MOTION = "plan_motion"
    UI_PANEL = "ui_panel"


@dataclass(frozen=True)
class CapabilityPolicy:
    """Explicit grants; no capability is granted by default."""

    grants: frozenset[Capability] = frozenset()

    def __post_init__(self):
        if any(not isinstance(item, Capability) for item in self.grants):
            raise ValueError("Unknown capability")
        object.__setattr__(self, "grants", frozenset(self.grants))

    def require(self, capability: Capability) -> None:
        """Reject undeclared or unknown capabilities."""
        if not isinstance(capability, Capability) or capability not in self.grants:
            raise PermissionError("Capability denied")
