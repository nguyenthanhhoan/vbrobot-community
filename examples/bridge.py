"""Shared bridge used by the VBrobot integration examples (simulation only).

The examples combine the two SDK layers:

* ``vbrobot_community`` (open source, Apache-2.0): synthetic robot profiles, the
  ``Sandbox`` simulator and its integer-tick virtual clock.
* ``vbrobot`` (the compiled ``vbrobot-core`` wheel): the device ``Registry`` and
  the ``Fleet`` command gate with joint-limit checks, a heartbeat watchdog and a
  latched STOP.

Every control step follows the same path::

    your controller -> velocities -> bridge predicts next joint positions
        -> vbrobot-core Fleet.heartbeat + Fleet.submit (limits, watchdog)
        -> only if accepted: Sandbox.plan_motion + Sandbox.tick

Any rejection latches STOP in both layers and raises ``CellStopped``. Nothing
here talks to hardware: ``physical_release_allowed`` is always ``False``.
"""
import json
import math

from vbrobot import Registry, State
from vbrobot_community.capabilities import Capability, CapabilityPolicy
from vbrobot_community.profiles import get_profile
from vbrobot_community.sandbox import Sandbox

STEP_MS = 20                                    # one control step = 20 ms virtual time
STEP_NS = STEP_MS * 1_000_000
DT = STEP_NS / 1_000_000_000                    # same expression the Sandbox uses
FAMILY = {"industrial-6": "industrial", "linear-3": "linear", "mobile": "mobile",
          "quadruped": "quadruped", "humanoid": "humanoid",
          "humanoid-26": "humanoid", "humanoid-42": "humanoid"}
POLICY = CapabilityPolicy(frozenset({Capability.READ_TELEMETRY, Capability.PLAN_MOTION}))


class CellStopped(RuntimeError):
    """The cell latched STOP; ``reason`` comes from the vbrobot-core Fleet."""

    def __init__(self, reason):
        super().__init__(f"STOP latched: {reason}")
        self.reason = reason


def descriptor(profile, robot_id=None, *, capabilities=("simulate",), sensors=("position",),
               actuators=("servo",), timeout_ms=100):
    """Build a vbrobot-core device descriptor (JSON bytes) from a community profile."""
    prof = get_profile(profile)
    linear = profile == "linear-3"
    joints = [{"name": j.name, "kind": "prismatic" if linear else "revolute",
               "unit": "m" if linear else "rad", "min": j.minimum, "max": j.maximum,
               "velocity": j.max_velocity, "acceleration": 4 * j.max_velocity, "effort": 10.0}
              for j in prof.joints]
    return json.dumps({
        "schema": 1, "robot_id": robot_id or profile.replace("-", "_"), "family": FAMILY[profile],
        "simulation_only": True, "joints": joints, "capabilities": list(capabilities),
        "sensors": list(sensors), "actuators": list(actuators),
        "safety": {"timeout_ms": timeout_ms, "global_stop_required": True},
    }).encode()


class Cell:
    """One or more simulated robots behind a single vbrobot-core Fleet."""

    def __init__(self, robots, *, capabilities=None, timeout_ms=100):
        if isinstance(robots, str):
            robots = {"robot": robots}
        capabilities = capabilities or {}
        documents = [descriptor(p, rid, capabilities=capabilities.get(rid, ("simulate",)),
                                timeout_ms=timeout_ms) for rid, p in robots.items()]
        self.registry = Registry(documents)                 # vbrobot-core: strict parsing
        self.fleet = self.registry.mock_fleet()              # vbrobot-core: command gate
        self.profiles = {rid: get_profile(p) for rid, p in robots.items()}
        self.sims = {rid: Sandbox(p, step_ns=STEP_NS) for rid, p in robots.items()}
        self.now_ms = 0
        self.ticks = 0

    # ---------------------------------------------------------------- state
    @property
    def robot_ids(self):
        return tuple(self.sims)

    @property
    def time_s(self):
        return self.ticks * DT

    def positions(self, rid="robot"):
        return self.sims[rid].telemetry(POLICY).positions

    def joint_names(self, rid="robot"):
        return tuple(j.name for j in self.profiles[rid].joints)

    # -------------------------------------------------------------- control
    def start(self):
        if not self.fleet.start(self.now_ms, permit=True):
            raise CellStopped(self.fleet.snapshot()["reason"])

    def safe_velocity(self, rid, velocity):
        """Clamp to max velocity and stop exactly at joint limits (never beyond)."""
        out = []
        for v, p, j in zip(velocity, self.positions(rid), self.profiles[rid].joints):
            v = max(-j.max_velocity, min(j.max_velocity, float(v)))
            if p + v * DT > j.maximum:
                v = (j.maximum - p) / DT
                while p + v * DT > j.maximum:
                    v = math.nextafter(v, -math.inf)
            if p + v * DT < j.minimum:
                v = (j.minimum - p) / DT
                while p + v * DT < j.minimum:
                    v = math.nextafter(v, math.inf)
            out.append(v)
        return tuple(out)

    def step(self, velocities=None, *, heartbeat=True, clamp=True, elapsed_ms=STEP_MS):
        """Advance every robot by one step; returns {robot_id: Telemetry}."""
        if velocities is None:
            velocities = {}
        elif not isinstance(velocities, dict):
            (only,) = self.sims                              # single-robot shorthand
            velocities = {only: velocities}
        planned, commands = {}, {}
        for rid in self.sims:
            v = tuple(velocities.get(rid, (0.0,) * len(self.profiles[rid].joints)))
            v = self.safe_velocity(rid, v) if clamp else v
            planned[rid] = v
            commands[rid] = tuple(p + x * DT for p, x in zip(self.positions(rid), v))
        self.now_ms += elapsed_ms
        accepted = ((not heartbeat or self.fleet.heartbeat(self.now_ms, permit=True))
                    and self.fleet.submit(commands, self.now_ms, permit=True))
        if not accepted:
            self.halt()
            raise CellStopped(self.fleet.snapshot()["reason"])
        result = {}
        for rid, sim in self.sims.items():
            try:
                sim.plan_motion(planned[rid], POLICY)
            except (ValueError, PermissionError) as exc:
                self.fleet.stop("simulator rejected: " + str(exc))
                self.halt()
                raise CellStopped(self.fleet.snapshot()["reason"]) from None
            result[rid] = sim.tick()
        self.ticks += 1
        return result

    def halt(self, reason="operator"):
        """Latch STOP in vbrobot-core and in every simulator."""
        self.fleet.stop(reason)
        for sim in self.sims.values():
            sim.stop()

    # ---------------------------------------------------------- motion helpers
    def move_to(self, targets, *, speed=0.9, on_tick=None):
        """Coordinated straight-line joint move; all robots arrive together."""
        if not isinstance(targets, dict):
            (only,) = self.sims
            targets = {only: targets}
        ticks = 1
        for rid, target in targets.items():
            prof = self.profiles[rid]
            prof.validate_positions(tuple(float(x) for x in target))
            for p, q, j in zip(self.positions(rid), target, prof.joints):
                ticks = max(ticks, math.ceil(abs(q - p) / (speed * j.max_velocity * DT) - 1e-9))
        for k in range(ticks):
            remaining = (ticks - k) * DT
            tel = self.step({rid: [(q - p) / remaining for p, q in zip(self.positions(rid), t)]
                             for rid, t in targets.items()})
            if on_tick:
                on_tick(self, tel)
        return ticks

    def hold(self, ticks, on_tick=None):
        """Stay still while keeping the heartbeat alive."""
        for _ in range(ticks):
            tel = self.step()
            if on_tick:
                on_tick(self, tel)

    def follow(self, rid, trajectory, ticks, *, on_tick=None):
        """Track ``trajectory(t) -> joint vector``; returns the max tracking error."""
        worst = 0.0
        for _ in range(ticks):
            target = trajectory(self.time_s + DT)
            tel = self.step({rid: [(q - p) / DT for p, q in zip(self.positions(rid), target)]})
            worst = max(worst, max(abs(a - b) for a, b in zip(tel[rid].positions, target)))
            if on_tick:
                on_tick(self, tel)
        return worst

    # ---------------------------------------------------------------- report
    def finish(self, example, **metrics):
        """Latch STOP, verify the terminal invariants and print a JSON summary."""
        self.halt("example finished")
        if self.fleet.state is not State.STOPPED or self.fleet.start(self.now_ms, permit=True):
            raise SystemExit("terminal STOP invariant failed")
        for sim in self.sims.values():
            if sim.physical_release_allowed:
                raise SystemExit("physical release must never be allowed")
        summary = {"example": example, "ticks": self.ticks, "virtual_time_s": round(self.time_s, 3),
                   "fleet_state": self.fleet.state.value, "physical_release_allowed": False, **metrics}
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        print("RESULT: OK")
        return summary


class DiffDrive:
    """Differential-drive kinematics and wheel odometry for the ``mobile`` profile.

    The profile's joints are wheel angles (rad, limit +-100 rad, 2 rad/s), so with
    the default 0.1 m wheels the base drives at most 0.2 m/s.
    """

    def __init__(self, wheel_radius=0.1, track=0.4):
        self.r, self.b = wheel_radius, track
        self.x = self.y = self.yaw = 0.0
        self.distance = 0.0
        self._last = (0.0, 0.0)

    def wheel_speeds(self, v, w):
        """Body speed (m/s, rad/s) -> (left, right) wheel speeds in rad/s."""
        return ((v - w * self.b / 2) / self.r, (v + w * self.b / 2) / self.r)

    def update(self, telemetry):
        """Integrate odometry from the wheel angles of a telemetry snapshot."""
        left, right = telemetry.positions
        dl, dr = (left - self._last[0]) * self.r, (right - self._last[1]) * self.r
        self._last = (left, right)
        ds, dyaw = (dl + dr) / 2, (dr - dl) / self.b
        self.x += ds * math.cos(self.yaw + dyaw / 2)
        self.y += ds * math.sin(self.yaw + dyaw / 2)
        self.yaw = math.atan2(math.sin(self.yaw + dyaw), math.cos(self.yaw + dyaw))
        self.distance += abs(ds)
        return self.x, self.y, self.yaw


def check(condition, message):
    """Self-check used by every example so CI fails loudly on regressions."""
    if not condition:
        raise SystemExit("CHECK FAILED: " + message)


def rounded(values, digits=3):
    return [round(v, digits) for v in values]
