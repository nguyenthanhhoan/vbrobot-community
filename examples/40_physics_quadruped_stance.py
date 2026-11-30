"""40 · Physics: a quadruped stands, crouches and feels its weight on four feet (quadruped).

The physics model gives the 12-joint quadruped a 12 kg trunk, leg links with
real masses and rubber feet with contact sensors. Standing up from straight
legs into a stance and then crouching lower, the four foot-contact forces must
add up to the robot's weight (m * g) at every height, split evenly left/right,
while the IMU accelerometer reads 1 g upward and the gyro reads ~0 at rest.
Crouching swings the feet forward under the trunk, so the load shifts from
the front to the rear legs -- the contact sensors show it.

Run:  python examples/40_physics_quadruped_stance.py      (needs: pip install mujoco)
"""
from bridge import check
from physics_bridge import finish, model, physics

G = 9.81
STANCES = [("stand", (0.0, -0.6, 1.2)), ("crouch", (0.0, -0.9, 1.45))]   # hip, thigh, knee


def main():
    ph = physics()
    robot = model("quadruped")
    sim = ph.PhysicsSim(robot, seed=4)
    weight = robot.mass * G
    rows, current = [], [0.0] * 12
    for label, (hip, thigh, knee) in STANCES:
        target = [hip, thigh, knee] * 4
        start = list(current)
        for i in range(1500):                                  # 3 s smooth transition, then settle
            a = min(1.0, i / 1000)
            s = a * a * (3 - 2 * a)
            current = [p + s * (t - p) for p, t in zip(start, target)]
            sim.command("position", current)
            check(sim.step(0.002), f"{label}: no safety stop ({sim.reason})")
        sense = sim.sense()
        feet = dict(zip(sense["contact_names"], sense["contact"]))
        total = sum(feet.values())
        left = feet["fl_foot"] + feet["rl_foot"]
        right = feet["fr_foot"] + feet["rr_foot"]
        check(abs(total - weight) <= 0.04 * weight, f"{label}: feet carry the weight ({total:.1f} of {weight:.1f} N)")
        check(abs(left - right) <= 0.04 * weight, f"{label}: load is split left/right ({left:.1f} / {right:.1f} N)")
        check(abs(sense["accel"][2] - G) < 0.3, f"{label}: IMU reads 1 g ({sense['accel'][2]:.2f})")
        check(max(abs(g) for g in sense["gyro"]) < 0.05, f"{label}: IMU at rest")
        rows.append({"stance": label, "base_height_m": round(sim.base_height(), 3),
                     "foot_forces_n": {k: round(v, 1) for k, v in feet.items()},
                     "total_n": round(total, 1), "front_share": round((feet["fl_foot"] + feet["fr_foot"]) / total, 3),
                     "knee_torque_nm": round(sense["effort"][2], 2)})
    check(rows[1]["base_height_m"] < rows[0]["base_height_m"] - 0.03, "crouching lowers the trunk")
    shift = rows[0]["front_share"] - rows[1]["front_share"]
    check(shift > 0.05, f"crouching swings the feet forward under the trunk, moving load to the rear legs ({shift:.3f})")
    finish("40_physics_quadruped_stance", sim, weight_n=round(weight, 1), stances=rows,
           max_contact_force_n=round(sim.max_contact_force, 1))


if __name__ == "__main__":
    main()
