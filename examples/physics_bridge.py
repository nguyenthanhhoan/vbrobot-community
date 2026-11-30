"""Shared helpers for the physics, hardware-in-the-loop and 3D examples (39-49).

They use the compiled core's public ``vbrobot.physics`` module (vbrobot-core
>= 1.2.0) with MuJoCo (``pip install mujoco``):

* :func:`model` builds the physical model of a community robot profile;
* :func:`device` returns the command line of a HIL device that speaks the
  VBrobot HIL protocol: the C virtual MCU (``hil/``, built with CMake) when it
  is available, otherwise the Python SBC client ``hil/sbc/vbhil_client.py``
  running as a child process. A real ESP32 / STM32 / Arduino / RP2040 or a
  Raspberry Pi plugs into the same ``HilBridge`` through SerialTransport,
  UdpTransport or TcpTransport -- see ``hil/README.md``.
"""
import json
import os
import sys
from pathlib import Path

from bridge import FAMILY, check
from vbrobot_community.profiles import PROFILES

ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / "hil" / "sbc" / "vbhil_client.py"
_BUILT = [ROOT / "hil" / "build" / n for n in ("virtual_mcu", "virtual_mcu.exe", "Release/virtual_mcu.exe")]


def physics():
    """The core physics module; exits with a hint when MuJoCo or core 1.2 is missing."""
    try:
        import mujoco  # noqa: F401
    except ImportError:
        raise SystemExit("this example needs MuJoCo: pip install mujoco")
    try:
        from vbrobot import physics as core_physics
    except ImportError:
        raise SystemExit("this example needs vbrobot-core >= 1.2.0 (vbrobot.physics)")
    return core_physics


def joints(profile):
    return [dict(name=j.name, minimum=j.minimum, maximum=j.maximum, velocity=j.max_velocity)
            for j in PROFILES[profile].joints]


def model(profile):
    """Physical model (mass, geometry, friction, geared motors) of a community profile."""
    return physics().robot_model(FAMILY[profile], joints(profile), name=profile.replace("-", "_"))


def device(*fault_options, app=None):
    """argv and label of a HIL device process speaking the protocol on stdin/stdout.

    ``app`` picks a sample controller (sine, crawl, drive, sweep -- hil/c/vbhil_apps.h)."""
    exe = os.environ.get("VBHIL_VIRTUAL_MCU") or next((str(p) for p in _BUILT if p.is_file()), None)
    extra = ["--app", app] if app else []
    if exe:
        return [exe, *extra, *fault_options], "virtual MCU (C99 firmware code)"
    check(not fault_options, "fault options need the C virtual MCU")
    return [sys.executable, str(CLIENT), "--stdio", *extra], "Python SBC client"


def finish(example, sim, **metrics):
    """Print the JSON summary every example ends with."""
    summary = {"example": example, "simulated_s": round(sim.time, 3), "model": sim.robot.name,
               "mass_kg": round(sim.robot.mass, 2), "physical_release_allowed": False, **metrics}
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("RESULT: OK")
    return summary
