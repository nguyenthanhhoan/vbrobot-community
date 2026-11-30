"""Industrial 6-axis: camera inspection poses with simulated measurements.

Scenario: the arm carries a camera to a list of inspection poses, dwells to
"capture" a measurement (synthetic function of the pose) and flags parts
outside tolerance - the shape of a typical vision-inspection program.
Run: python examples/06_industrial_inspection_scan.py
"""
import math

from bridge import Cell, check

POSES = [(-0.6 + 0.3 * i, 0.1, 1.2, 0.0, 0.8 - 0.1 * i, 0.0) for i in range(5)]
NOMINAL_MM, TOLERANCE_MM = 25.0, 0.15


def measure(q):
    """Synthetic gauge reading: depends only on the pose, so it is reproducible."""
    return NOMINAL_MM + 0.2 * math.sin(3 * q[0]) * math.cos(q[4])


cell = Cell("industrial-6")
cell.start()
results = []
for index, pose in enumerate(POSES, 1):
    cell.move_to(pose, speed=0.7)
    cell.hold(5)                                   # 0.1 s settle before capture
    value = measure(cell.positions())
    verdict = "PASS" if abs(value - NOMINAL_MM) <= TOLERANCE_MM else "FAIL"
    results.append({"pose": index, "mm": round(value, 3), "verdict": verdict})
    print(f"pose {index}: {value:.3f} mm {verdict}")
cell.move_to((0,) * 6)

failed = [r["pose"] for r in results if r["verdict"] == "FAIL"]
check(len(results) == len(POSES), "every pose inspected")
check(failed == [r["pose"] for r in results if abs(r["mm"] - NOMINAL_MM) > TOLERANCE_MM], "verdicts consistent")
cell.finish("06_industrial_inspection_scan", inspected=len(results), failed_poses=failed,
            pass_rate=round(1 - len(failed) / len(results), 2))
