"""Trusted developer worker, not a security boundary."""
import json
import random
import runpy
import sys
from pathlib import Path

# Explicitly load the installed SDK even with isolated interpreter mode.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbrobot_community.plugin import Plugin
from vbrobot_community.worker_protocol import encode_frame, read_frame


class Context:
    def __init__(self, grants, seed):
        self.grants = frozenset(grants)
        self.random = random.Random(seed)
        self.state = None
        self.requests = []

    def request(self, capability, operation, **fields):
        if capability not in self.grants:
            self.requests.append({"op": "denied"})
            raise PermissionError("Capability denied")
        if len(self.requests) >= 32:
            raise ValueError("Too many requests")
        self.requests.append(dict(op=operation, **fields))

    def telemetry(self):
        if "read_telemetry" not in self.grants:
            self.requests.append({"op": "denied"})
            raise PermissionError("Capability denied")
        return self.state

    def plan_motion(self, velocities):
        self.request("plan_motion", "plan_motion", velocities=list(velocities))

    def ui_panel(self, data):
        self.request("ui_panel", "ui_panel", data=data)


def main():
    output = sys.stdout.buffer
    sys.stdout = sys.stderr
    config = json.loads(read_frame(sys.stdin.buffer))
    context = Context(config["grants"], config["seed"])
    namespace = runpy.run_path(config["source"])
    classes = [v for v in namespace.values() if isinstance(v, type)
               and v is not Plugin and issubclass(v, Plugin)]
    if len(classes) != 1:
        raise ValueError("Expected exactly one plugin class")
    plugin = classes[0]()
    for phase in ("setup", *("on_tick" for _ in range(config["ticks"])), "teardown"):
        context.state = json.loads(read_frame(sys.stdin.buffer))
        context.requests = []
        getattr(plugin, phase)(context)
        output.write(encode_frame(json.dumps(context.requests, allow_nan=False).encode()))
        output.flush()


if __name__ == "__main__":
    main()
