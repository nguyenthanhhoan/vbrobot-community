# Secure bus library for microcontrollers / Thư viện bus bảo mật cho vi điều khiển

**EN** — The compiled C library of the VBrobot secure bus: authenticated frames between a
robot's main controller and its parts (joint drives, sensor boards), the same frames as
`vbrobot.securelink.BusController` / `BusPart` in `vbrobot-core` ≥ 1.4.0. Keyed BLAKE2s tags
(RFC 7693) on an 8-byte header, a key per part, fresh session keys at every start-up
(JOIN / KEYS), counters against replay, and a trip to the safe state after repeated
failures. No heap, no floating point, C99. Shipped as headers + static libraries only.

**VI** — Thư viện C đã biên dịch của bus bảo mật VBrobot: xác thực từng khung giữa bộ điều khiển
chính và các bộ phận của robot, cùng định dạng khung với `vbrobot.securelink` của lõi. Chỉ phát
hành header và thư viện tĩnh, không kèm mã nguồn.

| Folder | Target | Boards |
|---|---|---|
| `lib/atmega328p` | AVR | Arduino Uno |
| `lib/atmega2560` | AVR | Arduino Mega 2560 |
| `lib/esp32` | Xtensa LX6 | ESP32 |
| `lib/cortex-m4f` | ARM Cortex-M4, hard float | STM32F4 (Nucleo-F446RE) |
| `lib/cortex-m0plus` | ARM Cortex-M0+ | Raspberry Pi Pico (RP2040) |
| `lib/linux-x86_64`, `lib/linux-aarch64` | host | PC, Raspberry Pi / Jetson (Linux) |
| `lib/macos` | host, universal x86_64 + arm64 | Mac |
| `lib/windows-x64` (`vbsb.lib`, MSVC) | host | Windows |

API: [`include/vbsb/secure_bus.h`](include/vbsb/secure_bus.h) — `vbsb_init`, `vbsb_join`,
`vbsb_keys` (part), `vbsb_answer` and `vbsb_part_key` (controller MCU), `vbsb_seal`, `vbsb_open`,
and `vbsb_blake2s_*`. Checksums: [`SHA256SUMS`](SHA256SUMS).

## Example: a joint part / Ví dụ: một bộ phận khớp

[`examples/part_node.c`](examples/part_node.c) (open source) is one joint drive on the bus over a
serial line (COBS + 0x00 framing from the HIL C library). It runs:

* on a board — [`examples/firmware`](examples/firmware) (PlatformIO: `esp32dev`, `nucleo_f446re`,
  `megaatmega2560`, `uno`, `pico`);
* on this computer — `virtual_part`, built with the HIL C library (`cmake -S hil -B hil/build`).

The controller side is [`examples/61_secure_bus_board.py`](../../examples/61_secure_bus_board.py):

```bash
cmake -S hil -B hil/build && cmake --build hil/build
python3 examples/61_secure_bus_board.py                       # virtual part

python3 examples/61_secure_bus_board.py --provision           # new key -> firmware/include/part_key_local.h
pio run -d hil/securebus/examples/firmware -e esp32dev -t upload
python3 examples/61_secure_bus_board.py --port /dev/ttyUSB0   # the board
```

The committed `firmware/include/part_key.h` is a **demo key** shared by every default build —
development only. `--provision` creates a random bus master key and part identity, writes the
part key to the git-ignored `part_key_local.h` and keeps the controller's secrets in
`~/.vbrobot/securebus-part.json` (mode 0600).

Part nonces must never repeat. The firmware mixes a boot counter in EEPROM, timing jitter, ADC
noise and, on ESP32, the hardware RNG. Use a true random generator in production hardware.

## Use in your firmware / Dùng trong firmware của bạn

```ini
build_flags = -Ipath/to/securebus/include -Lpath/to/securebus/lib/esp32 -lvbsb
```

```c
#include "vbsb/secure_bus.h"
vbsb_link link;
vbsb_init(&link, MY_ADDR, PART_KEY, 8, 1024, 3, 0);   /* tag 8 B, loss window, trip after 3 */
vbsb_join(&link, fresh_nonce, frame, sizeof frame, &len);   /* send; then vbsb_keys() on KEYS */
vbsb_open(&link, rx, rx_len, &payload, &plen);              /* VBSB_OK or an error, never a forged payload */
vbsb_seal(&link, data, n, frame, sizeof frame, &len);
```

## License / Giấy phép

`include/` and `lib/` are part of the vbrobot-core binary distribution, under the
[VBrobot Core Binary License 1.0](LICENSE) (VBGroup): free to use for simulation and
hardware-in-the-loop development, redistribution unmodified, no reverse engineering. It does not
authorize operating physical actuators. The examples in `examples/` are Apache-2.0.
