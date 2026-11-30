"""Industrial 6-axis: application safety zone plus the core limit gate.

Scenario: the cell has a keep-out zone (e.g. an operator table) expressed in
joint space. The application checks every planned move against the zone; as a
second layer, vbrobot-core rejects any command beyond the joint limits and
latches STOP - after that no further motion is accepted.
Run: python examples/04_industrial_safety_zone.py
"""
from bridge import Cell, CellStopped, check

# keep-out zone: joint 1 between 1.2 and 2.0 rad while joint 2 is below 0.3 rad
def in_keep_out(q):
    return 1.2 <= q[0] <= 2.0 and q[1] < 0.3


def plan_ok(start, goal, samples=50):
    return not any(in_keep_out([a + (b - a) * k / samples for a, b in zip(start, goal)])
                   for k in range(samples + 1))


cell = Cell("industrial-6")
cell.start()
requests = [(0.8, 0.0, 1.0, 0.0, 0.5, 0.0), (1.6, 0.0, 1.0, 0.0, 0.5, 0.0),
            (1.6, 0.6, 1.0, 0.0, 0.5, 0.0), (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)]
blocked = 0
for goal in requests:
    current = cell.positions()
    if not plan_ok(current, goal):
        # reroute: lift joint 2 first, then go to the goal
        lifted = (current[0], 0.6, *current[2:])
        if plan_ok(current, lifted) and plan_ok(lifted, goal):
            print("rerouted around keep-out zone ->", goal)
            cell.move_to(lifted)
            cell.move_to(goal)
        else:
            blocked += 1
            print("blocked by keep-out zone:", goal)
        continue
    cell.move_to(goal)
    print("moved to", goal)

# second layer: bypass the bridge clamp and send a command beyond joint 1 max (3.0 rad)
try:
    cell.move_to((2.9, 0, 0, 0, 0, 0))
    for _ in range(10):                                # 2.9 + 1.0 rad/s * 0.02 s per step
        cell.step([1.0, 0, 0, 0, 0, 0], clamp=False)  # crosses 3.0 -> rejected by the core
    stopped, reason = False, None
except CellStopped as exc:
    stopped, reason = True, exc.reason
    print("vbrobot-core rejected the command:", exc.reason)

check(blocked == 1, "one request is blocked by the application zone")
check(stopped, "core gate must latch STOP on a limit violation")
try:
    cell.step([0.1, 0, 0, 0, 0, 0])
    check(False, "motion after STOP must be impossible")
except CellStopped:
    pass
cell.finish("04_industrial_safety_zone", blocked_requests=blocked, core_stop_reason=reason)
