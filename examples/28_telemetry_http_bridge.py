"""Telemetry: publish simulated fleet state over HTTP, read it with vbrobot-core.

Scenario: a dashboard or MES needs live robot data. The cell publishes a fleet
snapshot at ``/api/v1/fleet`` on localhost (the schema read by
``vbrobot.telemetry.TelemetryClient`` and the ``vbrobot-telemetry`` CLI); the
client validates every response. After STOP the snapshot turns stale.
Run: python examples/28_telemetry_http_bridge.py
"""
import json
import math
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from vbrobot.telemetry import TelemetryClient

from bridge import POLICY, Cell, check

cell = Cell({"arm_1": "industrial-6", "agv_1": "mobile", "dog_1": "quadruped"})
lock = threading.Lock()


def snapshot():
    with lock:
        stopped = cell.fleet.state.value == "stopped"
        robots = []
        for rid, sim in cell.sims.items():
            tel = sim.telemetry(POLICY)
            robots.append({
                "robot_id": rid, "namespace": "/cell_a/" + rid, "robot_type": tel.profile,
                "driver": "vbrobot-community-sim", "health": "STALE" if stopped else "ONLINE",
                "joint_age_sec": 0.0, "joints": dict(zip(tel.joint_names, tel.positions)),
                "diagnostics": [{"name": "fleet", "level": 1 if stopped else 0,
                                 "message": cell.fleet.snapshot()["reason"] or "ok"}]})
        return {"schema_version": 1, "fresh": not stopped, "robots": robots}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/api/v1/fleet":
            self.send_error(404)
            return
        body = json.dumps(snapshot()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)          # localhost only, free port
threading.Thread(target=server.serve_forever, daemon=True).start()
client = TelemetryClient(f"http://127.0.0.1:{server.server_address[1]}", timeout=2.0)

cell.start()
readings = []
for k in range(5):
    with lock:
        for _ in range(25):                                        # 0.5 s of motion
            t = cell.time_s
            cell.step({"arm_1": [0.3 * math.cos(t)] + [0.0] * 5, "agv_1": (1.0, 1.0),
                       "dog_1": [0.0, 0.2, -0.2] * 4 if k < 3 else [0.0] * 12})
    snap = client.snapshot()                                       # validated by vbrobot-core
    agv = next(r for r in snap["robots"] if r["robot_id"] == "agv_1")
    readings.append(round(agv["joints"]["left_wheel"], 3))
    print(f"t={cell.time_s:.1f}s fresh={snap['fresh']} agv wheel={readings[-1]} rad")

cell.halt("shift ended")
final = client.snapshot()
server.shutdown()
print("after STOP:", {r["robot_id"]: r["health"] for r in final["robots"]}, "fresh =", final["fresh"])

check(readings == sorted(readings) and readings[-1] > readings[0], "AGV wheel angle increases")
check(not final["fresh"] and all(r["health"] == "STALE" for r in final["robots"]), "STOP marks data stale")
cell.finish("28_telemetry_http_bridge", polls=len(readings) + 1, robots=len(final["robots"]))
