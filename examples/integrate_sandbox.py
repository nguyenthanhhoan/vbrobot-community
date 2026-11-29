"""Embed the community simulator in your own Python application."""
from vbrobot_community.capabilities import Capability, CapabilityPolicy
from vbrobot_community.profiles import get_profile
from vbrobot_community.sandbox import Sandbox

profile = get_profile("linear-3")
policy = CapabilityPolicy(frozenset({Capability.READ_TELEMETRY, Capability.PLAN_MOTION}))
sim = Sandbox(profile.name)                      # 20 ms virtual tick

for _ in range(100):                             # 2 s of virtual time
    sim.plan_motion([0.2, 0.1, -0.05], policy)   # within max_velocity
    state = sim.tick()

print(state.clock.tick, [round(p, 3) for p in state.positions])
sim.stop()                                       # latched for this instance
try:
    sim.plan_motion([0.1, 0.0, 0.0], policy)
except PermissionError as exc:
    print("after STOP:", exc)
print("physical_release_allowed =", sim.physical_release_allowed)
