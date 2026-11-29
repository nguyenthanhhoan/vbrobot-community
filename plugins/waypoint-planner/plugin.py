"""Illustrative pure helper; trusted local lifecycle example."""
from vbrobot_community.plugin import Plugin


def evaluate(positions, targets, max_velocity):
    return tuple(max(-max_velocity, min(max_velocity, t - p))
                 for p, t in zip(positions, targets))


class Example(Plugin):
    def on_tick(self, context):
        state = context.telemetry()
        context.plan_motion(evaluate(state['positions'], [0.1] * len(state['positions']), 0.1))
