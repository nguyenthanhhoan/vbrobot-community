"""Real robot models bundled in ``models/`` (MuJoCo MJCF with meshes).

Each folder holds the robot maker's / MuJoCo Menagerie's files unchanged, their
LICENSE, and ``vbrobot.json``: which joints the controller drives (in order),
speeds, contact bodies, home pose and the sample controller that runs it.

    from real_models import load, names
    model = load("go2")                         # vbrobot.physics.ImportedModel
    sim = physics().PhysicsSim(model)

See models/README.md for sources and licenses.
"""
import json
from pathlib import Path

from physics_bridge import physics

MODELS = Path(__file__).resolve().parent.parent / "models"


def manifests():
    """name -> manifest dict (with its folder under ``dir``) for every bundled model."""
    out = {}
    for f in sorted(MODELS.glob("*/vbrobot.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        m["dir"] = f.parent
        out[m["name"]] = m
    return out


def names():
    return list(manifests())


def manifest(name):
    found = manifests()
    if name not in found:
        raise KeyError(f"unknown model {name!r}; bundled: {', '.join(found)}")
    return found[name]


def load(name, **overrides):
    """Import a bundled model; keyword arguments override the manifest (see import_model)."""
    m = manifest(name)
    args = {k: m[k] for k in ("joints", "effort", "velocity", "home", "contacts", "imu_body", "tool_body", "lock")
            if k in m}
    args.update(overrides)
    return physics().import_model(m["dir"] / m["file"], m["family"], name=m["name"], **args)
