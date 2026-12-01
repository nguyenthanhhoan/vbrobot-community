"""Run a robot or fleet with independent virtual processors using the HIL wire protocol."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys

from vbrobot.physics import (
    DistributedHil, PhysicsSim, ProcessTransport, Processor, RobotPartition,
    SensorNoise, protocol, robot_model,
)


def worker():
    receiver = protocol.Receiver()
    session = mode = None
    seq = 0
    while data := os.read(sys.stdin.fileno(), 4096):
        for message in receiver.feed(data):
            body = message.body
            if message.type == protocol.CONFIG:
                session, mode = message.session, body.mode
                reply = protocol.Ready(body.n_joints, mode)
            elif message.session != session:
                continue
            elif message.type == protocol.SENSOR:
                # Hold this processor's joint positions. The observer uses the same
                # wire reply as an acknowledgement, without authority to actuate.
                reply = protocol.Command(body.tick, mode, body.position)
            elif message.type == protocol.STOP:
                return
            else:
                continue
            seq += 1
            sys.stdout.buffer.write(protocol.encode(protocol.Message(session, seq, reply)))
            sys.stdout.buffer.flush()


def demo(robot_count, ticks, mono, mcu_program):
    joints = tuple(f"joint_{axis}" for axis in range(1, 7))
    model = robot_model("industrial", [
        dict(name=name, minimum=-2, maximum=2, velocity=1) for name in joints
    ])
    script = str(Path(__file__).resolve())
    with ExitStack() as cleanup:
        robots = []
        for index in range(robot_count):
            sim = PhysicsSim(model, noise=SensorNoise.ideal())
            groups = (("main", joints, False),) if mono else (
                ("base", joints[:3], False), ("tool", joints[3:], False),
                ("observer", joints[:1], True),
            )
            processors = []
            for name, axes, observation in groups:
                argv = [mcu_program] if mcu_program else [sys.executable, script, "--worker"]
                link = cleanup.enter_context(ProcessTransport(argv))
                processors.append(Processor(name, link, axes, observe_only=observation))
            robots.append(RobotPartition(f"arm_{index + 1}", sim, tuple(processors)))

        def motion_review(tick, samples, commands):
            return all(abs(target) <= 2 for targets in commands.values() for target in targets)

        def observation_review(tick, samples, commands):
            return all(len(sample["gyro"]) == 3 for sample in samples.values())

        brains = {"motion": motion_review, "observation": observation_review}
        hil = DistributedHil(robots, brains=brains, period_s=0.002, deadline_s=0.5)
        cleanup.pop_all()
        cleanup.enter_context(hil)
        devices = hil.connect(timeout=10)
        for _ in range(ticks):
            if not hil.step():
                raise RuntimeError(hil.reason)
        print(json.dumps({
            "ticks": hil.tick, "links": ["/".join(key) for key in devices],
            "robots": {robot.name: robot.sim.time for robot in robots},
            "brains": list(brains),
            "physical_release_allowed": False,
        }, indent=2))
        print("RESULT: OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--robots", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--ticks", type=int, default=30)
    parser.add_argument("--mono", action="store_true", help="one processor per robot")
    parser.add_argument("--mcu-program", help="optional path to the reference C virtual_mcu")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker()
    else:
        if args.ticks < 1:
            parser.error("--ticks must be positive")
        demo(args.robots, args.ticks, args.mono, args.mcu_program)
