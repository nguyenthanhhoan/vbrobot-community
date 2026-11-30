"""Mobile base: PD line follower with an automatic gain sweep.

Scenario: a tape-guided AGV follows a curved line on the floor. A simulated
line sensor measures the lateral offset; a PD controller steers. Because the
simulator is deterministic, the example sweeps several (kp, kd) pairs, prints a
comparison table and keeps the gains with the lowest RMS cross-track error -
the same workflow you would use to tune a real follower before field tests.
Run: python examples/14_mobile_line_following.py
"""
import math

from bridge import DT, Cell, DiffDrive, check

SPEED, LENGTH = 0.12, 3.0
CANDIDATES = [(4.0, 0.0), (4.0, 1.5), (8.0, 0.5), (8.0, 1.5), (12.0, 1.5)]


def line_y(x):
    return 0.25 * math.sin(x / 0.6)


def line_sensor(base):
    """Signed lateral offset of the line in the robot frame (+ = line on the left)."""
    heading = math.atan(0.25 / 0.6 * math.cos(base.x / 0.6))
    return (line_y(base.x) - base.y) * math.cos(heading)


def run(kp, kd, finish=False):
    cell = Cell("mobile")
    cell.start()
    base = DiffDrive()
    base.y = 0.05                                    # start slightly off the line
    errors, previous = [], line_sensor(base)
    while base.x < LENGTH:
        error = line_sensor(base)
        w = kp * error + kd * (error - previous) / DT
        previous = error
        left, right = base.wheel_speeds(SPEED, w)
        scale = max(1.0, abs(left) / 1.95, abs(right) / 1.95)
        base.update(cell.step((left / scale, right / scale))["robot"])
        errors.append(error)
    steady = errors[len(errors) // 4:]               # ignore the initial capture
    rms = math.sqrt(sum(e * e for e in steady) / len(steady))
    peak = max(map(abs, steady))
    if finish:
        cell.finish("14_mobile_line_following", kp=kp, kd=kd, rms_error_m=round(rms, 4), max_error_m=round(peak, 4))
    else:
        cell.halt("sweep run finished")
    return rms, peak


results = []
print(" kp    kd   RMS mm   max mm")
for kp, kd in CANDIDATES:
    rms, peak = run(kp, kd)
    results.append((rms, kp, kd))
    print(f"{kp:4.1f} {kd:5.1f} {rms * 1000:8.1f} {peak * 1000:8.1f}")
best_rms, kp, kd = min(results)
print(f"best gains: kp={kp} kd={kd}")
check(best_rms < 0.02, "tuned follower stays within 20 mm RMS of the line")
check(best_rms < results[0][0], "tuning improves on the untuned P controller")
run(kp, kd, finish=True)
