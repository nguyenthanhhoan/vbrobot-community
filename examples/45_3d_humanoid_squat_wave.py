"""45 · 3D: a free-standing humanoid squats twice and waves (humanoid-26).

The 26-joint humanoid stands on its own feet -- no test stand -- in the 3D
physics world. Coordinated hip, knee and ankle position commands lower the
pelvis into two squats while the feet keep carrying the whole body weight;
then the right arm rises sideways, the elbow bends and the shoulder waves
while the head turns to look. The checks use only what a real robot senses:
foot contact forces and the IMU.

Run:   python examples/45_3d_humanoid_squat_wave.py              (needs: pip install mujoco)
Live:  mjpython examples/45_3d_humanoid_squat_wave.py --view     (macOS; python on Linux / Windows)
"""
import math

from bridge import check
from physics_bridge import finish, model, physics
from view3d import Show, options

DT, SECONDS, SQUAT = 0.002, 16.0, 0.5   # squat: hip / ankle pitch (rad); the knee bends twice as far
G = 9.81


def pose(names, t):
    q = dict.fromkeys(names, 0.0)
    sq = SQUAT * 0.5 * (1 - math.cos(2 * math.pi * (t - 1) / 4)) if 1 <= t <= 9 else 0.0   # two squats, 4 s each
    for side in ("left", "right"):
        q[f"{side}_hip_pitch"], q[f"{side}_knee"], q[f"{side}_ankle_pitch"] = -sq, 2 * sq, -sq
    up = min(1.0, max(0.0, (t - 9) / 1.5)) if t < 14 else max(0.0, 1 - (t - 14) / 1.5)
    q["right_shoulder_roll"], q["right_elbow"], q["head_yaw"] = -1.3 * up, 1.2 * up, -0.4 * up
    if 10.5 < t < 14:
        q["right_shoulder_yaw"] = 0.45 * math.sin(2 * math.pi * 0.8 * (t - 10.5))
    return [q[n] for n in names]


def main():
    args = options(__doc__)
    ph = physics()
    robot = model("humanoid-26")
    sim = ph.PhysicsSim(robot, seed=2)
    show = Show(sim, args, "45_3d_humanoid_squat_wave", view="iso")
    weight = robot.mass * G
    lowest, highest_hand, min_load, max_load, worst_tilt = 9.0, -9.0, 9e9, 0.0, 0.0
    for i in range(round(SECONDS / DT)):
        t = i * DT
        sim.command("position", pose(sim.names, t))
        check(sim.step(DT), f"t={t:.2f}s: no safety stop ({sim.reason})")
        if i % 25 == 0:
            s = sim.sense()
            if t > 0.8:
                load = sum(s["contact"]) / weight
                min_load, max_load = min(min_load, load), max(max_load, load)
                ax, ay, az = s["accel"]
                worst_tilt = max(worst_tilt, math.degrees(math.atan2(math.hypot(ax, ay), az)))
            lowest = min(lowest, sim.base_height())
            highest_hand = max(highest_hand, sim.body_position("right_hand")[2])
        if not show():
            break
    standing = sim.base_height()
    check(standing - lowest > 0.06, f"squats lower the pelvis ({standing - lowest:.3f} m)")
    check(min_load > 0.5 and max_load < 1.6,
          f"both feet stay loaded through the squats ({min_load:.0%}..{max_load:.0%} of the body weight)")
    check(worst_tilt < 12, f"the trunk stays upright ({worst_tilt:.1f} deg worst IMU tilt)")
    check(highest_hand > 1.15, f"the waving hand rises above the shoulder line ({highest_hand:.2f} m)")
    finish("45_3d_humanoid_squat_wave", sim, standing_height_m=round(standing, 3),
           squat_depth_m=round(standing - lowest, 3), foot_load_range=[round(min_load, 2), round(max_load, 2)],
           worst_tilt_deg=round(worst_tilt, 1), hand_height_m=round(highest_hand, 2), **show.close())


if __name__ == "__main__":
    main()
