# VBrobot integration examples / Ví dụ tích hợp

61 runnable, self-checking examples that integrate the **compiled VBrobot core**
(`vbrobot-core`, import `vbrobot`) with the open **Community SDK**
(`vbrobot_community`) for every robot profile, including 26- and 42-DOF full-size humanoids,
plus 3D physics simulation with real robot models and hardware-in-the-loop (HIL) controller testing. Simulation only —
`physical_release_allowed` is always `false`.

61 ví dụ chạy được, tự kiểm tra kết quả, tích hợp **lõi VBrobot đã biên dịch** với
**Community SDK** mã nguồn mở cho đủ 7 profile robot, gồm robot hình người 26 và 42 bậc, cùng mô phỏng vật lý 3D
và thử nghiệm bộ điều khiển phần cứng trong vòng lặp (HIL). Chỉ dùng cho mô phỏng.

## Run / Chạy

```bash
python3 -m pip install ./sdk mujoco==3.3.7 pillow imageio imageio-ffmpeg vbrobot-core==1.5.1 \
  --find-links https://github.com/nguyenthanhhoan/vbrobot-community/releases/expanded_assets/core-v1.5.1
python3 examples/01_industrial_pick_and_place.py      # one example
python3 -m unittest discover -s tests/examples -v      # all 61 (as CI does)
```

Every example prints a JSON summary and ends with `RESULT: OK`; a failed
self-check exits non-zero. Mỗi ví dụ in tóm tắt JSON và kết thúc bằng `RESULT: OK`.

## How the integration works / Cách tích hợp

[`bridge.py`](bridge.py) connects the two layers. Each control step:

1. your controller proposes joint velocities;
2. the bridge predicts the next joint positions;
3. **vbrobot-core** `Fleet.heartbeat` + `Fleet.submit` check limits and the watchdog;
4. only if accepted, the community `Sandbox` moves one 20 ms tick.

Any rejection latches STOP in both layers (`CellStopped`). Device descriptors
are parsed by the core `Registry`, so limits come from one source.

### SILSDK examples (31–35) / Ví dụ SILSDK

[`sil_bridge.py`](sil_bridge.py) puts the core **`SILSDK`** command session in
front of the cell (needs `vbrobot-core` ≥ 1.1.0):

1. `create_sil_guardian(permit=...)` starts an in-process SIL Guardian; its
   permit is "the core Fleet is not STOPPED" plus an optional check (light curtain);
2. `SILSDK(guardian, SDKConfig(authority_id)).open()` opens one command session;
3. every command is an envelope (session, authority, exact next sequence, TTL,
   payload SHA-256) passed to `dispatch`, whose handler drives the `Cell`;
4. a Fleet STOP, a permit denial, `trip()` or a handler fault stops every layer —
   permanently; recovery is a reviewed, denied report plus a brand-new session.

`sil_bridge.py` đặt phiên lệnh **SILSDK** của lõi trước `Cell`: lệnh phải đúng
session, authority, số thứ tự kế tiếp, còn hạn và đúng SHA-256; mọi STOP là vĩnh viễn.

### Physics and HIL examples (39–43) / Ví dụ vật lý và HIL

[`physics_bridge.py`](physics_bridge.py) uses the core module **`vbrobot.physics`**
(`vbrobot-core` ≥ 1.2.0 and `pip install mujoco`): `robot_model()` builds the
physical robot (masses, geometry, friction, geared motors), `PhysicsSim` runs it
with motor, servo and sensor models and a latched safety STOP, and `HilBridge`
closes the loop with a controller device over the [HIL protocol](../hil/PROTOCOL.md).
The device is the C virtual MCU (`cmake -S hil -B hil/build`) — the same code
flashed to ESP32 / STM32 / Arduino / RP2040 — or the Python client for Raspberry
Pi / Jetson. A real board only swaps the transport; see [`hil/README.md`](../hil/README.md).

`physics_bridge.py` dùng module **`vbrobot.physics`** của lõi: dựng robot vật lý,
mô phỏng động cơ/cảm biến/STOP an toàn, và chạy bộ điều khiển trên thiết bị
(MCU ảo hoặc bo mạch thật ESP32/STM32/Arduino/RP2040, Raspberry Pi/Jetson) trong vòng kín.

### 3D examples (44–49) / Ví dụ 3D

[`view3d.py`](view3d.py) adds the 3D view of the core (`Renderer3D`, `Recorder`,
`open_viewer`): every 3D example writes a video to `vbrobot-3d/` (`.mp4` with
`pip install imageio imageio-ffmpeg`, otherwise `.gif` with `pip install pillow`),
or opens the live 3D window with `--view` (`mjpython` on macOS). The HIL examples
47–49 run the sample controllers of [`hil/c/vbhil_apps.c`](../hil/c/vbhil_apps.c) on the
virtual MCU, or on a real board with `--port /dev/ttyUSB0 --board esp32` / `--udp HOST:PORT`.

```bash
python3 examples/47_hil_3d_quadruped_crawl.py                    # video
mjpython examples/47_hil_3d_quadruped_crawl.py --view            # live window (macOS)
python3 examples/47_hil_3d_quadruped_crawl.py --port /dev/ttyUSB0 --board esp32
```

`view3d.py` thêm hiển thị 3D: mỗi ví dụ xuất video vào `vbrobot-3d/` hoặc mở cửa sổ 3D
trực tiếp với `--view`; ví dụ 47–49 chạy bộ điều khiển mẫu trên MCU ảo hoặc bo mạch thật.

### Real robot models (50–55) / Mô hình robot thật

[`real_models.py`](real_models.py) loads the real robots bundled in [`models/`](../models)
-- Unitree Go2 and H1, Universal Robots UR5e, Franka Emika Panda, PAL TIAGo, from
MuJoCo Menagerie with their licenses (see [`models/README.md`](../models/README.md)) --
with `import_model()` of `vbrobot-core` ≥ 1.3.0. Each folder's `vbrobot.json` names
the driven joints in controller order, speeds, contact bodies, home pose and the
sample controller (`walk4`, `balance`, `pick`, `push`, `drive` in
[`hil/c/vbhil_apps.c`](../hil/c/vbhil_apps.c)).

```bash
python3 examples/51_hil_real_quadruped_trot.py                   # virtual MCU, video
python3 examples/53_hil_real_arm_pick_place.py --port /dev/ttyACM0 --board pico
```

Ví dụ 50–55 dùng mô hình robot thật (lưới 3D, khối lượng, quán tính, giới hạn khớp do
hãng công bố) trong `models/`, nạp bằng `import_model()`; bộ điều khiển mẫu chạy trên MCU
ảo hoặc bo mạch thật.

### Secure bus on a board (61) / Bus bảo mật trên board

Example [61](61_secure_bus_board.py) drives a joint part through the compiled secure-bus library
in [`hil/securebus`](../hil/securebus/README.md): the part firmware for ESP32, STM32, Arduino and
RP2040, or the same code as `virtual_part` (built with `cmake -S hil -B hil/build`). The controller
is `vbrobot.securelink.BusController`; replayed and forged frames are dropped, a flood trips the
part, which holds its joint and rejoins.

```bash
python3 examples/61_secure_bus_board.py                          # virtual part
python3 examples/61_secure_bus_board.py --provision              # key for a real board, then flash
python3 examples/61_secure_bus_board.py --port /dev/ttyUSB0
```

## Catalogue / Danh mục


### Secure link (56–59) / Giao tiếp bảo mật

[`secure_bridge.py`](secure_bridge.py) uses the core module **`vbrobot.securelink`**
(`vbrobot-core` ≥ 1.4.0, which installs `cryptography`), three layers on standard
cryptography over the transports robots already use — no new hardware:

* **identity ledger** (`TrustLedger`): a simple permissioned hash chain; each block is
  signed by k of n authorities; robot / centre ids (`vbr1-…`, `vbc1-…`) are the hash of
  their public key, every part gets a `vbp1-…` id; revocation is a new block;
* **sessions** (`SecureEndpoint` → `SecureChannel`): robot ↔ robot and robot ↔ centre,
  signed X25519 handshake checked against the ledger, ChaCha20-Poly1305 frames with replay
  protection — over UDP, TCP, MQTT or ROS 2 / DDS payloads;
* **part bus** (`BusController` / `BusPart`): the parts of one robot, keyed BLAKE2s tags,
  a key per part, counters and a trip to the safe state — microseconds per frame, over
  CAN FD, UART / RS-485, SPI or Ethernet.

```bash
python3 examples/57_secure_robot_centre_udp.py                   # centre + 3 robots, attacker on the network
python3 examples/59_secure_hil_quadruped_stop.py                 # Go2 in 3D, forged vs signed STOP
```

Ví dụ 56–59 dùng module **`vbrobot.securelink`**: sổ định danh dạng chuỗi khối đơn giản (mỗi
robot, trung tâm, bộ phận có định danh duy nhất), phiên mã hoá robot–robot và robot–trung tâm,
bus bộ phận nhanh cho vòng điều khiển; mỗi ví dụ thử các kiểu tấn công và kiểm tra chúng bị chặn.

### Distributed HIL (60) / HIL đa vi xử lý

Example [60](60_distributed_hil.py) uses Core 1.5.0. Configure a `RobotPartition`
per robot and one `Processor` per HIL link. Motion processors own disjoint joints.
Observation processors receive data and acknowledge the tick. A fault, deadline
miss or central reviewer veto stops the simulated fleet.
Core 1.5.1 adds `run()` / `report()` with per-link statistics and splits robots with
more than 64 joints across several processors.

```bash
python3 examples/60_distributed_hil.py
python3 examples/60_distributed_hil.py --robots 2
python3 examples/60_distributed_hil.py --mono
python3 examples/60_distributed_hil.py --robots 2 --mcu-program hil/build/virtual_mcu
```

Mỗi nhóm vi xử lý nhận cấu hình khớp và dữ liệu riêng. `--mono` phục vụ robot
một vi xử lý. Xem [hướng dẫn chi tiết](https://nguyenthanhhoan.github.io/vbrobot-community/vi/docs/#distributed-hil).


| # | Profile | Example / Ví dụ |
|---|---|---|
| [01](01_industrial_pick_and_place.py) | `industrial-6` | Pick-and-place with cycle time — Gắp–đặt và đo thời gian chu kỳ |
| [02](02_industrial_welding_weave.py) | `industrial-6` | Welding seam with weave, CSV log — Hàn đường với dao động weave, xuất CSV |
| [03](03_industrial_teach_and_replay.py) | `industrial-6` | Teach points and replay a program — Dạy điểm (teach) và phát lại chương trình |
| [04](04_industrial_safety_zone.py) | `industrial-6` | Keep-out zone plus the core limit gate — Vùng cấm và cổng giới hạn của lõi |
| [05](05_industrial_machine_tending.py) | `industrial-6` | CNC machine tending with shift KPIs — Phục vụ máy CNC và báo cáo KPI ca |
| [06](06_industrial_inspection_scan.py) | `industrial-6` | Camera inspection poses — Kiểm tra bằng camera tại các tư thế |
| [07](07_linear_gantry_pick_place.py) | `linear-3` | Gantry pick-and-place with safe Z — Gantry gắp–đặt với độ cao Z an toàn |
| [08](08_linear_palletizing.py) | `linear-3` | Grid palletizing, layer by layer — Xếp pallet theo lưới và lớp |
| [09](09_linear_3d_print_layers.py) | `linear-3` | 3D-printer style layered toolpath — Đường chạy in 3D theo lớp |
| [10](10_linear_cnc_contour.py) | `linear-3` | CNC circular interpolation and contour error — Nội suy cung tròn CNC và sai số biên dạng |
| [11](11_linear_raster_scan.py) | `linear-3` | Raster scan with coverage map — Quét raster và bản đồ phủ |
| [12](12_mobile_odometry_square.py) | `mobile` | Odometry square test — Chạy hình vuông và kiểm tra odometry |
| [13](13_mobile_waypoint_navigation.py) | `mobile` | Waypoint navigation — Điều hướng qua các điểm mốc |
| [14](14_mobile_line_following.py) | `mobile` | PD line follower with gain sweep — Dò line PD và tự quét hệ số |
| [15](15_mobile_warehouse_delivery.py) | `mobile` | Warehouse order delivery — Giao hàng trong kho |
| [16](16_mobile_obstacle_stop.py) | `mobile` | Slow-down and e-stop on obstacles — Giảm tốc và dừng khẩn khi gặp vật cản |
| [17](17_quadruped_stand_sit.py) | `quadruped` | Lie / stand / sit posture sequence — Chuỗi tư thế nằm–đứng–ngồi |
| [18](18_quadruped_trot_gait.py) | `quadruped` | Trot gait (diagonal pairs) — Dáng đi trot (cặp chân chéo) |
| [19](19_quadruped_crawl_gait.py) | `quadruped` | Statically stable crawl gait — Dáng bò ổn định tĩnh |
| [20](20_quadruped_slope_balance.py) | `quadruped` | Level the body on a slope — Cân bằng thân trên dốc |
| [21](21_humanoid_wave.py) | `humanoid` | Greeting: turn head, raise arm, wave — Chào hỏi: quay đầu, giơ tay, vẫy |
| [22](22_humanoid_squat.py) | `humanoid` | Squats with an upright torso — Squat giữ thân thẳng |
| [23](23_humanoid_walk_in_place.py) | `humanoid` | Walking in place with arm swing — Đi bộ tại chỗ, tay vung ngược |
| [24](24_humanoid_gesture_library.py) | `humanoid` | Data-driven gesture library — Thư viện cử chỉ dạng dữ liệu |
| [25](25_fleet_mixed_cell.py) | `multi` | AGV + gantry + arm work cell — Ô làm việc AGV + gantry + tay máy |
| [26](26_registry_task_assignment.py) | `multi` | Capability-based task assignment — Phân công việc theo năng lực (Registry) |
| [27](27_watchdog_heartbeat_loss.py) | `multi` | Watchdog: jitter and heartbeat loss — Watchdog: trễ mạng và mất heartbeat |
| [28](28_telemetry_http_bridge.py) | `multi` | Telemetry HTTP bridge for dashboards — Cầu telemetry HTTP cho dashboard |
| [29](29_kpi_csv_report.py) | `multi` | KPI benchmark and CSV for every profile — Benchmark KPI và CSV cho mọi profile |
| [30](30_regression_tests.py) | `multi` | unittest regression suite — Bộ test hồi quy unittest |
| [31](31_sil_command_session.py) | `industrial-6` | SILSDK: admitted command session — SILSDK: phiên lệnh có kiểm soát |
| [32](32_sil_light_curtain_estop.py) | `linear-3` | SILSDK: light curtain trips the Guardian — SILSDK: rèm an toàn dừng Guardian |
| [33](33_sil_observability_evidence.py) | `mobile` | SILSDK: observability and tamper-evident evidence — SILSDK: giám sát và bằng chứng chống sửa |
| [34](34_sil_fault_recovery_review.py) | `quadruped` | SILSDK: controller fault and recovery review — SILSDK: lỗi bộ điều khiển và xét phục hồi |
| [35](35_sil_two_zone_fleet.py) | `multi` | SILSDK: two safety zones, cascading watchdog — SILSDK: hai vùng an toàn, watchdog dây chuyền |
| [36](36_humanoid26_walking_gait.py) | `humanoid-26` | Full-size humanoid walking gait, 26 DOF — Dáng đi bộ robot hình người 26 bậc |
| [37](37_humanoid26_box_lift.py) | `humanoid-26` | Squat-lift a box, centre of mass over the feet — Squat bê thùng, giữ trọng tâm trên bàn chân |
| [38](38_humanoid42_dexterous_grasp.py) | `humanoid-42` | Dexterous hands: grasp library through SILSDK — Bàn tay khéo léo: thư viện kiểu cầm qua SILSDK |
| [39](39_physics_arm_payload.py) | `industrial-6` | Physics: arm payload, torque = m·g·r — Vật lý: tay máy mang tải, mô-men = m·g·r |
| [40](40_physics_quadruped_stance.py) | `quadruped` | Physics: quadruped stance and foot contact forces — Vật lý: robot 4 chân đứng, ngồi, lực tiếp xúc bàn chân |
| [41](41_hil_arm_torque_control.py) | `industrial-6` | HIL: a controller board drives the arm in torque mode — HIL: bo vi xử lý điều khiển mô-men tay máy |
| [42](42_hil_fault_injection.py) | `industrial-6` | HIL: lossy link and an unplugged controller — HIL: đường truyền nhiễu, rút dây bộ điều khiển |
| [43](43_hil_humanoid42_test_stand.py) | `humanoid-42` | HIL: 42-joint humanoid on a test stand — HIL: robot hình người 42 khớp trên giá thử |
| [44](44_3d_robot_gallery.py) | `multi` | 3D: seven robots of five types on a physical floor — 3D: 7 robot, 5 loại đứng trên sàn vật lý |
| [45](45_3d_humanoid_squat_wave.py) | `humanoid-26` | 3D: free-standing humanoid squats and waves — 3D: robot hình người tự đứng, ngồi xổm và vẫy tay |
| [46](46_3d_gantry_drawing.py) | `linear-3` | 3D: 3-axis gantry draws a rectangle and a circle — 3D: gantry 3 trục vẽ hình chữ nhật và đường tròn |
| [47](47_hil_3d_quadruped_crawl.py) | `quadruped` | HIL 3D: crawl gait on the board walks the 3D quadruped — HIL 3D: dáng bò chạy trên board, robot 4 chân đi trong 3D |
| [48](48_hil_3d_mobile_square.py) | `mobile` | HIL 3D: the board drives a square on its gyro alone — HIL 3D: board lái xe hình vuông chỉ bằng con quay |
| [49](49_hil_3d_arm_sweep.py) | `industrial-6` | HIL 3D: the board makes the arm sweep a box across the floor — HIL 3D: board điều khiển tay máy gạt hộp trên sàn |
| [50](50_real3d_robot_gallery.py) | `multi` | Gallery of five real robots in 3D — Thư viện 5 robot thật dạng 3D |
| [51](51_hil_real_quadruped_trot.py) | `quadruped` | HIL: the real Go2 trots — HIL: Go2 thật chạy nước kiệu |
| [52](52_hil_real_humanoid_balance.py) | `humanoid` | HIL: the real H1 balances, takes a shove, squats — HIL: H1 thật giữ thăng bằng, chịu đẩy, ngồi xổm |
| [53](53_hil_real_arm_pick_place.py) | `industrial-6` | HIL: the real Franka Panda picks and places a cube — HIL: Franka Panda thật gắp và đặt khối hộp |
| [54](54_hil_real_arm_push.py) | `industrial-6` | HIL: the real UR5e pushes a box across the floor — HIL: UR5e thật đẩy hộp trên sàn |
| [55](55_hil_real_mobile_square.py) | `mobile` | HIL: the real TIAGo drives a gyro square — HIL: TIAGo thật chạy hình vuông theo gyro |
| [56](56_secure_identity_ledger.py) | `multi` | Secure link: identity ledger of a robot network — Bảo mật: sổ định danh robot dạng chuỗi khối |
| [57](57_secure_robot_centre_udp.py) | `multi` | Secure link: centre and robots over UDP under attack — Bảo mật: trung tâm – robot qua UDP có kẻ tấn công |
| [58](58_secure_part_bus_quadruped.py) | `quadruped` | Secure link: a quadruped's part bus at 1 kHz — Bảo mật: bus bộ phận của robot 4 chân ở 1 kHz |
| [59](59_secure_hil_quadruped_stop.py) | `quadruped` | Secure link + HIL: the Go2 ignores forged STOPs, obeys the signed one — Bảo mật + HIL: Go2 bỏ qua STOP giả, dừng theo STOP có xác thực |
| [60](60_distributed_hil.py) | `multi` | Multi-processor HIL for one or more robots — HIL đa vi xử lý cho một hoặc nhiều robot |
| [61](61_secure_bus_board.py) | `industrial-6` | Secure bus on a board: a joint driven over an authenticated serial link — Bus bảo mật trên board: điều khiển khớp qua serial có xác thực |

Machine-readable catalogue: [`catalog.json`](catalog.json) (used by the website).
