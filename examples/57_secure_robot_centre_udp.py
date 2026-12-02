"""57 · Secure link: control centre and robots over UDP, with an attacker on the network (multi).

A control centre and three robots (quadruped, mobile base, arm) talk over real
UDP sockets through a network relay that an attacker controls: it records every
packet and can replay, modify, redirect or inject them. Each robot opens a
secure session with the centre -- a signed X25519 handshake checked against its
own copy of the identity ledger, then ChaCha20-Poly1305 frames numbered against
replay -- and two robots also open a direct robot-to-robot session.

The centre sends commands and ledger updates, the robots answer with telemetry.
Every attack is refused: a replayed or modified command, a frame redirected to
another robot, a man-in-the-middle key swap, a rogue robot posing as the centre,
and a burst of forged frames (the session closes and raises a tamper alarm).
When the centre revokes the compromised arm, the revocation reaches the other
robots inside their secure sessions and the arm can no longer connect.

Run:    python examples/57_secure_robot_centre_udp.py          (needs vbrobot-core >= 1.4.0)
"""
import json
import socket
import time

from secure_bridge import check, enroll_robot, finish, network, refused, securelink


class Relay:
    """The network: nodes send (destination, packet); the attacker sees and controls everything."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(1.0)
        self.addr = self.sock.getsockname()
        self.nodes = {}
        self.captured = []

    def attach(self, name):
        node = Node(name, self)
        self.nodes[name] = node.sock.getsockname()
        return node

    def pump(self, tamper=None):
        """Forward one packet (optionally changed by the attacker)."""
        raw, src = self.sock.recvfrom(65536)
        sender = next(n for n, a in self.nodes.items() if a == src)
        dest, packet = raw[:16].rstrip(b"\0").decode(), raw[16:]
        self.captured.append((sender, dest, packet))
        if tamper:
            dest, packet = tamper(dest, packet)
        self.inject(sender, dest, packet)

    def inject(self, sender, dest, packet):
        self.sock.sendto(sender.encode().ljust(16, b"\0") + packet, self.nodes[dest])


class Node:
    def __init__(self, name, relay):
        self.name, self.relay = name, relay
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(1.0)

    def send(self, dest, packet):
        self.sock.sendto(dest.encode().ljust(16, b"\0") + packet, self.relay.addr)
        self.relay.pump()

    def recv(self):
        raw, _ = self.sock.recvfrom(65536)
        return raw[:16].rstrip(b"\0").decode(), raw[16:]


def handshake(a, a_ep, a_name, b, b_ep, b_name, peer_id):
    """Run the 3-message handshake over the relay; returns (channel at a, channel at b)."""
    hs = a_ep.connect(peer_id)
    a.send(b_name, hs.message)
    _, hello = b.recv()
    hb = b_ep.accept(hello)
    b.send(a_name, hb.message)
    _, reply = a.recv()
    a.send(b_name, hs.receive(reply))
    _, fin = b.recv()
    hb.receive(fin)
    return hs.channel, hb.channel


def main():
    sl = securelink()
    auths, ledger = network(sl, authorities=2, quorum=1)
    ckey = sl.generate_key()
    centre_id = ledger.enroll(sl.public_key(ckey), sl.CENTER, auths[:1])
    robots = {}
    for name, profile in (("quad", "quadruped"), ("base", "mobile"), ("arm", "industrial-6")):
        rid, key, *_ = enroll_robot(sl, ledger, auths[:1], profile)
        robots[name] = dict(id=rid, key=key)
    genesis, text = ledger.genesis_hash, ledger.to_json()

    alarms = []
    relay = Relay()
    centre = relay.attach("centre")
    c_ep = sl.SecureEndpoint(ledger, centre_id, ckey, on_tamper=lambda peer, why: alarms.append((peer, why)))
    for name, r in robots.items():
        r["node"] = relay.attach(name)
        r["ledger"] = sl.TrustLedger.from_json(text, genesis)     # each robot keeps its own copy
        r["ep"] = sl.SecureEndpoint(r["ledger"], r["id"], r["key"])
        t0 = time.perf_counter()
        r["chan"], r["c_chan"] = handshake(r["node"], r["ep"], name, centre, c_ep, "centre", centre_id)
        r["handshake_ms"] = (time.perf_counter() - t0) * 1000

    # ---- normal traffic: commands down, telemetry up -------------------------------------
    rtts = []
    for step in range(50):
        for name, r in robots.items():
            t0 = time.perf_counter()
            cmd = json.dumps({"step": step, "goal": [round(0.1 * step, 2), 0.0]}).encode()
            centre.send(name, r["c_chan"].seal(cmd, b"cmd"))
            _, pkt = r["node"].recv()
            got = json.loads(r["chan"].open(pkt, b"cmd"))
            r["node"].send("centre", r["chan"].seal(json.dumps({"ack": got["step"], "battery": 0.9}).encode(), b"tlm"))
            _, pkt = centre.recv()
            check(json.loads(r["c_chan"].open(pkt, b"tlm"))["ack"] == step, "telemetry acknowledges the command")
            rtts.append((time.perf_counter() - t0) * 1000)

    # robot <-> robot: the quadruped asks the mobile base to clear the corridor
    quad, base, arm = robots["quad"], robots["base"], robots["arm"]
    q2b, b2q = handshake(quad["node"], quad["ep"], "quad", base["node"], base["ep"], "base", base["id"])
    quad["node"].send("base", q2b.seal(b"clear corridor B2"))
    _, pkt = base["node"].recv()
    check(b2q.open(pkt) == b"clear corridor B2", "robot-to-robot message arrives")

    # ---- attacks --------------------------------------------------------------------------
    attacks = {}
    last_cmd = next(p for s, d, p in reversed(relay.captured) if s == "centre" and d == "quad")
    relay.inject("centre", "quad", last_cmd)                                  # replay
    attacks["replayed_command"] = refused(quad["chan"].open, quad["node"].recv()[1], b"cmd")
    frame = bytearray(quad["c_chan"].seal(b'{"goal":[0.5,0.0]}', b"cmd"))
    frame[30] ^= 0x01                                                         # change one bit
    relay.inject("centre", "quad", bytes(frame))
    attacks["modified_command"] = refused(quad["chan"].open, quad["node"].recv()[1], b"cmd")
    relay.inject("centre", "base", quad["c_chan"].seal(b"stop", b"cmd"))     # redirect to another robot
    attacks["redirected_frame"] = refused(base["chan"].open, base["node"].recv()[1], b"cmd")

    # man in the middle swaps the centre's ephemeral key during a new handshake
    hs = quad["ep"].connect(centre_id)
    quad["node"].send("centre", hs.message)
    _, hello = centre.recv()
    hc = c_ep.accept(hello)
    reply = bytearray(hc.message)
    reply[4:36] = bytes(range(32))
    attacks["mitm_key_swap"] = refused(hs.receive, bytes(reply))

    # the arm is compromised: it poses as the centre towards the mobile base
    rogue = sl.SecureEndpoint(arm["ledger"], arm["id"], arm["key"])
    hello = bytearray(rogue.connect(base["id"]).message)
    fake_hello = bytes(hello[:52]) + bytes([len(centre_id)]) + centre_id.encode() + \
        bytes([len(base["id"])]) + base["id"].encode()
    hb = base["ep"].accept(fake_hello)                       # the base answers, signing only its own part
    attacks["rogue_as_centre"] = refused(hb.receive, b"VS\x01\x03" + bytes(64))  # the arm cannot sign as the centre

    # a burst of forged telemetry: the centre closes the session and raises an alarm
    junk = bytearray(base["chan"].seal(b"x", b"tlm"))
    for i in range(3):
        junk[-1 - i] ^= 0xFF
        base["node"].send("centre", bytes(junk))
        refused(base["c_chan"].open, centre.recv()[1], b"tlm")
    check(base["c_chan"].closed and alarms and alarms[0][0] == base["id"], "tamper alarm raised for the base")
    base["chan"], base["c_chan"] = handshake(base["node"], base["ep"], "base", centre, c_ep, "centre", centre_id)

    # ---- revoke the compromised arm; the update travels inside the secure sessions --------
    height = ledger.height
    ledger.revoke(arm["id"], auths[:1], reason="compromised")
    update = json.dumps(ledger.blocks_since(height)).encode()
    for name in ("quad", "base"):
        r = robots[name]
        centre.send(name, r["c_chan"].seal(update, b"ledger"))
        r["ledger"].extend(json.loads(r["chan"].open(r["node"].recv()[1], b"ledger")))
        check(not r["ledger"].is_active(arm["id"]), f"{name} knows the arm is revoked")
    attacks["revoked_session"] = refused(arm["c_chan"].seal, b"status")
    attacks["revoked_reconnect"] = refused(c_ep.accept, arm["ep"].connect(centre_id).message)

    rtts.sort()
    for name, r in robots.items():
        print(f"  {name:5s} {r['id']}  handshake {r['handshake_ms']:.1f} ms")
    for name, why in attacks.items():
        print(f"  refused {name:18s} -> {why}")
    finish("57_secure_robot_centre_udp", centre=centre_id, robots={n: r["id"] for n, r in robots.items()},
           commands=len(rtts), rtt_ms_p50=round(rtts[len(rtts) // 2], 3), rtt_ms_p95=round(rtts[int(len(rtts) * 0.95)], 3),
           handshake_ms={n: round(r["handshake_ms"], 2) for n, r in robots.items()},
           packets_seen_by_attacker=len(relay.captured), attacks_refused=attacks,
           tamper_alarms=[{"peer": p, "reason": w} for p, w in alarms], revoked=[arm["id"]])


if __name__ == "__main__":
    main()
