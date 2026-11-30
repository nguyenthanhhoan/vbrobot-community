# VBrobot HIL wire protocol — version 1

The protocol connects the **VBrobot physics simulator** (host) to a **controller
under test** (device): firmware on a microcontroller, a program on a Linux SBC, or
the virtual MCU. Reference implementations: [`c/vbhil.c`](c/vbhil.c) (C99, no
heap) and [`vbrobot_community.hil`](../sdk/src/vbrobot_community/hil.py) (Python,
stdlib). Both are tested byte-for-byte against [`c/golden_vectors.txt`](c/golden_vectors.txt).

## Framing

```
frame   = COBS(payload) 0x00
payload = header(12) body CRC-32C(4)
header  = 'V' 'B' | version u8 = 1 | type u8 | session u32 | seq u32
```

* All integers and IEEE-754 `float32` values are **little-endian**.
* **CRC-32C** (Castagnoli, reflected polynomial `0x82F63B78`, init and final XOR
  `0xFFFFFFFF`; check value of `"123456789"` is `0xE3069283`) covers header and body.
* **COBS** removes every `0x00` from the payload so `0x00` delimits frames on byte
  streams (UART, USB CDC, TCP). On UDP a datagram carries one or more whole frames.
* `session` is chosen by the host for each run (sent in CONFIG); the device echoes
  it in every frame. `seq` counts the sender's frames. A frame with a bad CRC,
  magic, version, type or length is dropped and counted, never acted upon.

## Messages

| type | name | direction | body |
|---:|---|---|---|
| 1 | HELLO | device → host | `proto_version u8, max_joints u8, caps u16, fw_version u32, board char[16]` |
| 2 | CONFIG | host → device | `n_joints u8, mode u8, n_contacts u8, flags u8, period_us u32`, then per joint `min, max, max_velocity, max_effort f32` |
| 3 | READY | device → host | `n_joints u8, mode u8, reserved u16` |
| 4 | SENSOR | host → device | `tick u32, n_joints u8, flags u8, n_contacts u8, reserved u8`, per joint `position, velocity, effort f32`, `gyro[3], accel[3] f32`, `contact[n_contacts] f32` |
| 5 | COMMAND | device → host | `tick u32, mode u8, n_joints u8, reserved u16, value[n_joints] f32` |
| 6 | STOP | host → device | `reason u16, reserved u16` |
| 7 | FAULT | device → host | `code u16, reserved u16` |
| 8 | HEARTBEAT | either | `uptime_ms u32` |

* `mode`: 0 position (rad or m), 1 velocity (rad/s or m/s), 2 torque (N·m or N).
* `caps` bits: 1 position, 2 velocity, 4 torque. `fw_version` = `major<<16 | minor<<8 | patch`.
* SENSOR `flags` bit 0: the host has latched STOP. Units: rad, rad/s, N·m (m, m/s, N
  for prismatic joints); gyro rad/s and accel m/s² in the IMU body frame; contact
  forces in N, in the order of the robot's contact sites.
* FAULT codes: 1 bad configuration, 2 unsupported mode, 3 not configured.
* STOP reasons: 1 missed commands / link lost, 2 simulator safety stop, 3 operator,
  4 protocol violation, 5 device fault.
* Limits: up to 64 joints and 16 contact channels per frame (a SENSOR frame for 64
  joints is at most 1054 bytes on the wire).

## Session rules

1. The device sends HELLO every 0.5 s until configured.
2. The host sends CONFIG (repeated until READY). The device validates the limits and
   mode; it answers READY or FAULT.
3. For tick k = 0, 1, 2, … the host sends SENSOR(k); the device answers COMMAND(k).
   The device clamps every value to the CONFIG limits before sending.
4. **Lockstep**: the host applies COMMAND(k) and advances the physics by one period
   only when it arrived; a missing command within the deadline is a *missed tick*
   (the previous command is held). **Real time**: ticks follow the wall clock and a
   late command is missed.
5. `max_missed` consecutive misses, a lost link, a malformed command or any
   simulator safety stop latch STOP: the simulator brakes, the host sends STOP,
   the device stops answering until a new CONFIG.
6. Commands for any tick other than k, from another session, or duplicates are
   ignored.

## Link budget

Bytes per tick for `n` joints and `c` contact channels (worst case incl. COBS):
SENSOR ≈ `12 + 8 + 12n + 24 + 4c + 4`, COMMAND ≈ `12 + 8 + 4n + 4`, plus framing.

| joints | SENSOR | COMMAND | UART 921600 | UART 2 Mbit/s |
|---:|---:|---:|---:|---:|
| 6 | 122 B | 50 B | ~375 Hz | ~810 Hz |
| 12 + 4 contacts | 210 B | 74 B | ~225 Hz | ~490 Hz |
| 26 + 4 contacts | 379 B | 130 B | ~125 Hz | ~275 Hz |
| 42 + 4 contacts | 572 B | 194 B | ~84 Hz | ~183 Hz |

(70 % utilisation, 8N1.) Use USB full-speed CDC or Ethernet/UDP for humanoids at
200–1000 Hz. `vbrobot_community.hil.max_tick_hz()` computes this for any link.
