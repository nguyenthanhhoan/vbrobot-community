"""Industrial 6-axis: teach points to JSON, then replay the program.

Scenario: an operator jogs the arm and stores named points (teach mode); the
program is saved as JSON and replayed later. Before replay, every point is
validated against the vbrobot-core device descriptor limits.
Run: python examples/03_industrial_teach_and_replay.py
"""
import json

from bridge import Cell, check, rounded

JOG = [("p1", {0: 0.5, 1: -0.3}), ("p2", {2: 0.8, 4: 0.4}), ("p3", {0: -0.7, 5: 1.0})]

# --- teach mode: jog joints with small constant velocities and record poses
teach = Cell("industrial-6")
teach.start()
program = []
for name, jogs in JOG:
    for joint, distance in jogs.items():
        velocity = [0.0] * 6
        velocity[joint] = 0.25 if distance > 0 else -0.25
        for _ in range(round(abs(distance) / (0.25 * 0.02))):
            teach.step(velocity)
    program.append({"name": name, "joints": rounded(teach.positions(), 4)})
    print("taught", name, program[-1]["joints"])
teach.finish("03_industrial_teach (teach phase)", points=len(program))
saved = json.dumps({"robot": "industrial-6", "points": program}, indent=2)

# --- replay mode: fresh cell, validate everything first, then run
replay = Cell("industrial-6")
device = replay.registry.get("robot")                 # vbrobot-core Device
loaded = json.loads(saved)
for point in loaded["points"]:
    for value, joint in zip(point["joints"], device.joints):
        check(joint.minimum <= value <= joint.maximum, f"{point['name']} within {joint.name} limits")
replay.start()
errors = []
for point in loaded["points"]:
    replay.move_to(point["joints"], speed=0.8)
    errors.append(max(abs(a - b) for a, b in zip(replay.positions(), point["joints"])))
replay.move_to([0.0] * 6)
check(max(errors) < 1e-9, "replay reaches every taught point")
replay.finish("03_industrial_teach_and_replay", points=len(program), max_point_error=max(errors))
