"""Linux isolation prerequisite probe; does not execute community plugins.

A successful probe is not certification of an execution backend.
"""
import os
import stat
import subprocess
import sys
from pathlib import Path

from .isolation import IsolationUnavailable

BWRAP = Path("/usr/bin/bwrap")


def probe_command() -> tuple[str, ...]:
    """Construct a fixed, network-isolated smoke test with no host data mounts."""
    return (
        str(BWRAP), "--unshare-all", "--die-with-parent", "--new-session",
        "--cap-drop", "ALL", "--clearenv",
        "--ro-bind", "/usr", "/usr",
        "--symlink", "usr/bin", "/bin",
        "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64",
        "--tmpfs", "/tmp", "--chdir", "/tmp",
        "--", "/usr/bin/true",
    )


def probe_linux_isolation() -> None:
    """Check fixed prerequisites and fail closed on any probe failure.

    Supports merged-/usr Linux layouts only at this stage.
    No plugin code or user-selected executable is accepted.
    """
    if sys.platform != "linux" or os.geteuid() == 0:
        raise IsolationUnavailable("Requires unprivileged Linux")
    try:
        info = BWRAP.stat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
                or info.st_mode & (stat.S_ISUID | stat.S_ISGID | 0o022)):
            raise IsolationUnavailable("Untrusted bubblewrap installation")
        result = subprocess.run(
            probe_command(), stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={"PATH": "/usr/bin:/bin"}, cwd="/",
            close_fds=True, timeout=5, check=False,
        )
        if result.returncode != 0:
            raise IsolationUnavailable("Namespace probe failed")
    except (OSError, subprocess.SubprocessError) as exc:
        raise IsolationUnavailable("Namespace probe unavailable") from exc
