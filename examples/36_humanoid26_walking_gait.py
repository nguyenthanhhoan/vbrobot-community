"""36 · Full-size humanoid walking gait, 26 DOF (humanoid-26).

A periodic walking gait for a human-size humanoid: hip / knee / ankle pitch
drive each leg, hip and ankle roll shift the weight sideways, the arms swing
opposite to the same-side leg and the waist counter-rotates. Every 20 ms step
of all 26 joints passes the vbrobot-core Fleet gate before the Sandbox moves.

The example checks tracking, left/right half-period symmetry, swing-foot
clearance and step length from a sagittal leg model, and that the gait stays
under every joint's velocity limit.

Run:  python examples/36_humanoid26_walking_gait.py [--cycles N]
"""
import argparse
import math

from bridge import DT, Cell, check

PERIOD = 1.2                       # s per gait cycle = 60 control steps
W = 2 * math.pi / PERIOD
RAMP = 4.0                         # s, smooth start from the zero pose
THIGH, SHIN = 0.42, 0.40           # m, sagittal leg model


def ramp(t):
    return 1.0 if t >= RAMP else 0.5 - 0.5 * math.cos(math.pi * t / RAMP)


def gait(names):
    index = {n: i for i, n in enumerate(names)}

    def at(t):
        r, q = ramp(t), [0.0] * len(names)
        q[index["head_pitch"]] = -0.1 * r
        q[index["waist_yaw"]] = 0.1 * r * math.sin(W * t)
        q[index["waist_pitch"]] = 0.05 * r
        for side, off in (("left", 0.0), ("right", math.pi)):
            p = W * t + off
            q[index[f"{side}_hip_roll"]] = 0.05 * r * math.sin(p)
            q[index[f"{side}_hip_pitch"]] = r * (-0.12 - 0.3 * math.sin(p))
            q[index[f"{side}_knee"]] = r * (0.12 + 0.42 * max(0.0, math.sin(p + 1.3)))
            q[index[f"{side}_ankle_pitch"]] = r * (-0.05 + 0.2 * math.sin(p - 0.4))
            q[index[f"{side}_ankle_roll"]] = -0.05 * r * math.sin(p)
            q[index[f"{side}_shoulder_pitch"]] = 0.3 * r * math.sin(p + math.pi)
            q[index[f"{side}_shoulder_roll"]] = 0.12 * r
            q[index[f"{side}_elbow"]] = r * (0.45 + 0.15 * math.sin(p))
        return q
    return at, index


def ankle(q, index, side):
    """Ankle position (forward, up) relative to the hip in the sagittal plane."""
    thigh = -q[index[f"{side}_hip_pitch"]]
    shin = thigh - q[index[f"{side}_knee"]]
    return (THIGH * math.sin(thigh) + SHIN * math.sin(shin),
            -(THIGH * math.cos(thigh) + SHIN * math.cos(shin)))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cycles", type=int, default=6)
    args = parser.parse_args()

    cell = Cell("humanoid-26")
    cell.start()
    names = cell.joint_names()
    check(len(names) == 26, "26 joints registered in vbrobot-core")
    trajectory, index = gait(names)
    limits = {j.name: j.max_velocity for j in cell.profiles["robot"].joints}

    history = []
    ticks = round((RAMP + args.cycles * PERIOD) / DT)
    error = cell.follow("robot", trajectory, ticks,
                        on_tick=lambda c, tel: history.append(tel["robot"].positions))
    check(error < 1e-9, f"tracking error {error:.2e}")

    peak = {n: 0.0 for n in names}
    for a, b in zip(history, history[1:]):
        for n, x, y in zip(names, a, b):
            peak[n] = max(peak[n], abs(y - x) / DT)
    usage = max(peak[n] / limits[n] for n in names)
    check(usage <= 1.0 + 1e-9, "gait stays under every joint velocity limit")

    steady = history[round(RAMP / DT):]
    half = round(PERIOD / 2 / DT)
    for joint in ("hip_pitch", "knee", "ankle_pitch", "shoulder_pitch"):
        il, ir = index[f"left_{joint}"], index[f"right_{joint}"]
        gap = max(abs(steady[k][il] - steady[k + half][ir]) for k in range(len(steady) - half))
        check(gap < 1e-6, f"{joint}: the right side is the left side shifted by half a cycle")
    for q in steady:
        for side in ("left", "right"):
            # shoulder forward (+) exactly when the same-side thigh swings back (hip_pitch +)
            swing = q[index[f"{side}_shoulder_pitch"]] - q[index[f"{side}_hip_pitch"]]
            check(abs(swing - 0.12) < 1e-6, "arm swings opposite to the same-side leg")

    clearance = max(abs(ankle(q, index, "left")[1] - ankle(q, index, "right")[1]) for q in steady)
    stride = max(abs(ankle(q, index, "left")[0] - ankle(q, index, "right")[0]) for q in steady)
    check(clearance > 0.025, f"swing foot clears the ground ({clearance:.3f} m)")
    check(0.15 < stride < 0.6, f"plausible step length ({stride:.3f} m)")

    busiest = sorted(names, key=lambda n: -peak[n] / limits[n])[:3]
    cell.finish("36_humanoid26_walking_gait", joints=len(names), cycles=args.cycles,
                cadence_steps_per_min=round(2 * 60 / PERIOD), swing_clearance_m=round(clearance, 3),
                step_length_m=round(stride, 3), velocity_limit_usage=round(usage, 2),
                busiest_joints={n: round(peak[n] / limits[n], 2) for n in busiest})


if __name__ == "__main__":
    main()
