"""Shared helpers for the secure-link examples (56-59).

They use the compiled core's public ``vbrobot.securelink`` module (vbrobot-core
>= 1.4.0, which installs ``cryptography``):

* identity ledger -- a simple hash chain of robots, control centres and robot
  parts, signed by k-of-n authorities; every id is the hash of a public key;
* secure sessions -- robot <-> robot and robot <-> centre, signed X25519
  handshake checked against the ledger, then ChaCha20-Poly1305 frames;
* part bus -- the parts of one robot, keyed BLAKE2s tags and counters,
  microseconds per frame for control loops.

Keys are kept in memory here; on real robots they belong in a secure element,
TPM or protected flash. Nothing here talks to hardware.
"""
import json
import sys

from bridge import check
from vbrobot_community.profiles import PROFILES


def securelink():
    """The core secure-link module; exits with a hint when core 1.4 is missing."""
    try:
        from vbrobot import securelink as sl
    except ImportError as e:
        raise SystemExit("These examples need vbrobot-core >= 1.4.0 (vbrobot.securelink) -- see examples/README.md"
                         f" ({e})")
    return sl


def network(sl, *, authorities=3, quorum=2, name="vbgroup-demo"):
    """A network with ``authorities`` signers of which ``quorum`` must sign each block."""
    auths = [sl.Authority(sl.generate_key()) for _ in range(authorities)]
    return auths, sl.TrustLedger.create(name, auths, quorum=quorum)


def enroll_robot(sl, ledger, auths, profile, *, extra_parts=(), hardware=None):
    """Enroll a robot of a community profile: one part per joint (its drive board) plus ``extra_parts``.

    Returns (robot id, identity key, bus master key, parts, part keys)."""
    key, master = sl.generate_key(), sl.master_key()
    rid = sl.node_id(sl.public_key(key))
    names = [j.name for j in PROFILES[profile].joints] + list(extra_parts)
    parts, keys = sl.enroll_parts(rid, master, names, hardware)
    ledger.enroll(sl.public_key(key), sl.ROBOT, auths, parts=parts, info={"profile": profile})
    return rid, key, master, parts, keys


def refused(fn, *args):
    """Run an action an attacker would try; returns the reason it was refused (or fails the example)."""
    sl = securelink()
    try:
        fn(*args)
    except sl.SecurityError as e:
        return str(e)
    raise SystemExit("CHECK FAILED: an attack was accepted: " + getattr(fn, "__name__", repr(fn)))


def finish(example, **metrics):
    """Print the JSON summary every example ends with."""
    summary = {"example": example, "physical_release_allowed": False, **metrics}
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("RESULT: OK")
    return summary


def say(text):
    print(text, file=sys.stderr)


__all__ = ["securelink", "network", "enroll_robot", "refused", "finish", "say", "check"]
