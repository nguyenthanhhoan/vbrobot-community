"""59 · Secure link + HIL real model: forged STOPs are ignored, the centre's signed STOP halts the Go2 (quadruped).

The Unitree Go2 (models/unitree_go2) trots in 3D under its walk4() firmware
controller on the virtual MCU (or a flashed board), exactly as in example 51.
On top of that the robot keeps a secure session with the control centre: a
signed X25519 handshake against the identity ledger, then ChaCha20-Poly1305
frames. Every 0.5 s the centre sends an authenticated "continue".

At 2.5 s an attacker on the network sends a STOP with a modified frame, replays
an old command and injects a STOP sealed under its own session with the robot's
id: the robot refuses all three and keeps trotting. At 5.0 s the centre sends a
genuine authenticated STOP; the robot latches its safety STOP at once, the
joints brake and it comes to rest.

Run:    python examples/59_secure_hil_quadruped_stop.py                  (needs vbrobot-core >= 1.4.0 and mujoco)
Live:   mjpython examples/59_secure_hil_quadruped_stop.py --view         (macOS; python on Linux / Windows)
"""
import json

from physics_bridge import physics
from physics_bridge import finish as finish_physics
from real_models import load, manifest
from secure_bridge import check, enroll_robot, network, securelink
from view3d import Show, board_link, options

SECONDS = 8.0
ATTACK_S, STOP_S = 2.5, 5.0


def main():
    args = options(__doc__, hil=True)
    ph, sl = physics(), securelink()
    check(hasattr(ph, "import_model"), "vbrobot-core >= 1.3.0 imports real robot models")

    # identities: one centre, the Go2 (its 12 joint boards + IMU as parts), and a rogue robot
    auths, ledger = network(sl, authorities=1, quorum=1)
    ckey = sl.generate_key()
    centre_id = ledger.enroll(sl.public_key(ckey), sl.CENTER, auths)
    rid, rkey, *_ = enroll_robot(sl, ledger, auths, "quadruped", extra_parts=("imu",))
    xid, xkey, *_ = enroll_robot(sl, ledger, auths, "mobile")
    centre = sl.SecureEndpoint(ledger, centre_id, ckey)
    robot = sl.SecureEndpoint(sl.TrustLedger.from_json(ledger.to_json(), ledger.genesis_hash), rid, rkey,
                              max_failures=5)       # tolerate a few bad frames before closing the session
    hs = centre.connect(rid)
    hr = robot.accept(hs.message)
    hr.receive(hs.receive(hr.message))
    to_robot, at_robot = hs.channel, hr.channel

    man, model = manifest("go2"), load("go2")
    sim = ph.PhysicsSim(model, seed=7)
    show = Show(sim, args, "59_secure_hil_quadruped_stop", view="iso", zoom=0.8)
    link, label = board_link(args, man["app"])
    log, refused, sent = [], {}, []
    state = {"next": 0.5, "attacked": False, "x_attack": None, "x_stop": None}

    def deliver(frame, what):
        """The robot's network handler: only authenticated, fresh commands act."""
        try:
            cmd = json.loads(at_robot.open(frame, b"cmd"))
        except sl.SecurityError as e:
            refused[what] = str(e)
            log.append((round(sim.time, 2), what, "refused: " + str(e)))
            return
        log.append((round(sim.time, 2), what, "accepted: " + cmd["cmd"]))
        if cmd["cmd"] == "stop":
            sim.stop("authenticated STOP from control centre " + centre_id)

    def tick(b):
        t = b.sim.time
        if t >= state["next"] and t < STOP_S:
            frame = to_robot.seal(json.dumps({"cmd": "continue", "t": round(t, 2)}).encode(), b"cmd")
            sent.append(frame)
            deliver(frame, "centre continue")
            state["next"] += 0.5
        if t >= ATTACK_S and not state["attacked"]:
            state["attacked"] = True
            state["x_attack"] = b.sim.body_position("base")[0]
            intercepted = to_robot.seal(json.dumps({"cmd": "continue", "t": round(t, 2)}).encode(), b"cmd")
            forged = bytearray(intercepted)                  # caught in flight, never delivered as sent
            forged[22:30] = b'"stop"  '                      # rewrite the command inside the frame
            deliver(bytes(forged), "forged STOP")
            deliver(sent[0], "replayed old command")
            rogue = sl.SecureEndpoint(ledger, xid, xkey)     # a rogue robot's own session, robot's id as target
            h2 = rogue.connect(rid)
            h3 = sl.SecureEndpoint(ledger, rid, rkey).accept(h2.message)
            h3.receive(h2.receive(h3.message))
            deliver(h2.channel.seal(b'{"cmd": "stop"}', b"cmd"), "STOP from another session")
        if t >= STOP_S and state["x_stop"] is None:
            state["x_stop"] = b.sim.body_position("base")[0]
            deliver(to_robot.seal(b'{"cmd": "stop"}', b"cmd"), "centre STOP")
        return show()

    with link:
        bridge = ph.HilBridge(sim, link, mode=man["mode"], period_s=man["period_s"], deadline_s=0.5)
        info = bridge.connect(timeout=10)
        report = bridge.run(SECONDS, on_tick=tick)
    stopped_at = sim.time
    for _ in range(150):                                     # 1.5 s more: the braked robot comes to rest
        sim.step(0.01)
        show()
    x_end = sim.body_position("base")[0]

    check(len(refused) == 3, f"all three attacks refused ({sorted(refused)})")
    check(state["x_stop"] - state["x_attack"] > 0.4,
          f"the robot kept trotting through the attack ({state['x_stop'] - state['x_attack']:.2f} m)")
    check(sim.stopped and "authenticated STOP" in sim.reason, f"the centre's STOP latched ({sim.reason})")
    check(abs(stopped_at - STOP_S) < 0.05, f"STOP acted at once ({stopped_at:.2f} s)")
    check(x_end - state["x_stop"] < 0.2, f"the robot came to rest ({x_end - state['x_stop']:.3f} m after STOP)")
    for t, what, result in log:
        if "continue" not in what:
            print(f"  t={t:5.2f} s  {what:26s} {result}")
    finish_physics("59_secure_hil_quadruped_stop", sim, robot=man["title"], device=label, board=info.get("board"),
                   robot_id=rid, centre_id=centre_id, commands_accepted=sum("accepted" in r for _, _, r in log),
                   attacks_refused=refused, walked_before_stop_m=round(state["x_stop"], 3),
                   walked_during_attack_m=round(state["x_stop"] - state["x_attack"], 3),
                   moved_after_stop_m=round(x_end - state["x_stop"], 3), stop_reason=sim.reason,
                   ticks=report["link"]["ticks"], **show.close())


if __name__ == "__main__":
    main()
