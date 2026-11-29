import json
import tempfile
import unittest
from pathlib import Path

from vbrobot_community.capabilities import Capability, CapabilityPolicy
from vbrobot_community.plugin import Manifest, Plugin


def manifest():
    return dict(name="sample-plugin", version="1.0.0", author="Community",
                description="Simulation example", capabilities=["read_telemetry"],
                sdk_version="0.1.0", license="Apache-2.0")


class ContractTests(unittest.TestCase):
    def test_default_deny(self):
        for capability in Capability:
            with self.assertRaises(PermissionError):
                CapabilityPolicy().require(capability)

    def test_explicit_grant(self):
        policy = CapabilityPolicy(frozenset({Capability.READ_TELEMETRY}))
        policy.require(Capability.READ_TELEMETRY)
        for denied in (Capability.PLAN_MOTION, "read_telemetry", "hardware"):
            with self.assertRaises(PermissionError):
                policy.require(denied)

    def test_invalid_grant(self):
        with self.assertRaises(ValueError):
            CapabilityPolicy(frozenset({"read_telemetry"}))

    def test_valid_manifest(self):
        self.assertEqual(Manifest.from_dict(manifest()).capabilities,
                         frozenset({Capability.READ_TELEMETRY}))

    def test_invalid_manifest(self):
        for key, value in [
            ("name", "../escape"), ("version", "01.0.0"),
            ("sdk_version", "2.0.0"), ("author", ""),
            ("capabilities", ["hardware"]), ("capabilities", ["read_telemetry"] * 2),
            ("capabilities", "read_telemetry"), ("extra", True),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                Manifest.from_dict({**manifest(), key: value})

    def test_missing_field(self):
        data = manifest()
        del data["license"]
        with self.assertRaises(ValueError):
            Manifest.from_dict(data)

    def test_load_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(manifest()), encoding="utf-8")
            self.assertEqual(Manifest.load(path).name, "sample-plugin")
            path.write_text('{"name":"one","name":"two"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                Manifest.load(path)

    def test_oversized_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_bytes(b" " * 65537)
            with self.assertRaises(ValueError):
                Manifest.load(path)

    def test_lifecycle_contract(self):
        with self.assertRaises(TypeError):
            Plugin()

        class Example(Plugin):
            def on_tick(self, context):
                context.append("tick")

        events = []
        plugin = Example()
        plugin.setup(events)
        plugin.on_tick(events)
        plugin.teardown(events)
        self.assertEqual(events, ["tick"])


if __name__ == "__main__":
    unittest.main()
