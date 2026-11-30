"""Registry: capability-based task assignment across five robot types.

Scenario: a fleet manager knows each robot only by its device descriptor. The
vbrobot-core ``Registry`` parses the descriptors strictly (bad ones are
refused) and ``candidates()`` returns robots offering the required
capabilities; each task then runs on the first matching robot.
Run: python examples/26_registry_task_assignment.py
"""
import json

from vbrobot import Registry, parse

from bridge import Cell, check, descriptor

ROBOTS = {
    "arm_1": ("industrial-6", ("pick_place", "welding")),
    "gantry_1": ("linear-3", ("pick_place", "dispensing")),
    "agv_1": ("mobile", ("transport",)),
    "dog_1": ("quadruped", ("inspection", "stairs")),
    "humanoid_1": ("humanoid", ("inspection", "reception")),
}
TASKS = [("weld bracket", ["welding"]), ("move tote", ["transport"]), ("check plant room", ["stairs", "inspection"]),
         ("greet visitor", ["reception"]), ("load tray", ["pick_place"]), ("paint car", ["painting"])]

registry = Registry([descriptor(p, rid, capabilities=caps) for rid, (p, caps) in ROBOTS.items()])

# strict parsing: a descriptor that is not simulation-only is refused
bad = json.loads(descriptor("mobile", "rogue"))
bad["simulation_only"] = False
try:
    parse(json.dumps(bad).encode())
    refused = False
except ValueError as exc:
    refused = True
    print("descriptor refused:", exc)

plan = {}
for task, required in TASKS:
    candidates = registry.candidates(required)
    plan[task] = candidates[0] if candidates else None
    print(f"{task:18s} needs {required} -> {candidates or 'no robot'}")

# run every assigned task briefly on its own robot (a short exercise move)
for task, rid in plan.items():
    if rid is None:
        continue
    device = registry.get(rid)
    cell = Cell({rid: ROBOTS[rid][0]})
    cell.start()
    target = tuple(0.3 * j.maximum for j in device.joints)
    cell.move_to(target)
    cell.move_to(tuple(0.0 for _ in device.joints))
    cell.halt("task done")
    print(f"  ran '{task}' on {rid} ({device.family}, {len(device.joints)} joints) in {cell.time_s:.2f}s")

check(refused, "non-simulation descriptors are refused")
check(plan["paint car"] is None, "no robot offers painting")
check(plan["check plant room"] == "dog_1", "only the quadruped offers stairs + inspection")
summary = Cell("mobile")
summary.start()
summary.finish("26_registry_task_assignment", assignments=plan)
