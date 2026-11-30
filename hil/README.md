# VBrobot physics simulation & hardware-in-the-loop (HIL)

**EN** — Test controller hardware before the robot exists. The compiled VBrobot core
(`vbrobot-core` ≥ 1.2.0, module `vbrobot.physics`) simulates the robot with real
physics — masses, dimensions, friction, collisions, motor torque limits — and feeds
simulated sensors to your controller board in a closed loop. The board computes the
commands exactly as it will on the real robot.

**VI** — Thử nghiệm bộ điều khiển trước khi có robot thật. Lõi VBrobot (`vbrobot-core`
≥ 1.2.0, module `vbrobot.physics`) mô phỏng robot với vật lý thật — khối lượng, kích
thước, ma sát, va chạm, giới hạn mô-men động cơ — và gửi giá trị cảm biến mô phỏng
cho bo mạch điều khiển theo vòng kín; bo mạch tính lệnh điều khiển như trên robot thật.

```
┌──────────────── PC (Linux / macOS / Windows) ────────────────┐       ┌──── controller under test ────┐
│ PhysicsSim (MuJoCo)        HilBridge                         │ USB / │ ESP32 · STM32 · Arduino ·     │
│ robot model + motors  ──▶  SENSOR(k): angles, speeds,        │ UART /│ RP2040 · Raspberry Pi ·       │
│ sensors + safety STOP ◀──  torques, IMU, contacts            │ UDP / │ Jetson · virtual MCU (PC)     │
│                            COMMAND(k): pos / vel / torque    │ TCP   │ firmware: hil/firmware        │
└──────────────────────────────────────────────────────────────┘       └───────────────────────────────┘
```

## Contents / Nội dung

| Path | What |
|---|---|
| [`PROTOCOL.md`](PROTOCOL.md) | wire protocol v1: COBS + CRC-32C frames, messages, session and lockstep rules, link budget |
| [`c/`](c) | C99 library (no heap, AVR → Linux): `vbhil.h` codec, `vbhil_device.h` device state machine + reference controller, unit tests, golden vectors |
| [`virtual_mcu/`](virtual_mcu) | the same C code as a PC program on stdin/stdout — HIL in CI without hardware (with fault injection) |
| [`firmware/`](firmware) | PlatformIO project for ESP32 (`esp32dev`), STM32 (`nucleo_f446re`), Arduino Mega / Uno (AVR), Raspberry Pi Pico (RP2040) |
| [`sbc/vbhil_client.py`](sbc/vbhil_client.py) | device client for Raspberry Pi / Jetson (Python, stdlib): UDP, TCP, serial or stdio |

## Quick start / Bắt đầu nhanh

```bash
pip install mujoco ./sdk
pip install vbrobot-core==1.2.0 --find-links https://github.com/nguyenthanhhoan/vbrobot-community/releases/expanded_assets/core-v1.2.0

# build the virtual MCU (optional; examples fall back to the Python client)
cmake -S hil -B hil/build && cmake --build hil/build && ctest --test-dir hil/build

python examples/41_hil_arm_torque_control.py        # 6-axis arm, torque control at 250 Hz
python examples/43_hil_humanoid42_test_stand.py     # 42-joint humanoid on a test stand
```

### Real board / Bo mạch thật

```bash
pip install platformio pyserial
# build + flash, then check the board's HELLO
python - <<'EOF'
from vbrobot.physics import flash_firmware, detect_boards, verify_board
print(detect_boards())                                   # e.g. [{'port': '/dev/ttyUSB0', 'boards': ['esp32'], ...}]
flash_firmware("esp32", "hil/firmware", port="/dev/ttyUSB0")
print(verify_board("esp32", "/dev/ttyUSB0"))             # {'board': 'esp32dev', 'firmware': '1.0.0', ...}
EOF
```

```python
from vbrobot.physics import robot_model, PhysicsSim, HilBridge, SerialTransport
sim = PhysicsSim(robot_model("industrial", joints), seed=1)
with SerialTransport("/dev/ttyUSB0", 921600) as link:          # COM5 on Windows
    bridge = HilBridge(sim, link, mode="torque", period_s=0.004)
    print(bridge.connect())                                     # HELLO -> CONFIG -> READY
    print(bridge.run(10.0))                                     # latency, misses, STOP reason
```

Raspberry Pi / Jetson: copy `sbc/vbhil_client.py` and `sdk/src/vbrobot_community/hil.py`,
run `python3 vbhil_client.py --udp-listen 9870`, connect with
`UdpTransport("raspberrypi.local", 9870)` (or `deploy_sbc()` does the copy over SSH).

Write your controller in `user_control()` (`firmware/src/main.cpp`) or `control()`
(`sbc/vbhil_client.py`); the library clamps every command to the configured limits.

## What is simulated / Mô phỏng những gì

* **Bodies**: mass, box / capsule / cylinder / sphere geometry, inertia from geometry,
  sliding / torsional / rolling friction, contacts with the floor and scene objects
  (optional self-collision).
* **Drives**: geared motor (gear ratio, torque constant, current limit, efficiency),
  torque–speed curve, joint viscous + Coulomb friction, reflected rotor inertia,
  cascaded position → velocity servo with anti-windup, or direct torque.
* **Sensors**: encoder quantisation, gear backlash hysteresis, seeded noise, torque
  from motor current, IMU gyro + accelerometer with bias, foot / fingertip / tool
  contact forces, 6-axis tool force-torque.
* **Safety STOP** (latched, drives brake): invalid or out-of-range commands, joint
  limits, overspeed, following error (stall), contact force limit, non-finite state,
  missed commands or lost link.
* **Robots**: industrial arms, linear gantries, differential-drive bases, quadrupeds,
  humanoids (any subset of the 42-joint layout), floating base or on a test stand.

Simulation only — `physical_release_allowed` is always false; the bridge never
drives a physical actuator.
