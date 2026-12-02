"""58 · Secure link: the parts of a quadruped on a secure bus at 1 kHz, under attack (quadruped).

Inside one robot the main controller talks to 12 joint drive boards and an IMU
board many times per millisecond, so the bus layer avoids public-key work after
start-up: every part has its own key (derived from the robot's bus master key and
the part's unique id), a JOIN at start-up gives fresh session keys, and each
frame carries an 8-byte header, a counter and a keyed BLAKE2s tag -- the AUTOSAR
SecOC idea, over CAN FD, UART / RS-485, SPI or Ethernet. A C implementation for
microcontrollers produces the same frames.

The controller runs a 1 kHz loop for 3 s of virtual time: a trot pattern of joint
targets goes down to the boards, encoder angles come back. Meanwhile an attacker
on the bus replays an old command, forges tags, uses the key extracted from the
IMU board to command a hip or to fake its encoder, and floods one knee with forged
frames. Each frame is refused; after 3 bad frames in a row the knee board trips,
holds its joint (safe state) and stops answering until the controller restarts
its link with a new JOIN.

Run:    python examples/58_secure_part_bus_quadruped.py          (needs vbrobot-core >= 1.4.0)
"""
import hashlib
import math
import os
import struct
import time

from secure_bridge import check, enroll_robot, finish, network, refused, securelink

RATE_HZ = 1000
SECONDS = 3.0
CMD = struct.Struct("<f")          # joint target, rad
FB = struct.Struct("<fI")          # joint angle, status bits


class DriveBoard:
    """A joint drive board: follows its target, holds position when its link trips."""

    def __init__(self, sl, addr, pid, key):
        self.bus = sl.BusPart(addr, pid, key, on_tamper=self.trip)
        self.angle = self.target = 0.0
        self.safe_hold = False

    def trip(self, _addr, _why):
        self.safe_hold = True                    # brake and hold until the link is restarted

    def on_frame(self, frame):
        payload = self.bus.receive(frame)
        if payload is None:                      # KEYS: link (re)started
            self.safe_hold = False
            return None
        if not self.safe_hold:
            (self.target,) = CMD.unpack(payload)
        return self.bus.send(FB.pack(self.angle, int(self.safe_hold)))

    def tick(self, dt):
        if not self.safe_hold:
            self.angle += (self.target - self.angle) * min(1.0, dt / 0.004)   # 4 ms servo


def trot(name, t):
    leg, joint = name.split("_")
    phase = 0.0 if leg in ("fl", "rr") else math.pi
    swing = math.sin(2 * math.pi * 2.5 * t + phase)
    return {"hip": 0.0, "thigh": 0.8 + 0.25 * swing, "knee": -1.5 - 0.35 * max(0.0, swing)}[joint]


def main():
    sl = securelink()
    auths, ledger = network(sl, authorities=1, quorum=1)
    rid, _, master, parts, keys = enroll_robot(sl, ledger, auths, "quadruped", extra_parts=("imu",))
    controller = sl.bus_for(ledger, rid, master)               # the main controller's end, from the ledger
    boards = {n: DriveBoard(sl, p["addr"], p["id"], keys[n]) for n, p in parts.items()}
    joints = [n for n in parts if n != "imu"]
    for b in boards.values():                                    # start-up: JOIN / KEYS for every part
        _, answer = controller.receive(b.bus.join())
        b.on_frame(answer)
    check(all(controller.joined(p["addr"]) for p in parts.values()), "all 13 parts joined")

    attacks, wire_bytes, frames, worst = {}, 0, 0, 0.0
    captured = None
    knee = boards["fl_knee"]
    dt = 1.0 / RATE_HZ
    bus_time = 0.0
    for step in range(int(SECONDS * RATE_HZ)):
        t = step * dt
        for name in joints:
            b, addr = boards[name], parts[name]["addr"]
            if b.safe_hold:
                continue
            t0 = time.perf_counter()
            down = controller.send(addr, CMD.pack(trot(name, t)))
            up = b.on_frame(down)
            got_addr, payload = controller.receive(up)
            bus_time += time.perf_counter() - t0
            angle, status = FB.unpack(payload)
            worst = max(worst, abs(angle - trot(name, t)) if t > 0.5 else 0.0)
            wire_bytes += len(down) + len(up)
            frames += 2
            if name == "fl_knee" and step == 100:
                captured = down
        for b in boards.values():
            b.tick(dt)

        if step == 1000:                                         # attacks at t = 1.0 s
            attacks["replayed_command"] = refused(knee.on_frame, captured)
            forged = bytearray(controller.send(parts["fl_knee"]["addr"], CMD.pack(-2.6)))
            forged[-8:] = os.urandom(8)
            attacks["forged_tag"] = refused(knee.on_frame, bytes(forged))
            # key extracted from the IMU board: command the front-right hip, fake its encoder
            imu_key = keys["imu"]
            thief = sl.BusPart(parts["fr_hip"]["addr"], parts["fr_hip"]["id"], imu_key)
            attacks["stolen_key_join"] = refused(controller.receive, thief.join())
            hip = parts["fr_hip"]["addr"]
            head = struct.pack("<BBBBI", 0xB5, 3 << 4 | 8, 0, hip, 999999) + CMD.pack(1.0)
            fake = head + hashlib.blake2s(head, key=imu_key, digest_size=8).digest()
            attacks["fake_controller"] = refused(boards["fr_hip"].on_frame, fake)
            check(not knee.safe_hold, "isolated bad frames do not stop the knee")
        if step == 1500:                                         # t = 1.5 s: flood of forged frames
            for _ in range(3):
                junk = bytearray(controller.send(parts["fl_knee"]["addr"], CMD.pack(0.0)))
                junk[-1] ^= 0x5A
                refused(knee.on_frame, bytes(junk))
            check(knee.safe_hold and knee.bus.tripped, "the knee board trips and holds its joint")
            held = knee.angle
        if step == 1600:
            check(abs(knee.angle - held) < 1e-9, "the knee held its position while tripped")
            attacks["frames_while_tripped"] = refused(knee.on_frame,
                                                      controller.send(parts["fl_knee"]["addr"], CMD.pack(-1.5)))
            old = controller.send(parts["fl_knee"]["addr"], CMD.pack(-1.5))
            _, answer = controller.receive(knee.bus.join())       # controller restarts the knee link
            knee.on_frame(answer)
            check(not knee.safe_hold, "the knee is back in the loop after a new JOIN")
            attacks["frame_from_old_session"] = refused(knee.on_frame, old)

    per_frame_us = bus_time / (frames / 2) * 1e6 / 2
    kbps = wire_bytes * 8 / SECONDS / 1000
    check(worst < 0.15, f"joints track the trot ({worst:.3f} rad worst)")
    check(len(attacks) == 6, "attack phase ran")
    print(f"  robot {rid}: {len(parts)} parts on the bus, {frames} frames in {SECONDS:.0f} s")
    print(f"  {per_frame_us:.1f} us per frame (seal or check, Python), {kbps:.0f} kbit/s on the bus")
    for name, why in attacks.items():
        print(f"  refused {name:22s} -> {why}")
    finish("58_secure_part_bus_quadruped", robot=rid, parts={n: p["id"] for n, p in parts.items()},
           rate_hz=RATE_HZ, frames=frames, frame_bytes_command=8 + CMD.size + 8, bus_kbit_s=round(kbps, 1),
           python_us_per_frame=round(per_frame_us, 2), tracking_error_rad=round(worst, 4),
           knee_tripped_and_rejoined=True, attacks_refused=attacks)


if __name__ == "__main__":
    main()
