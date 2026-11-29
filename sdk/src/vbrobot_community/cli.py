"""Community SDK command line interface."""
import argparse
import json
from pathlib import Path
from .plugin import Manifest
from .testing import validate_plugin, test_simulation
from .isolation import run_plugin, IsolationUnavailable
from .profiles import PROFILES


def main(argv=None):
    parser = argparse.ArgumentParser(prog="vbrobot-community")
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new-plugin")
    new.add_argument("name")
    new.add_argument("--directory", type=Path, default=Path("."))
    for name in ("validate", "run", "test"):
        command = commands.add_parser(name)
        command.add_argument("directory", type=Path)
        if name == "test":
            command.add_argument("--profile", choices=tuple(PROFILES), default="industrial-6")
    args = parser.parse_args(argv)
    try:
        if args.command == "new-plugin":
            data = dict(name=args.name, version="0.1.0", author="Community",
                        description="Simulation plugin", capabilities=[],
                        sdk_version="0.1.0", license="Apache-2.0")
            Manifest.from_dict(data)
            target = args.directory / args.name
            target.mkdir()
            (target / "manifest.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            (target / "plugin.py").write_text(
                "from vbrobot_community.plugin import Plugin\n\nclass Example(Plugin):\n    def on_tick(self, context):\n        pass\n", encoding="utf-8")
            print("Created:", target)
        elif args.command == "run":
            run_plugin(args.directory)
        else:
            manifest = validate_plugin(args.directory)
            print("Static validation passed:", manifest.name)
            if args.command == "test":
                test_simulation(args.profile)
                print("Host simulation checks passed; plugin execution NOT performed")
        return 0
    except IsolationUnavailable as exc:
        print("Execution denied:", exc)
        return 3
    except (ValueError, OSError, SyntaxError, RuntimeError, RecursionError) as exc:
        print("Check failed:", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
