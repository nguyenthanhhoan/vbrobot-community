"""39 · Physics: an industrial arm holds payloads -- torque = m * g * lever arm (industrial-6).

The core physics simulator (MuJoCo) models the 6-axis arm with link masses,
geometry, joint friction and geared motors (current limit, torque-speed curve).
The arm holds its tool out in front with 0, 3 and 6 kg payloads; the shoulder
torque the motor really delivers (estimated from motor current, as a drive
reports it) must grow by exactly the payload weight times its horizontal lever
arm. A 15 kg payload needs more torque than the motor can give: the shoulder
falls, the drive faults (overspeed or following error) and the safety STOP latches.

Run:  python examples/39_physics_arm_payload.py      (needs: pip install mujoco)
"""
from dataclasses import replace

from bridge import check
from physics_bridge import finish, model, physics

POSE = [0.0, -1.0, 0.0, 0.0, 0.0, 0.0]          # shoulder pitched forward, tool in front
G = 9.81


def with_payload(robot, kg):
    """The same arm with ``kg`` added at the tool flange."""
    bodies = tuple(replace(b, mass=b.mass + kg) if b.name == "flange" else b for b in robot.bodies)
    return replace(robot, bodies=bodies)


def hold(robot, kg, seconds=4.0):
    ph = physics()
    sim = ph.PhysicsSim(with_payload(robot, kg), noise=ph.SensorNoise.ideal(), seed=1)
    for _ in range(round(seconds / 0.002)):
        if sim.stopped:
            break
        sim.command("position", POSE)
        sim.step(0.002)
    return sim


def main():
    robot = model("industrial-6")
    rows = []
    base = None
    for kg in (0.0, 3.0, 6.0):
        sim = hold(robot, kg)
        check(not sim.stopped, f"{kg} kg payload held ({sim.reason})")
        shoulder = sim.sense()["effort"][1]
        lever = abs(sim.body_position("flange")[0] - sim.body_position("link_2")[0])
        error = abs(sim.true_state()["position"][1] - POSE[1])
        if base is None:
            base = shoulder
        expected = kg * G * lever
        measured = abs(shoulder - base)
        if kg:
            check(abs(measured - expected) <= 0.05 * expected, f"{kg} kg: shoulder torque rises by m*g*r "
                  f"({measured:.1f} vs {expected:.1f} N*m)")
        check(error < 0.005, f"{kg} kg: pose held within 5 mrad ({error * 1000:.2f})")
        rows.append({"payload_kg": kg, "shoulder_torque_nm": round(shoulder, 2), "lever_m": round(lever, 3),
                     "predicted_rise_nm": round(expected, 2), "motor_current_a": round(abs(sim.current[1]), 2)})

    peak = sim.motors[1].peak_torque
    overload = hold(robot, 15.0, seconds=3.0)
    need = abs(base) + 15.0 * G * rows[-1]["lever_m"]
    check(need > peak, "15 kg needs more than the shoulder motor's peak torque")
    check(overload.stopped and overload.reason in ("overspeed joint_2", "following error joint_2"),
          f"the overloaded shoulder gives way and the drive faults ({overload.reason})")
    check(abs(overload.applied[1]) <= peak + 1e-6, "motor torque never exceeds its peak")
    finish("39_physics_arm_payload", sim, payloads=rows, shoulder_peak_torque_nm=round(peak, 1),
           overload={"payload_kg": 15.0, "torque_needed_nm": round(need, 1), "stop_reason": overload.reason})


if __name__ == "__main__":
    main()
