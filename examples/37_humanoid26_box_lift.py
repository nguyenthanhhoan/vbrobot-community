"""37 · Squat-lift a box and keep the centre of mass over the feet (humanoid-26).

A full-size humanoid squats, grips a 6 kg box with both hands, stands up,
turns at the waist, squats again to put the box on a shelf and returns to
stand. The squat keeps the feet flat (ankle = hip + knee pitch) and leans the
torso forward to balance the hips going back.

At every 20 ms step a sagittal mass model (torso, thighs, shins, arms, box)
checks that the centre of mass stays over the foot support (heel to toe), that
both arms move symmetrically and that the box is really lifted. All 26 joints
pass the vbrobot-core Fleet gate.

Run:  python examples/37_humanoid26_box_lift.py
"""
import math

from bridge import Cell, check

THIGH, SHIN, TORSO, UPPER, FORE = 0.42, 0.40, 0.50, 0.30, 0.28      # m
MASS = {"torso": 32.0, "thigh": 7.0, "shin": 3.5, "arm": 3.5, "box": 6.0}  # kg
HEEL, TOE = -0.06, 0.20             # foot support relative to the ankle (m)


def pose(names, **values):
    """Joint vector from symmetric values: hip_pitch=... sets left_ and right_."""
    out = [0.0] * len(names)
    for key, value in values.items():
        for name in (key, f"left_{key}", f"right_{key}"):
            if name in names:
                out[names.index(name)] = value
    return out


def flat_squat(depth, lean):
    """Feet flat: ankle_pitch = hip_pitch + knee (shin + foot stay level)."""
    hip, knee = -0.65 * depth, depth
    return dict(hip_pitch=hip, knee=knee, ankle_pitch=hip + knee, waist_pitch=lean)


def model(q, names, holding):
    """Sagittal centre of mass relative to the ankle, plus the hand height."""
    get = {n: v for n, v in zip(names, q)}
    thigh = -get["left_hip_pitch"]
    shin = thigh - get["left_knee"]
    knee = (-SHIN * math.sin(shin), SHIN * math.cos(shin))                    # ankle at (0, 0)
    hip = (knee[0] - THIGH * math.sin(thigh), knee[1] + THIGH * math.cos(thigh))
    lean, yaw = get["waist_pitch"], get["waist_yaw"]
    shoulder = (hip[0] + TORSO * math.sin(lean) * math.cos(yaw), hip[1] + TORSO * math.cos(lean))
    up = get["left_shoulder_pitch"] + lean
    fore = up + get["left_elbow"]                                          # flexion lifts the forearm
    elbow = (shoulder[0] + UPPER * math.sin(up) * math.cos(yaw), shoulder[1] - UPPER * math.cos(up))
    hand = (elbow[0] + FORE * math.sin(fore) * math.cos(yaw), elbow[1] - FORE * math.cos(fore))
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    parts = [(MASS["torso"], mid(hip, shoulder)), (2 * MASS["thigh"], mid(hip, knee)),
             (2 * MASS["shin"], mid(knee, (0.0, 0.0))), (2 * MASS["arm"], mid(shoulder, hand))]
    if holding:
        parts.append((MASS["box"], hand))
    total = sum(m for m, _ in parts)
    return sum(m * p[0] for m, p in parts) / total, hand


def main():
    cell = Cell("humanoid-26")
    cell.start()
    names = list(cell.joint_names())
    state = {"holding": False, "com": [], "hands": [], "asym": 0.0}

    def watch(c, tel):
        q = tel["robot"].positions
        com_x, hand = model(q, names, state["holding"])
        state["com"].append(com_x)
        if state["holding"]:
            state["hands"].append(hand[1])
        for joint in ("shoulder_pitch", "elbow", "hip_pitch", "knee", "ankle_pitch"):
            gap = abs(q[names.index(f"left_{joint}")] - q[names.index(f"right_{joint}")])
            state["asym"] = max(state["asym"], gap)
        check(HEEL <= com_x <= TOE, f"centre of mass {com_x:+.3f} m left the foot support")

    reach = dict(shoulder_pitch=-0.5, shoulder_roll=0.15, elbow=0.2)     # arms hang down to the box
    carry = dict(shoulder_pitch=0.3, shoulder_roll=0.15, elbow=1.4)      # box held at the chest
    shelf = dict(shoulder_pitch=0.2, shoulder_roll=0.15, elbow=0.6)
    plan = [
        ("squat and reach", pose(names, **flat_squat(1.7, 0.8), **reach), None),
        ("grip", pose(names, **flat_squat(1.7, 0.8), **dict(reach, elbow=0.35)), True),
        ("stand with box", pose(names, **flat_squat(0.15, 0.1), **carry), None),
        ("turn to shelf", pose(names, **flat_squat(0.15, 0.1), **carry, waist_yaw=1.2), None),
        ("lower to shelf", pose(names, **flat_squat(0.7, 0.4), **shelf, waist_yaw=1.2), None),
        ("release", pose(names, **flat_squat(0.7, 0.4), **dict(shelf, elbow=0.4), waist_yaw=1.2), False),
        ("stand", pose(names), None),
    ]
    log = []
    for label, target, grip in plan:
        ticks = cell.move_to(target, speed=0.6, on_tick=watch)
        if grip is not None:
            state["holding"] = grip
        log.append({"phase": label, "ticks": ticks})

    lift = max(state["hands"]) - min(state["hands"])
    check(lift > 0.25, f"box lifted ({lift:.2f} m)")
    check(state["asym"] < 1e-9, "both arms and legs move symmetrically")
    check(abs(cell.positions("robot")[names.index("waist_yaw")]) < 1e-9, "back to the start pose")
    cell.finish("37_humanoid26_box_lift", phases=log, box_kg=MASS["box"], lift_m=round(lift, 3),
                com_range_m=[round(min(state["com"]), 3), round(max(state["com"]), 3)],
                support_m=[HEEL, TOE])


if __name__ == "__main__":
    main()
