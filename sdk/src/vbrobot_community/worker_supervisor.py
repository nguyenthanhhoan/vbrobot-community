"""Host-side supervision primitives for trusted transport integration.

No process launcher or untrusted plugin execution is exposed here.
"""
import os
import selectors
import struct
import time

from .worker_protocol import MAX_FRAME, WorkerLimits
from .isolation import HostProtocol
from .sandbox import Sandbox


class WorkerFailure(RuntimeError):
    """Worker transport failed or exceeded its deadline."""


class WorkerSupervisor:
    """Bounded, deadline-aware host reader for a dedicated nonblocking pipe."""

    def __init__(self, sandbox: Sandbox, protocol: HostProtocol,
                 limits: WorkerLimits = WorkerLimits()):
        if type(sandbox) is not Sandbox or type(protocol) is not HostProtocol:
            raise TypeError("Expected owner-controlled host")
        if protocol._sandbox is not sandbox or type(limits) is not WorkerLimits:
            raise ValueError("Inconsistent supervisor configuration")
        self._sandbox = sandbox
        self._protocol = protocol
        self._deadline = time.monotonic() + limits.wall_seconds
        self._failed = False

    def _read(self, fd, size):
        data = bytearray()
        with selectors.DefaultSelector() as selector:
            selector.register(fd, selectors.EVENT_READ)
            while len(data) < size:
                remaining = self._deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise WorkerFailure("Worker deadline exceeded")
                try:
                    chunk = os.read(fd, size - len(data))
                except BlockingIOError:
                    continue
                if not chunk:
                    raise WorkerFailure("Worker pipe closed")
                data.extend(chunk)
        return bytes(data)

    def receive(self, fd: int) -> bytes:
        """Receive one framed request and return the bounded host response.

        Caller owns the dedicated pipe and must terminate/reap the worker on
        failure. This method never launches a process or writes to a pipe.
        """
        if self._failed:
            raise WorkerFailure("Supervisor closed")
        try:
            if os.get_blocking(fd):
                raise WorkerFailure("Nonblocking pipe required")
            size = struct.unpack("!I", self._read(fd, 4))[0]
            if not 1 <= size <= MAX_FRAME:
                raise WorkerFailure("Invalid frame size")
            payload = self._read(fd, size)
            if time.monotonic() >= self._deadline:
                raise WorkerFailure("Worker deadline exceeded")
            response = self._protocol.handle(payload)
            if response == b'{"error":"request rejected","stopped":true}':
                raise WorkerFailure("Worker request rejected")
            if time.monotonic() >= self._deadline:
                raise WorkerFailure("Worker deadline exceeded")
            return response
        except Exception as exc:
            self._failed = True
            self._sandbox.stop()
            raise WorkerFailure("Worker exchange failed; STOP latched") from exc
