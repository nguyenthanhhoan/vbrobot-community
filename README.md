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

The VBrobot core ships separately as compiled binary wheels (`vbrobot-core`, import `vbrobot`) — no source code. Currently Linux x86_64 and aarch64 (ARM64) and macOS x86_64 (Intel, macOS ≥ 10.15) and arm64 (Apple Silicon, macOS ≥ 11), Python 3.10–3.12; Windows will follow.

Lõi VBrobot được phát hành riêng dưới dạng wheel nhị phân đã biên dịch (không kèm mã nguồn). Hiện có Linux x86_64 và aarch64 (ARM64), macOS x86_64 (Intel, macOS ≥ 10.15) và arm64 (Apple Silicon, macOS ≥ 11), Python 3.10–3.12.

```sh
python3 -m pip install vbrobot-core==1.1.0 \
  --find-links https://github.com/nguyenthanhhoan/vbrobot-community/releases/expanded_assets/core-v1.1.0
python3 -c "import vbrobot; print(vbrobot.__version__)"
```

Release & checksums: [core-v1.1.0](https://github.com/nguyenthanhhoan/vbrobot-community/releases/tag/core-v1.1.0) (1.1.0 adds `vbrobot.create_sil_guardian()` so `SILSDK` works from the wheels; [core-v1.0.0](https://github.com/nguyenthanhhoan/vbrobot-community/releases/tag/core-v1.0.0) stays available). The core is licensed under the **VBrobot Core Binary License 1.0** (VBGroup; free to use, redistribute unmodified, no reverse engineering) — see the release asset `LICENSE-vbrobot-core.txt`. Simulation only.

## Integration examples / Ví dụ tích hợp

[`examples/`](examples/README.md) holds **38 runnable, self-checking examples** that combine the compiled core with the Community SDK on all seven robot profiles (including 26- and 42-DOF full-size humanoids) — pick-and-place, welding, palletizing, 3D printing, CNC contours, AGV navigation, quadruped gaits, humanoid gestures, fleet cells, watchdog, HTTP telemetry, KPI benchmarks, regression tests and five `SILSDK` command-session examples (31–35). CI runs all of them on every change.

[`examples/`](examples/README.md) gồm **38 ví dụ chạy được, tự kiểm tra kết quả**, kết hợp lõi biên dịch với Community SDK trên đủ 7 profile robot (gồm robot hình người 26 và 42 bậc), có 5 ví dụ phiên lệnh `SILSDK` (31–35). Xem trên web: [Ví dụ / Examples](https://nguyenthanhhoan.github.io/vbrobot-community/vi/examples/).

```sh
python3 examples/01_industrial_pick_and_place.py
python3 -m unittest discover -s tests/examples -v
```

[Website](https://nguyenthanhhoan.github.io/vbrobot-community/) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

License: Apache-2.0 for this repository's source (SDK, plugins, website). The compiled `vbrobot-core` release assets are under the VBrobot Core Binary License 1.0.
