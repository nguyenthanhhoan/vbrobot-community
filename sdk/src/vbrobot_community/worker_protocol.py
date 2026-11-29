"""Independent worker transport primitives; no plugin execution entry point."""
from dataclasses import dataclass
import struct

MAX_FRAME = 16384


@dataclass(frozen=True)
class WorkerLimits:
    """Conservative limits for a future Linux worker."""
    cpu_seconds: int = 2
    memory_bytes: int = 128 * 1024 * 1024
    wall_seconds: int = 5
    open_files: int = 16

    def __post_init__(self):
        for value, maximum in ((self.cpu_seconds, 10),
                               (self.memory_bytes, 256 * 1024 * 1024),
                               (self.wall_seconds, 30),
                               (self.open_files, 64)):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("Invalid worker limit")


def encode_frame(payload: bytes) -> bytes:
    """Encode a bounded length-prefixed message."""
    if type(payload) is not bytes or not 1 <= len(payload) <= MAX_FRAME:
        raise ValueError("Invalid frame payload")
    return struct.pack("!I", len(payload)) + payload


def _read_exact(stream, count):
    parts = bytearray()
    while len(parts) < count:
        chunk = stream.read(count - len(parts))
        if not chunk:
            raise EOFError("Incomplete worker frame")
        parts.extend(chunk)
    return bytes(parts)


def read_frame(stream) -> bytes:
    """Read one bounded frame; caller must enforce an external deadline."""
    size = struct.unpack("!I", _read_exact(stream, 4))[0]
    if not 1 <= size <= MAX_FRAME:
        raise ValueError("Invalid frame length")
    return _read_exact(stream, size)


def apply_worker_limits(limits: WorkerLimits) -> None:
    """Apply hard resource ceilings inside a disposable Linux worker only.

    This does not limit aggregate descendants or establish OS isolation.
    The launcher must independently enforce those requirements.
    """
    import sys
    if sys.platform != "linux" or type(limits) is not WorkerLimits:
        raise RuntimeError("Unsupported worker environment")
    import resource
    for key, ceiling in (
        (resource.RLIMIT_CORE, 0),
        (resource.RLIMIT_FSIZE, 0),
        (resource.RLIMIT_CPU, limits.cpu_seconds),
        (resource.RLIMIT_AS, limits.memory_bytes),
        (resource.RLIMIT_NOFILE, limits.open_files),
    ):
        soft, hard = resource.getrlimit(key)
        bound = min(v for v in (ceiling, soft, hard) if v != resource.RLIM_INFINITY)
        resource.setrlimit(key, (bound, bound))
