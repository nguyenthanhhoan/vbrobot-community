"""56 · Secure link: identity ledger of a robot network -- enroll, verify, sync, revoke (multi).

A small, permissioned "blockchain" without mining: every block (a robot or a
control centre joining, a key or part change, a revocation) carries the hash of
the block before it and must be signed by 2 of the network's 3 authorities.
Identifiers are the hash of each member's public key -- ``vbr1-...`` robots,
``vbc1-...`` centres -- so nobody can claim one without its private key. Every
part of a robot (one drive board per joint, sensors) gets its own ``vbp1-...``
id from the robot id, the slot name and the board's hardware serial.

The example enrolls a control centre and three robots (quadruped, arm, mobile
base), saves the ledger, reloads it pinned to its genesis hash, syncs a robot's
copy with new blocks, revokes a stolen robot, and shows each attack refused:
a block with one signature, an outsider's signature, a robot id claimed with
another key, a tampered or truncated ledger file, a fork and a foreign network.

Run:    python examples/56_secure_identity_ledger.py          (needs vbrobot-core >= 1.4.0)
"""
import json
import os
import tempfile

from secure_bridge import check, enroll_robot, finish, network, refused, securelink


def main():
    sl = securelink()
    auths, ledger = network(sl, authorities=3, quorum=2)
    centre_key = sl.generate_key()
    centre = ledger.enroll(sl.public_key(centre_key), sl.CENTER, auths[:2], info={"site": "control room"})
    robots = {}
    for profile in ("quadruped", "industrial-6", "mobile"):
        hw = {"fl_knee": b"STM32-UID-0042"} if profile == "quadruped" else None
        rid, key, master, parts, _ = enroll_robot(sl, ledger, auths[1:], profile,
                                                  extra_parts=("imu", "battery"), hardware=hw)
        robots[profile] = dict(id=rid, key=key, parts=parts)
    quad = robots["quadruped"]
    check(ledger.height == 5, "genesis + centre + 3 robots")
    check(len({p["id"] for r in robots.values() for p in r["parts"].values()}) ==
          sum(len(r["parts"]) for r in robots.values()), "every part id is unique across the fleet")

    # ---- save, reload pinned to the genesis hash, verify the whole chain ----------------
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "fleet.ledger")
        ledger.save(path)
        copy = sl.TrustLedger.load(path, genesis_hash=ledger.genesis_hash)
        check(copy.head == ledger.head and copy.verify(), "reloaded ledger verifies from genesis")
        text = open(path).read()
    lines = text.splitlines()

    attacks = {}
    # one signature only (quorum is 2)
    other = sl.generate_key()
    block = ledger.propose("enroll", dict(id=sl.node_id(sl.public_key(other)), role=sl.ROBOT,
                                          key=_b64(sl.public_key(other)), parts={}, info={}))
    auths[0].sign(block)
    attacks["one_signature"] = refused(ledger.append, block)
    # a signer that is not an authority of this network
    sl.Authority(sl.generate_key()).sign(block)
    attacks["outsider_signature"] = refused(ledger.append, block)
    # the attacker claims a new robot's id with its own key (even with every signature)
    newcomer = sl.node_id(sl.public_key(sl.generate_key()))
    fake = ledger.propose("enroll", dict(id=newcomer, role=sl.ROBOT, key=_b64(sl.public_key(other)),
                                         parts={}, info={}))
    for a in auths:
        a.sign(fake)
    attacks["claimed_identity"] = refused(ledger.append, fake)
    # and a second enrollment of the quadruped's id
    attacks["duplicate_robot"] = refused(ledger.enroll, sl.public_key(quad["key"]), sl.ROBOT, auths)
    # edit a past block in the file: make the quadruped a control centre
    edited = json.loads(lines[2])
    edited["body"]["role"] = sl.CENTER
    attacks["edited_file"] = refused(sl.TrustLedger.from_json, "\n".join(lines[:2] + [json.dumps(edited)] + lines[3:]))
    # drop a block in the middle
    attacks["missing_block"] = refused(sl.TrustLedger.from_json, "\n".join(lines[:2] + lines[3:]))
    # another network's ledger
    _, foreign = network(sl)
    attacks["foreign_network"] = refused(sl.TrustLedger.from_json, foreign.to_json(), ledger.genesis_hash)

    # ---- a robot's copy syncs new blocks; the quadruped is stolen and revoked -------------
    robot_copy = sl.TrustLedger.from_json(text, ledger.genesis_hash)
    ledger.update(quad["id"], auths[:2], info={"profile": "quadruped", "firmware": "2.1"})
    ledger.revoke(quad["id"], auths[1:], reason="stolen from site B")
    added = robot_copy.extend(ledger.blocks_since(robot_copy.height))
    check(added == 2 and robot_copy.head == ledger.head, "robot copy is in sync")
    check(not robot_copy.is_active(quad["id"]), "every copy now refuses the stolen robot")
    attacks["revoked_robot"] = refused(robot_copy.key_of, quad["id"])
    # a ledger that diverged (someone appended a different block at the same height)
    fork = sl.TrustLedger.from_json(text, ledger.genesis_hash)
    fork.enroll(sl.public_key(sl.generate_key()), sl.ROBOT, auths[:2])
    attacks["fork"] = refused(fork.extend, ledger.blocks_since(0))

    print(f"ledger: {ledger.height} blocks, head {ledger.head[:16]}..., genesis {ledger.genesis_hash[:16]}...")
    for profile, r in robots.items():
        state = "REVOKED" if not ledger.is_active(r["id"]) else "active"
        print(f"  {profile:13s} {r['id']}  {len(r['parts'])} parts  {state}")
    print(f"  centre        {centre}")
    for name, why in attacks.items():
        print(f"  refused {name:18s} -> {why}")
    finish("56_secure_identity_ledger", blocks=ledger.height, quorum=f"{ledger.quorum} of {len(ledger.authorities)}",
           centre=centre, robots={p: r["id"] for p, r in robots.items()},
           parts={p: len(r["parts"]) for p, r in robots.items()},
           sample_part={"fl_knee": quad["parts"]["fl_knee"]}, revoked=[quad["id"]],
           attacks_refused=attacks, head=ledger.head)


def _b64(raw):
    import base64
    return base64.b64encode(raw).decode()


if __name__ == "__main__":
    main()
