"""Humanoid: data-driven gesture library validated against the core registry.

Scenario: designers author gestures as JSON keyframes (joint name -> angle).
Before anything moves, every keyframe is validated against the joint limits of
the vbrobot-core ``Device`` from the registry; invalid gestures are rejected at
load time, valid ones are played in sequence.
Run: python examples/24_humanoid_gesture_library.py
"""
import json

from bridge import Cell, check

LIBRARY = json.loads("""{
  "nod":        [{"neck": 0.5}, {"neck": -0.3}, {"neck": 0.0}],
  "point_left": [{"left_shoulder": 1.5, "left_elbow": 0.2, "neck": 0.6}, {}],
  "arms_up":    [{"left_shoulder": 1.9, "right_shoulder": 1.9}, {}],
  "bow":        [{"left_hip": 0.9, "right_hip": 0.9, "neck": 0.4}, {}],
  "broken":     [{"left_elbow": -0.5}]
}""")
SHOW = ["nod", "point_left", "arms_up", "bow", "broken", "nod"]

cell = Cell("humanoid")
device = cell.registry.get("robot")                       # vbrobot-core Device
limits = {j.name: (j.minimum, j.maximum) for j in device.joints}


def compile_gesture(frames):
    poses = []
    for frame in frames:
        for name, value in frame.items():
            if name not in limits:
                raise ValueError(f"unknown joint {name}")
            low, high = limits[name]
            if not low <= value <= high:
                raise ValueError(f"{name}={value} outside [{low}, {high}]")
        poses.append(tuple(frame.get(name, 0.0) for name in limits))
    return poses


compiled, rejected = {}, {}
for name, frames in LIBRARY.items():
    try:
        compiled[name] = compile_gesture(frames)
    except ValueError as exc:
        rejected[name] = str(exc)
        print(f"rejected gesture '{name}': {exc}")

cell.start()
played = []
for name in SHOW:
    if name not in compiled:
        print(f"skip '{name}' (not in the validated library)")
        continue
    for pose in compiled[name]:
        cell.move_to(pose, speed=0.8)
        cell.hold(5)
    played.append(name)
    print(f"played '{name}' at t={cell.time_s:.2f}s")

check(list(rejected) == ["broken"], "only the invalid gesture is rejected")
check(played == ["nod", "point_left", "arms_up", "bow", "nod"], "valid gestures played in order")
cell.finish("24_humanoid_gesture_library", library=len(LIBRARY), rejected=rejected, played=played)
