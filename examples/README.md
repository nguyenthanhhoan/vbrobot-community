# VBrobot integration examples / Ví dụ tích hợp

30 runnable, self-checking examples that integrate the **compiled VBrobot core**
(`vbrobot-core`, import `vbrobot`) with the open **Community SDK**
(`vbrobot_community`) for every robot profile. Simulation only —
`physical_release_allowed` is always `false`.

30 ví dụ chạy được, tự kiểm tra kết quả, tích hợp **lõi VBrobot đã biên dịch** với
**Community SDK** mã nguồn mở cho đủ 5 loại robot. Chỉ dùng cho mô phỏng.

## Run / Chạy

```bash
python3 -m pip install ./sdk vbrobot-core==1.0.0 \
  --find-links https://github.com/nguyenthanhhoan/vbrobot-community/releases/expanded_assets/core-v1.0.0
python3 examples/01_industrial_pick_and_place.py      # one example
python3 -m unittest discover -s tests/examples -v      # all 30 (as CI does)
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

## Catalogue / Danh mục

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

Machine-readable catalogue: [`catalog.json`](catalog.json) (used by the website).
