"""Illustrative pure helper; lifecycle intentionally inactive while execution is disabled."""
from vbrobot_community.plugin import Plugin


def evaluate(tick, stopped):
    return {"tick": tick, "stopped": stopped, "physical_release_allowed": False}


class Example(Plugin):
    def on_tick(self, context):
        pass
