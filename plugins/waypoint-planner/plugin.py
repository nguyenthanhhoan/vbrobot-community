"""Illustrative pure helper; lifecycle intentionally inactive while execution is disabled."""
from vbrobot_community.plugin import Plugin


def evaluate(positions, targets, max_velocity):
    return tuple(max(-max_velocity, min(max_velocity, t - p))
                 for p, t in zip(positions, targets))


class Example(Plugin):
    def on_tick(self, context):
        pass
