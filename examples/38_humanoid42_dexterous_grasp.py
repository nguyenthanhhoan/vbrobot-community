"""38 · Dexterous hands: a grasp library through SILSDK (humanoid-42).

A 42-DOF humanoid (3-DOF wrists, 6-DOF hands) works at a bench: it preshapes
and closes a power grasp on a bottle, pours by rolling the wrist, puts it back,
then demonstrates a precision pinch, a tripod grasp, pointing and a hook grasp
-- every motion as an admitted SILSDK command.

Before sending, the grasp planner checks each hand pose against the joint
limits that vbrobot-core's ``Registry`` holds for this robot, so an unsafe
"crush" grasp (fingers beyond their range) is refused locally and never
reaches the session. A hand-state classifier then confirms each grasp from the
finger joints the simulator reports.

Run:  python examples/38_humanoid42_dexterous_grasp.py
"""
from bridge import check
from sil_bridge import SILCell

FINGERS = ("index", "middle", "ring", "little")
GRASPS = {        # thumb_yaw, thumb_flex, index, middle, ring, little (rad)
    "open":    (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "preshape": (0.9, 0.3, 0.4, 0.4, 0.4, 0.4),
    "power":   (1.2, 1.2, 1.5, 1.5, 1.5, 1.5),
    "pinch":   (1.3, 0.9, 1.0, 0.2, 0.2, 0.2),
    "tripod":  (1.2, 0.9, 1.0, 1.0, 0.2, 0.2),
    "point":   (0.8, 1.3, 0.0, 1.6, 1.6, 1.6),
    "hook":    (0.0, 0.0, 1.2, 1.2, 1.2, 1.2),
    "crush":   (1.5, 1.6, 2.0, 2.0, 2.0, 2.0),     # beyond the finger range: must be refused
}
REACH = dict(shoulder_pitch=0.6, shoulder_roll=0.1, elbow=1.2, wrist_pitch=-0.2)


def classify(hand):
    """Name the grasp from six finger joints (thumb_yaw, thumb_flex, 4 fingers)."""
    thumb_yaw, thumb, *fingers = hand
    closed = [f > 0.8 for f in fingers]
    if all(f < 0.1 for f in hand):
        return "open"
    if thumb_yaw < 0.3 and all(closed):
        return "hook"
    if all(closed) and thumb > 0.8:
        return "power"
    if not closed[0] and all(closed[1:]):
        return "point"
    if closed[:2] == [True, True] and not any(closed[2:]):
        return "tripod"
    if closed[0] and not any(closed[1:]):
        return "pinch"
    return "other"


class Planner:
    def __init__(self, cell):
        self.cell = cell
        self.names = list(cell.cell.joint_names())
        device = cell.cell.registry.get("robot")             # limits held by vbrobot-core
        self.limits = {j.name: (j.minimum, j.maximum) for j in device.joints}
        self.q = [0.0] * len(self.names)
        self.refused = []

    def set(self, side, **values):
        for key, value in values.items():
            self.q[self.names.index(f"{side}_{key}")] = value

    def hand(self, side, grasp):
        thumb_yaw, thumb_flex, *fingers = GRASPS[grasp]
        values = dict(thumb_yaw=thumb_yaw, thumb_flex=thumb_flex, **dict(zip(FINGERS, fingers)))
        bad = [k for k, v in values.items()
               if not self.limits[f"{side}_{k}"][0] <= v <= self.limits[f"{side}_{k}"][1]]
        if bad:
            self.refused.append({"grasp": grasp, "side": side, "joints": bad})
            return False
        self.set(side, **values)
        return True

    def send(self, speed=0.8):
        outcome = self.cell.move_to(self.q, speed=speed)
        check(outcome == "DISPATCHED", f"command admitted ({outcome})")

    def observed(self, side):
        q = self.cell.cell.positions("robot")
        return classify([q[self.names.index(f"{side}_{k}")] for k in ("thumb_yaw", "thumb_flex", *FINGERS)])


def main():
    cell = SILCell("humanoid-42", source="example-38")
    cell.open()
    plan = Planner(cell)
    check(len(plan.names) == 42, "42 joints registered in vbrobot-core")
    results = []

    # Bottle: reach and preshape, close, pour, return, release.
    plan.set("right", **REACH)
    plan.hand("right", "preshape")
    plan.send()
    for step, wrist_roll in (("power", 0.0), ("pour", 1.4), ("return", 0.0)):
        plan.hand("right", "power")
        plan.set("right", wrist_roll=wrist_roll)
        plan.send(speed=0.5 if step == "pour" else 0.8)
        check(plan.observed("right") == "power", f"bottle held during {step}")
        results.append({"step": step, "right_hand": plan.observed("right"), "wrist_roll": wrist_roll})
    plan.hand("right", "open")
    plan.send()

    # Grasp library on the left hand, with the unsafe pose refused before sending.
    plan.set("left", **REACH)
    for grasp in ("pinch", "tripod", "crush", "point", "hook", "open"):
        if not plan.hand("left", grasp):
            continue
        plan.send()
        seen = plan.observed("left")
        check(seen == grasp, f"left hand shows {grasp} (classified {seen})")
        results.append({"step": grasp, "left_hand": seen})

    check([r["grasp"] for r in plan.refused] == ["crush"], "only the crush grasp is refused")
    check(cell.link.outcomes.get("DISPATCHED") == cell.link.sequence, "every command admitted")
    cell.finish("38_humanoid42_dexterous_grasp", joints=len(plan.names), grasps=results,
                refused_locally=plan.refused)


if __name__ == "__main__":
    main()
