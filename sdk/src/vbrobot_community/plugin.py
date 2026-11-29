"""Clean-room public plugin contract. Loading code is not performed here."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
import json
import re
from pathlib import Path
from .capabilities import Capability

_VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest key")
        result[key] = value
    return result


@dataclass(frozen=True)
class Manifest:
    name: str
    version: str
    author: str
    description: str
    capabilities: frozenset[Capability]
    sdk_version: str
    license: str

    @classmethod
    def from_dict(cls, data: dict) -> "Manifest":
        """Validate the exact public manifest schema without loading plugin code."""
        if not isinstance(data, dict) or set(data) != set(cls.__dataclass_fields__):
            raise ValueError("Invalid manifest fields")
        for key in set(data) - {"capabilities"}:
            value = data[key]
            if not isinstance(value, str) or not value.strip() or len(value) > 2048:
                raise ValueError(f"Invalid field: {key}")
        if len(data["name"]) > 64 or not _NAME.fullmatch(data["name"]):
            raise ValueError("Invalid plugin name")
        if not _VERSION.fullmatch(data["version"]):
            raise ValueError("Invalid plugin version")
        if data["sdk_version"] != "0.1.0":
            raise ValueError("Unsupported SDK version")
        raw = data["capabilities"]
        if not isinstance(raw, list) or any(not isinstance(x, str) for x in raw):
            raise ValueError("Invalid capability list")
        if len(raw) != len(set(raw)):
            raise ValueError("Duplicate capability")
        return cls(**{**data, "capabilities": frozenset(Capability(x) for x in raw)})

    @classmethod
    def load(cls, path: Path) -> "Manifest":
        """Read a bounded UTF-8 manifest from an owner-selected path."""
        with Path(path).open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("Manifest too large")
        return cls.from_dict(json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object))


class Plugin(ABC):
    """Lifecycle contract; context is supplied by a future isolated runner."""

    def setup(self, context) -> None:
        """Initialize plugin-local state."""

    @abstractmethod
    def on_tick(self, context) -> None:
        """Handle one simulation tick."""

    def teardown(self, context) -> None:
        """Release plugin-local resources."""
