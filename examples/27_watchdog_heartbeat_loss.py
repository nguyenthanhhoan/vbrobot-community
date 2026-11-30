"""Watchdog: control-loop jitter, missed heartbeats and the core timeout.

Scenario: the controller runs over a link with variable latency. vbrobot-core
accepts a command only within ``timeout_ms`` (100 ms here) of the last
heartbeat. Small jitter is tolerated; a 120 ms stall latches STOP and the
robot can never move again in this session - the integrator must open a new
session after a review.
Run: python examples/27_watchdog_heartbeat_loss.py
"""
import random

from bridge import Cell, CellStopped, check

rng = random.Random(7)                       # reproducible jitter
cell = Cell("industrial-6", timeout_ms=100)
cell.start()
velocity = (0.2, -0.1, 0.1, 0.0, 0.0, 0.0)
latencies = []

# phase 1: jitter between 10 and 60 ms -> accepted
for _ in range(100):
    latency = rng.randint(10, 60)
    latencies.append(latency)
    cell.step(velocity, elapsed_ms=latency)
print(f"phase 1: {len(latencies)} commands, latency {min(latencies)}-{max(latencies)} ms, all accepted")

# phase 2: heartbeats lost (commands still arrive) -> watchdog expires after 100 ms
try:
    for i in range(10):
        cell.step(velocity, heartbeat=False)
    expired_after = None
except CellStopped as exc:
    expired_after = (i + 1) * 20
    print(f"phase 2: no heartbeat for {expired_after} ms -> {exc.reason}")
frozen = cell.positions()

# phase 3: the link recovers, but STOP is latched
try:
    cell.step(velocity)
    recovered = True
except CellStopped:
    recovered = False
print("phase 3: commands after STOP refused:", not recovered)

check(expired_after == 100, "watchdog expires exactly at the 100 ms timeout")
check(not recovered, "no automatic restart after a watchdog STOP")
check(cell.positions() == frozen, "robot did not move after the watchdog fired")
cell.finish("27_watchdog_heartbeat_loss", jitter_ms=[min(latencies), max(latencies)],
            watchdog_expired_after_ms=expired_after, stop_reason=cell.fleet.snapshot()["reason"])
