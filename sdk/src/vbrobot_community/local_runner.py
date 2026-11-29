"""Trusted local execution only; never a security sandbox."""
import json
import subprocess
import sys
import threading
import queue
import time
from pathlib import Path
from .testing import validate_plugin
from .sandbox import Sandbox
from .capabilities import Capability, CapabilityPolicy
from .isolation import HostProtocol, _unique, _reject_constant
from .worker_protocol import encode_frame, read_frame


def run_local(directory, profile="industrial-6", ticks=10, seed=0):
    if type(ticks) is not int or not 1 <= ticks <= 1000:
        raise ValueError("ticks must be 1..1000")
    manifest = validate_plugin(directory)
    sim = Sandbox(profile)
    policy = CapabilityPolicy(manifest.capabilities)
    read = CapabilityPolicy(frozenset({Capability.READ_TELEMETRY}))
    host = HostProtocol(sim, policy)
    errors = []
    panels = []
    completed = 0
    proc = None
    deadline = time.monotonic() + 10
    def exchange(data):
        result = queue.Queue(maxsize=1)
        def io():
            try:
                proc.stdin.write(encode_frame(json.dumps(data, allow_nan=False).encode()))
                proc.stdin.flush()
                result.put((True, json.loads(read_frame(proc.stdout), object_pairs_hook=_unique, parse_constant=_reject_constant)))
            except Exception:
                result.put((False, None))
        threading.Thread(target=io, daemon=True).start()
        try:
            ok, value = result.get(timeout=max(0, deadline-time.monotonic()))
        except queue.Empty:
            raise RuntimeError("Worker timeout") from None
        if not ok:
            raise RuntimeError("Worker IPC failure")
        return value
    try:
        proc = subprocess.Popen([sys.executable, "-I", str(Path(__file__).with_name("local_worker.py"))],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, close_fds=True)
        proc.stdin.write(encode_frame(json.dumps(dict(
            source=str((Path(directory)/"plugin.py").resolve()), ticks=ticks,
            seed=seed, grants=sorted(c.value for c in manifest.capabilities))).encode()))
        proc.stdin.flush()
        for phase in range(ticks+2):
            if phase == ticks+1:
                sim.stop()
            state = None
            if Capability.READ_TELEMETRY in manifest.capabilities:
                state = json.loads(host.handle(b'{"op":"telemetry"}'))
            requests = exchange(state)
            if type(requests) is not list or len(requests)>32:
                raise ValueError("Invalid worker requests")
            for request in requests:
                if type(request) is not dict:
                    raise ValueError("Invalid request")
                if request.get("op") == "ui_panel":
                    policy.require(Capability.UI_PANEL)
                    if set(request) != {"op","data"}:
                        raise ValueError("Invalid panel")
                    json.dumps(request["data"], allow_nan=False)
                    panels[:] = [request["data"]]
                else:
                    if request.get("op") != "plan_motion" or not 1 <= phase <= ticks:
                        raise ValueError("Operation not permitted in lifecycle phase")
                    response = json.loads(host.handle(json.dumps(request).encode()))
                    if "error" in response:
                        raise ValueError("Motion rejected")
            if 1 <= phase <= ticks:
                sim.tick()
                completed += 1
        if proc.wait(timeout=max(0,deadline-time.monotonic())) != 0:
            raise RuntimeError("Worker failed")
    except Exception as exc:
        errors.append(type(exc).__name__ + ": " + str(exc))
    finally:
        sim.stop()
        if proc is not None:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdin.close()
            proc.stdout.close()
    state = sim.telemetry(read)
    return dict(plugin=manifest.name, profile=profile, seed=seed, ticks=completed,
                violations=errors, stopped=state.stopped, physical_release_allowed=False,
                telemetry=dict(positions=state.positions, velocities=state.velocities,
                               time_ns=state.clock.time_ns), panels=panels,
                mode="trust-local", os_isolated=False)
