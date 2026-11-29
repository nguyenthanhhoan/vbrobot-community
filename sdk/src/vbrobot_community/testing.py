"""Static checks and host-only simulation tests; never import plugin code."""
import ast
from pathlib import Path
from .plugin import Manifest
from .sandbox import Sandbox
from .capabilities import Capability, CapabilityPolicy

ALLOWED_IMPORTS = frozenset({"math", "dataclasses", "typing", "unittest",
                             "vbrobot_community.plugin"})
DENIED_NAMES = frozenset({"eval", "exec", "compile", "open", "__import__",
                          "getattr", "setattr", "delattr", "globals", "locals", "vars"})


def validate_plugin(directory: Path) -> Manifest:
    """Check manifest and Python syntax without executing any contributed code."""
    directory = Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Expected real plugin directory")
    manifest_path = directory / "manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Expected regular manifest")
    manifest = Manifest.load(manifest_path)
    if directory.name != manifest.name:
        raise ValueError("Directory must match manifest name")
    if not (directory / "plugin.py").is_file():
        raise ValueError("Missing plugin.py")
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise ValueError("Symlinks forbidden")
        if path.suffix != ".py" or not path.is_file():
            continue
        with path.open("rb") as stream:
            source = stream.read(65537)
        if len(source) > 65536:
            raise ValueError("Source too large")
        tree = ast.parse(source, filename=path.name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                if any(alias.name not in ALLOWED_IMPORTS for alias in node.names):
                    raise ValueError("Import not allowed")
            elif isinstance(node, ast.ImportFrom):
                if node.level or node.module not in ALLOWED_IMPORTS or any(a.name == "*" for a in node.names):
                    raise ValueError("Import not allowed")
            elif isinstance(node, ast.Name) and node.id in DENIED_NAMES:
                raise ValueError("Forbidden name")
            elif isinstance(node, ast.Attribute) and node.attr.startswith("_"):
                raise ValueError("Private attribute access")
    return manifest


def test_simulation(profile="industrial-6"):
    """Exercise only trusted host simulation, never contributed code."""
    sim = Sandbox(profile)
    policy = CapabilityPolicy(frozenset({Capability.READ_TELEMETRY, Capability.PLAN_MOTION}))
    initial = sim.telemetry(policy)
    sim.plan_motion([0.1] * len(initial.positions), policy)
    moved = sim.tick()
    sim.stop()
    final = sim.tick()
    if (moved.positions == initial.positions or not final.stopped
            or final.positions != moved.positions or final.physical_release_allowed):
        raise RuntimeError("Simulation invariant failed")
    try:
        sim.plan_motion([0] * len(initial.positions), policy)
    except PermissionError:
        return final
    raise RuntimeError("STOP invariant failed")
