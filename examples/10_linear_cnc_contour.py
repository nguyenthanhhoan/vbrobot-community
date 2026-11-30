"""Linear 3-axis gantry: CNC circular interpolation and contour error.

Scenario: mill a circle (G02-style circular interpolation) at a programmed feed.
The bridge saturates each axis at its max velocity; when the feed is too high,
the actual path deviates - the example measures that contour error for two
feed rates, the way a machine builder validates a motion program.
Run: python examples/10_linear_cnc_contour.py
"""
import math

from bridge import Cell, check

RADIUS, DEPTH = 0.5, -0.1


def mill(feed):
    cell = Cell("linear-3")
    cell.start()
    cell.move_to((RADIUS, 0.0, 0.0))
    cell.move_to((RADIUS, 0.0, DEPTH), speed=0.4)          # plunge
    omega = feed / RADIUS
    period = 2 * math.pi / omega
    t0 = cell.time_s
    error = cell.follow("robot", lambda t: (RADIUS * math.cos(omega * (t - t0)),
                                            RADIUS * math.sin(omega * (t - t0)), DEPTH),
                        round(period / 0.02))
    cell.move_to((*cell.positions()[:2], 0.0))
    cell.move_to((0.0, 0.0, 0.0))
    cell.finish(f"10_linear_cnc_contour feed={feed}", contour_error_m=round(error, 6))
    return error


slow = mill(0.4)       # below the 0.5 m/s axis limit -> exact
fast = mill(0.7)       # above the axis limit -> axes saturate -> contour error
print(f"contour error: feed 0.4 m/s -> {slow:.2e} m, feed 0.7 m/s -> {fast:.3f} m")
check(slow < 1e-9, "feed within axis limits is tracked exactly")
check(fast > 1e-3, "feed above axis limits produces a measurable contour error")
print("RESULT: OK")
