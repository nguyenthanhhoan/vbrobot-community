"""Quadruped: power-on posture sequence (lie -> stand -> sit -> lie).

Scenario: the start-up and shut-down routine of a legged robot. All 12 joints
move together so the legs arrive at each posture at the same instant; the
sequence is data, so new postures are added without touching control code.
Run: python examples/17_quadruped_stand_sit.py
"""
from bridge import Cell, check

LEGS = ("fl", "fr", "rl", "rr")


def posture(front, rear):
    """front/rear: (hip, thigh, knee) applied to both legs of the pair."""
    return tuple(v for leg in LEGS for v in (front if leg[0] == "f" else rear))


LIE = posture((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
CROUCH = posture((0.0, 1.0, -1.4), (0.0, 1.0, -1.4))
STAND = posture((0.0, 0.6, -1.2), (0.0, 0.6, -1.2))
SIT = posture((0.0, 0.5, -1.0), (0.0, 1.4, -1.5))
SEQUENCE = [("crouch", CROUCH), ("stand", STAND), ("sit", SIT), ("stand", STAND), ("crouch", CROUCH), ("lie", LIE)]

cell = Cell("quadruped")
cell.start()
log = []
for name, pose in SEQUENCE:
    ticks = cell.move_to(pose, speed=0.8)
    cell.hold(15)
    error = max(abs(a - b) for a, b in zip(cell.positions(), pose))
    log.append({"posture": name, "seconds": round(ticks * 0.02, 2)})
    print(f"{name:7s} reached in {ticks * 0.02:.2f} s (error {error:.1e})")
    check(error < 1e-9, f"{name} reached")

cell.finish("17_quadruped_stand_sit", sequence=log, joints=len(cell.joint_names()))
