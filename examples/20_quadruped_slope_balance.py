"""Quadruped: level the body on a slope with a virtual IMU and a P-controller.

Scenario: the robot stands on a ramp, so the body pitches. A virtual IMU
reports body pitch = ramp angle + the effect of front/rear leg extension; a
proportional controller adjusts front and rear thighs in opposite directions
until the body is level. A classic posture-control loop, fully simulated.
Run: python examples/20_quadruped_slope_balance.py --slope 0.12
"""
import argparse

from bridge import Cell, check

parser = argparse.ArgumentParser()
parser.add_argument("--slope", type=float, default=0.12, help="ramp pitch in rad (+ = nose up)")
args = parser.parse_args()

STAND = (0.0, 0.6, -1.2) * 4
GAIN, BODY_RATIO = 4.0, 0.5         # P gain; body pitch change per rad of thigh offset


def imu_pitch(q):
    front = (q[1] + q[4]) / 2 - 0.6         # front thigh offsets
    rear = (q[7] + q[10]) / 2 - 0.6         # rear thigh offsets
    return args.slope + BODY_RATIO * (front - rear)


cell = Cell("quadruped")
cell.start()
cell.move_to(STAND, speed=0.6)
history = []
for _ in range(250):
    q = cell.positions()
    pitch = imu_pitch(q)
    history.append(pitch)
    u = -GAIN * pitch                                # thigh rate command (rad/s)
    v = [0.0] * 12
    for i in (1, 4):
        v[i] = u                                     # front thighs
    for i in (7, 10):
        v[i] = -u                                    # rear thighs
    cell.step(v)

final = imu_pitch(cell.positions())
print(f"pitch: start {history[0]:+.3f} rad -> final {final:+.5f} rad after {len(history) * 0.02:.1f} s")
check(abs(final) < 1e-3, "body levelled within 1 mrad")
check(abs(final) < abs(history[0]), "controller reduces the pitch")
cell.finish("20_quadruped_slope_balance", slope_rad=args.slope, final_pitch_rad=round(final, 6),
            settle_time_s=round(next(i for i, p in enumerate(history) if abs(p) < 0.01) * 0.02, 2))
