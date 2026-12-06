# VBrobot Community

[![Community CI](https://github.com/nguyenthanhhoan/vbrobot-community/actions/workflows/ci.yml/badge.svg)](https://github.com/nguyenthanhhoan/vbrobot-community/actions/workflows/ci.yml) [![Community Pages](https://github.com/nguyenthanhhoan/vbrobot-community/actions/workflows/pages.yml/badge.svg)](https://github.com/nguyenthanhhoan/vbrobot-community/actions/workflows/pages.yml)

**Website / Trang chủ:** https://nguyenthanhhoan.github.io/vbrobot-community/

Public, clean-room robotics SDK and SIL simulation. / SDK cộng đồng và mô phỏng robot SIL.

## Quick start / Bắt đầu

```sh
python -m pip install ./sdk
vbrobot-community new-plugin my-plugin
vbrobot-community validate my-plugin
vbrobot-community run my-plugin --trust-local --ticks 10 --seed 42
```

Python 3.10+. Only use --trust-local for code you trust. It runs with your user permissions and is not an OS security boundary. Default execution is denied. No physical robot control is supported.

Chỉ dùng --trust-local với mã tin cậy. Plugin chạy với quyền người dùng; đây không phải ranh giới bảo mật. Mặc định từ chối thực thi. Không hỗ trợ điều khiển robot vật lý.

## VBrobot core runtime (compiled) / Lõi VBrobot (biên dịch)

The VBrobot core ships separately as compiled binary wheels (`vbrobot-core`, import `vbrobot`) — no source code. Use Python 3.10–3.12 and choose the wheel matching your operating system and CPU architecture from the release assets.

Lõi VBrobot được phát hành riêng dưới dạng wheel nhị phân đã biên dịch (không kèm mã nguồn). Dùng Python 3.10–3.12 và chọn wheel đúng hệ điều hành, kiến trúc máy trong danh sách tệp phát hành.

```sh
python3 -m pip install vbrobot-core==1.5.1 \
  --find-links https://github.com/nguyenthanhhoan/vbrobot-community/releases/expanded_assets/core-v1.5.1
python3 -c "import vbrobot; print(vbrobot.__version__)"
```

Release & checksums: [core-v1.5.1](https://github.com/nguyenthanhhoan/vbrobot-community/releases/tag/core-v1.5.1) (1.5.1 adds `run()` / `report()` with per-link statistics to distributed HIL and splits robots beyond 64 joints across processors; 1.5.0 added `DistributedHil` for multiple processors across one or more simulated robots; 1.3.0 added `import_model()` — real robot models from their MuJoCo MJCF files; 1.2.0 added `vbrobot.physics` — 3D physics simulation and hardware-in-the-loop testing; 1.1.0 added `vbrobot.create_sil_guardian()` for `SILSDK`; earlier releases stay available). The core is licensed under the **VBrobot Core Binary License 1.0** (VBGroup; free to use, redistribute unmodified, no reverse engineering) — see the release asset `LICENSE-vbrobot-core.txt`. Simulation only.

## 3D physics simulation & hardware-in-the-loop / Mô phỏng vật lý 3D & HIL

[`hil/`](hil/README.md) tests controller hardware before the robot exists: the core's `vbrobot.physics` simulates the robot in MuJoCo (mass, dimensions, friction, collisions, geared motors, realistic sensors, safety STOP) and closes the loop with a controller on an **ESP32, STM32, Arduino, RP2040, Raspberry Pi or Jetson** over USB serial, UDP or TCP — or with the virtual MCU on a PC. Watch it in a live 3D window or export video. Includes the open [wire protocol](hil/PROTOCOL.md), a C99 device library with eight sample controllers (sine, crawl, drive, sweep, and walk4, balance, pick, push for the real robots), PlatformIO firmware and a Python SBC client. **Real robot models** — Unitree Go2 and H1, UR5e, Franka Panda, PAL TIAGo, from MuJoCo Menagerie with their licenses — are in [`models/`](models/README.md). Videos and a step-by-step flashing guide: [3D & HIL](https://nguyenthanhhoan.github.io/vbrobot-community/en/3d/).

[`hil/`](hil/README.md) thử nghiệm bo mạch điều khiển trước khi có robot: `vbrobot.physics` của lõi mô phỏng robot bằng MuJoCo (khối lượng, kích thước, ma sát, va chạm, động cơ có hộp số, cảm biến thực tế, STOP an toàn) và chạy vòng kín với bộ điều khiển trên **ESP32, STM32, Arduino, RP2040, Raspberry Pi, Jetson** qua USB serial, UDP, TCP — hoặc MCU ảo trên PC; xem trực tiếp trong cửa sổ 3D hoặc xuất video. **Mô hình robot thật** (Unitree Go2, H1, UR5e, Franka Panda, TIAGo — từ MuJoCo Menagerie, kèm giấy phép) nằm trong [`models/`](models/README.md). Video và hướng dẫn nạp vi điều khiển từng bước: [3D & HIL](https://nguyenthanhhoan.github.io/vbrobot-community/vi/3d/).

### Distributed HIL / HIL đa vi xử lý

Core 1.5.0 can assign each simulated joint group to its own MCU and run all links of one or more robots together.
Observation MCUs can read selected sensors. Optional host reviewers can veto a tick before motion is applied.

Với Core 1.5.0, một robot có thể chia tay, chân, đế và quan sát thành các nhóm xử lý riêng. Có thể chạy nhiều
robot trong cùng vòng mô phỏng. Cách chạy một MCU vẫn được hỗ trợ.

[Hướng dẫn đa vi xử lý](https://nguyenthanhhoan.github.io/vbrobot-community/vi/docs/#distributed-hil) · [Example 60](examples/60_distributed_hil.py)

## SecureLink / Giao tiếp bảo mật

Ví dụ 56–59 minh họa xác thực định danh, liên kết robot và trung tâm, bus bộ phận và STOP trong HIL. [Trang SecureLink](https://nguyenthanhhoan.github.io/vbrobot-community/vi/security/)

## Integration examples / Ví dụ tích hợp

[`examples/`](examples/README.md) holds **61 runnable, self-checking examples** that combine the compiled core with the Community SDK on all seven robot profiles (including 26- and 42-DOF full-size humanoids) — pick-and-place, welding, palletizing, 3D printing, CNC contours, AGV navigation, quadruped gaits, humanoid gestures, fleet cells, watchdog, HTTP telemetry, KPI benchmarks, regression tests, five `SILSDK` command-session examples (31–35) five physics / hardware-in-the-loop examples (39–43) six 3D examples (44–49) for every robot type and six with real robot models (50–55) — a trotting Go2, a balancing H1, a Panda pick-and-place, a UR5e push and a TIAGo — eight of them driven by a microcontroller. CI runs all of them on every change.

[`examples/`](examples/README.md) gồm **61 ví dụ chạy được, tự kiểm tra kết quả**, kết hợp lõi biên dịch với Community SDK trên đủ 7 profile robot (gồm robot hình người 26 và 42 bậc), có 5 ví dụ phiên lệnh `SILSDK` (31–35) 5 ví dụ mô phỏng vật lý / HIL (39–43) 6 ví dụ 3D (44–49) cho mọi loại robot và 6 ví dụ với mô hình robot thật (50–55), 8 ví dụ do vi điều khiển điều khiển. Xem trên web: [Ví dụ / Examples](https://nguyenthanhhoan.github.io/vbrobot-community/vi/examples/).

```sh
python3 examples/01_industrial_pick_and_place.py
python3 -m unittest discover -s tests/examples -v
```

[Website](https://nguyenthanhhoan.github.io/vbrobot-community/) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

License: Apache-2.0 for this repository's source (SDK, plugins, website). The compiled `vbrobot-core` release assets are under the VBrobot Core Binary License 1.0.
