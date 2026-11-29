"""Sweep all joints with a bounded sine velocity (simulation only)."""
import math

from vbrobot_community.plugin import Plugin

AMPLITUDE = 0.2   # rad/s or m/s; below the smallest profile max_velocity (0.25)
PERIOD = 25       # ticks per oscillation
STEP_S = 0.02     # SDK default tick (step_ns = 20 ms)


def sweep(tick, joint_count, amplitude=AMPLITUDE, period=PERIOD):
    """Pure helper: one velocity vector, phase-shifted per joint."""
    return tuple(amplitude * math.sin(2 * math.pi * (tick / period + i / joint_count))
                 for i in range(joint_count))


def keep_above_start(velocities, positions, step=STEP_S):
    """Never drive a joint below its zero start pose (some joints have minimum 0)."""
    return tuple(max(v, -0.999 * p / step) for v, p in zip(velocities, positions))


class SineSweep(Plugin):
    def setup(self, context):
        self.peak = 0.0

    def on_tick(self, context):
        state = context.telemetry()
        velocities = keep_above_start(sweep(state["tick"], len(state["positions"])),
                                      state["positions"])
        context.plan_motion(velocities)
        self.peak = max(self.peak, max(abs(p) for p in state["positions"]))
        context.ui_panel({"tick": state["tick"], "peak_position": round(self.peak, 4)})
