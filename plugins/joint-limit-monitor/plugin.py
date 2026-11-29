"""Illustrative pure helper; trusted local lifecycle example."""
from vbrobot_community.plugin import Plugin


def evaluate(positions, limits):
    return tuple(abs(p) >= 0.9 * limit for p, limit in zip(positions, limits))


class Example(Plugin):
    def on_tick(self, context):
        state = context.telemetry()
        self.alerts = evaluate(state['positions'], [3] * len(state['positions']))
