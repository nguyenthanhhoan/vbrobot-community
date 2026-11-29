"""Illustrative pure helper; trusted local lifecycle example."""
from vbrobot_community.plugin import Plugin


def evaluate(tick, stopped):
    return {"tick": tick, "stopped": stopped, "physical_release_allowed": False}


class Example(Plugin):
    def on_tick(self, context):
        state = context.telemetry()
        context.ui_panel(evaluate(state['tick'], state['stopped']))
