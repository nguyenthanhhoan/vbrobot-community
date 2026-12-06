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
| [`c/`](c) | C99 library (no heap, AVR → Linux): `vbhil.h` codec, `vbhil_device.h` device state machine, `vbhil_apps.h` sample controllers, unit tests, golden vectors |
| [`virtual_mcu/`](virtual_mcu) | the same C code as a PC program on stdin/stdout — HIL in CI without hardware (with fault injection) |
| [`firmware/`](firmware) | PlatformIO project for ESP32 (`esp32dev`), STM32 (`nucleo_f446re`), Arduino Mega / Uno (AVR), Raspberry Pi Pico (RP2040) |
| [`sbc/vbhil_client.py`](sbc/vbhil_client.py) | device client for Raspberry Pi / Jetson (Python, stdlib): UDP, TCP, serial or stdio |

Step-by-step guide with videos (VI / EN) / Hướng dẫn từng bước có video:
**https://nguyenthanhhoan.github.io/vbrobot-community/vi/3d/**

## Sample controllers / Bộ điều khiển mẫu

The same C99 code ([`c/vbhil_apps.c`](c/vbhil_apps.c)) runs on the microcontroller, the
virtual MCU (`--app NAME`) and the SBC client (`--app NAME`; Python mirror):

| App | Robot · mode | What it does |
|---|---|---|
| `sine` (default) | any · any | smooth per-joint sine around the start pose |
| `crawl` | quadruped (12 joints) · position | stands up, sways and crawls forward one leg at a time |
| `drive` | diff-drive base (2 wheels) · velocity | drives a square, heading held on the IMU gyro |
| `sweep` | 6-axis arm · position | lowers the flange to the floor, sweeps an object aside, returns home |
| `walk4` | real Unitree Go2 (12 joints) · position | stands up and trots: diagonal leg pairs swing together |
| `balance` | real Unitree H1 (19 joints) · **torque**, 200 Hz | complementary-filter tilt estimate, ankle and hip-roll balance, joint PD; squats and waves |
| `pick` | real Franka Panda (7 + gripper) · position | picks a cube up from the floor and places it 0.4 m away |
| `push` | real UR5e (6 joints) · position | lowers the flange behind a box and pushes it along the floor |

The last four drive the real robot models in [`../models`](../models) (joint order as in
each model's `vbrobot.json`); the TIAGo mobile robot runs `drive`. Boards built for few
joints leave out what does not fit (the Arduino Uno, 6 joints: no `crawl` / `walk4` /
`pick` / `balance`).

```bash
# firmware: choose the controller at build time (the compiler prints "sample controller: crawl")
PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\"crawl\"' pio run -d hil/firmware -e esp32dev -t upload
# or from Python: flash_firmware("esp32", "hil/firmware", port="/dev/ttyUSB0", app="crawl")
```

## 3D view / Hiển thị 3D

Examples 44–49 show every robot type in 3D: a video in `vbrobot-3d/` by default,
`--view` for the live MuJoCo window (`mjpython` on macOS), `--port` / `--udp` for a
real board. Ví dụ 44–49 hiển thị 3D; `--view` mở cửa sổ 3D trực tiếp, `--port` dùng bo mạch thật.

```bash
python examples/47_hil_3d_quadruped_crawl.py                                   # virtual MCU, video
python examples/47_hil_3d_quadruped_crawl.py --port /dev/ttyUSB0 --board esp32 --view
python examples/48_hil_3d_mobile_square.py --udp 192.168.1.50:9870             # Raspberry Pi running
                                                                               # vbhil_client.py --udp-listen 9870 --app drive
```

## Real robot models / Mô hình robot thật

Examples 50–55 run these controllers on the published models of real robots (Unitree Go2
and H1, UR5e, Franka Panda, TIAGo — `models/`, imported with `import_model()` of
`vbrobot-core` ≥ 1.3.0). Ví dụ 50–55 chạy bộ điều khiển mẫu trên mô hình robot thật.

```bash
python examples/52_hil_real_humanoid_balance.py                            # virtual MCU, video
python examples/51_hil_real_quadruped_trot.py --port /dev/ttyUSB0 --board esp32
python examples/53_hil_real_arm_pick_place.py --udp 192.168.1.50:9870      # vbhil_client.py --app pick
```

## Quick start / Bắt đầu nhanh

```bash
pip install mujoco ./sdk
pip install vbrobot-core==1.5.1 --find-links https://github.com/nguyenthanhhoan/vbrobot-community/releases/expanded_assets/core-v1.5.1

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

### Troubleshooting / Xử lý sự cố

| Symptom | Fix |
|---|---|
| macOS: no 3D window | run with `mjpython` (installed with MuJoCo) |
| headless Linux: OpenGL error | `MUJOCO_GL=egl` (GPU) or `MUJOCO_GL=osmesa` (`apt install libosmesa6`) |
| board not found / permission denied | Linux: `sudo usermod -aG dialout $USER`, log in again; use a data USB cable |
| STOP: missed commands / link lost | lower the tick rate or raise the baud rate (see the link budget in PROTOCOL.md) |
| STOP: following error / overspeed | the command exceeds the motors: smaller amplitude, slower motion |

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
  humanoids (any subset of the 42-joint layout), floating base or on a test stand —
  or any real robot imported from its MuJoCo MJCF file with meshes (`import_model`).

Simulation only — `physical_release_allowed` is always false; the bridge never
drives a physical actuator.


## Distributed HIL / HIL đa vi xử lý

VBrobot Core 1.5.0 exposes `DistributedHil`, `RobotPartition` and `Processor` in
`vbrobot.physics`. Configure a separate transport and local joint order for each
MCU. An observer can read a subset of joints without owning them. All required
replies must arrive for the same tick before the host applies commands.
From Core 1.5.1, `run()` / `report()` give per-link statistics (commands, missed
ticks, stale replies, round-trip times) and a robot with more than 64 joints can be
split across several MCUs (up to 64 joints per link).

Mỗi MCU nhận cấu hình khớp cục bộ qua cùng giao thức HIL. Cài wheel Core 1.5.1,
sau đó chạy:

```bash
python3 ../examples/60_distributed_hil.py --robots 2
python3 ../examples/60_distributed_hil.py --robots 2 --mcu-program build/virtual_mcu
python3 ../examples/60_distributed_hil.py --mono
```

Run the commands from `hil/`. For setup and deadline behaviour, see the
[distributed HIL guide](https://nguyenthanhhoan.github.io/vbrobot-community/en/docs/#distributed-hil).

## Secure bus for parts / Bus bảo mật cho bộ phận

[`securebus/`](securebus/README.md) holds the compiled VBrobot secure-bus library (`libvbsb.a`
for Arduino Uno / Mega, ESP32, STM32F4, RP2040, Linux, macOS; `vbsb.lib` for Windows) and an
open-source joint-part firmware that uses it: authenticated frames, a key per part, fresh session
keys at start-up and a trip to the safe state under attack — the same frames as
`vbrobot.securelink` in the core. `cmake -S hil -B hil/build` also builds `virtual_part`;
`python3 examples/61_secure_bus_board.py` drives it (or a flashed board with `--port`).

Thư mục `securebus/` chứa thư viện bus bảo mật đã biên dịch cho các vi điều khiển và máy tính, cùng
firmware mẫu một bộ phận khớp; ví dụ 61 điều khiển bộ phận ảo hoặc board thật qua khung có xác thực.
