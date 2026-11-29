import unittest
from types import SimpleNamespace
from unittest.mock import patch
import subprocess

from vbrobot_community.linux_isolation import probe_command, probe_linux_isolation
from vbrobot_community.isolation import IsolationUnavailable, run_plugin


class LinuxIsolationTests(unittest.TestCase):
    def test_fixed_command(self):
        command = probe_command()
        self.assertIn("--unshare-all", command)
        self.assertIn("--clearenv", command)
        self.assertNotIn("--share-net", command)
        self.assertNotIn("/home", command)
        self.assertEqual(command[-1], "/usr/bin/true")

    @patch("vbrobot_community.linux_isolation.sys.platform", "darwin")
    def test_unsupported_platform(self):
        with self.assertRaises(IsolationUnavailable):
            probe_linux_isolation()

    @patch("vbrobot_community.linux_isolation.sys.platform", "linux")
    @patch("vbrobot_community.linux_isolation.os.geteuid", return_value=0, create=True)
    def test_root_rejected(self, uid):
        with self.assertRaises(IsolationUnavailable):
            probe_linux_isolation()

    @patch("vbrobot_community.linux_isolation.sys.platform", "linux")
    @patch("vbrobot_community.linux_isolation.os.geteuid", return_value=1000, create=True)
    @patch("pathlib.Path.stat", return_value=SimpleNamespace(st_mode=0o100755, st_uid=0))
    @patch("vbrobot_community.linux_isolation.subprocess.run")
    def test_probe_outcomes(self, run, info, uid):
        run.return_value = SimpleNamespace(returncode=1)
        with self.assertRaises(IsolationUnavailable):
            probe_linux_isolation()
        run.side_effect = subprocess.TimeoutExpired("probe", 5)
        with self.assertRaises(IsolationUnavailable):
            probe_linux_isolation()
        run.side_effect = None
        run.return_value = SimpleNamespace(returncode=0)
        probe_linux_isolation()
        with self.assertRaises(IsolationUnavailable):
            run_plugin("untrusted")
