"""Bilingual website copy and guide content (data only, no SDK imports)."""

REPO = "https://github.com/nguyenthanhhoan/vbrobot-community"
CORE_VERSION = "1.5.1"
CORE_RELEASE = f"{REPO}/releases/tag/core-v{CORE_VERSION}"
CORE_ASSETS = f"{REPO}/releases/expanded_assets/core-v{CORE_VERSION}"
CORE_INSTALL = f"vbrobot-core=={CORE_VERSION} --find-links {CORE_ASSETS}"
INSTALL = f'python3 -m pip install "git+{REPO}.git#subdirectory=sdk"'
PROFILE_NAMES = ("industrial-6", "linear-3", "mobile", "quadruped", "humanoid", "humanoid-26", "humanoid-42")

UI = {
    "vi": {
        "nav": ["Mô phỏng", "Hướng dẫn", "Ví dụ", "Plugin", "API", "Đóng góp"],
        "tagline": "SDK robot cộng đồng · mô phỏng SIL",
        "hero_kicker": "Community SDK 0.1.0 · Apache-2.0",
        "hero_title": "Phát triển phần mềm robot cùng cộng đồng — an toàn trong mô phỏng",
        "hero_body": "Viết plugin bằng Python, thử trên 7 profile robot giả lập (gồm robot hình người 26 và 42 bậc) và mô phỏng vật lý 3D, chạy bộ điều khiển trên vi điều khiển thật (HIL), kiểm thử tự động bằng CI và chia sẻ lại cho cộng đồng. Lõi VBrobot được phân phối dạng biên dịch; lớp SDK mở hoàn toàn để bạn mở rộng.",
        "cta_start": "Bắt đầu trong 5 phút",
        "cta_sim": "Xem mô phỏng",
        "stats": [("7", "profile robot"), ("102", "khớp mô phỏng"), ("3", "quyền plugin"), ("60", "ví dụ tích hợp")],
        "profiles_title": "Năm loại robot, một API",
        "profiles_body": "Cùng một plugin chạy được trên mọi profile. Chọn một robot để mở trình mô phỏng tương tác.",
        "open_sim": "Mở mô phỏng",
        "arch_title": "Kiến trúc: lõi đóng, SDK mở",
        "arch_body": "Phần công nghệ cốt lõi được giữ riêng và chỉ phân phối dạng nhị phân đã biên dịch. Mọi thứ người dùng cần để phát triển — giao diện plugin, quyền, profile, telemetry, CLI, công cụ kiểm thử — là mã nguồn mở, đọc và sửa được.",
        "layers": [
            ("Lõi VBrobot", "Biên dịch · mã đóng", "Gói vbrobot-core: chỉ phát hành wheel nhị phân (hiện có Linux x86_64/aarch64 và macOS Intel/Apple Silicon, Python 3.10–3.12), không công bố mã nguồn, không nằm trong mã của repository cộng đồng."),
            ("Community SDK", "Mã mở · Apache-2.0", "API plugin, khai báo quyền, profile giả lập, telemetry, sandbox SIL, CLI và bộ kiểm thử — bạn đọc, sửa và mở rộng được."),
            ("Plugin cộng đồng", "Mã mở · do bạn viết", "Thuật toán, công cụ giám sát và bảng điều khiển do cộng đồng đóng góp qua Pull Request và CI."),
        ],
        "features_title": "Những gì bạn có",
        "features": [
            ("Sandbox SIL xác định", "Bước thời gian ảo 20 ms, cùng seed cho cùng kết quả — dễ tái hiện lỗi."),
            ("Quyền mặc định từ chối", "Plugin chỉ dùng quyền đã khai báo: read_telemetry, plan_motion, ui_panel."),
            ("Giới hạn chuyển động", "Mọi lệnh vận tốc được kiểm tra theo max_velocity và giới hạn vị trí từng khớp."),
            ("STOP một chiều", "Khi STOP được khoá, phiên mô phỏng không thể chạy lại — giống quy tắc an toàn thật."),
            ("CLI đầy đủ", "new-plugin, validate, test, run — báo cáo JSON đọc được bằng máy."),
            ("CI cho mọi PR", "GitHub Actions kiểm thử SDK và từng plugin trên 7 profile × 3 phiên bản Python."),
        ],
        "quick_title": "Bắt đầu nhanh",
        "quick_body": "Yêu cầu Python 3.10+. Nên dùng môi trường ảo.",
        "quick_steps": ["Cài SDK", "Tạo plugin", "Kiểm tra & chạy thử"],
        "trust_note": "--trust-local chạy plugin với quyền người dùng của bạn và không phải ranh giới bảo mật. Chỉ dùng với mã bạn đã đọc và tin cậy; mặc định SDK từ chối thực thi.",
        "catalog_title": "Danh mục plugin",
        "catalog_body": "Sinh tự động từ manifest trong thư mục plugins/. Có mặt trong danh mục không có nghĩa là đã được chứng nhận an toàn.",
        "search": "Tìm plugin", "all": "Tất cả quyền", "source": "Mã nguồn",
        "workflow_title": "Từ ý tưởng đến cộng đồng",
        "workflow": [("Fork", "Sao chép repository"), ("Phát triển", "Viết plugin + test-vector"), ("Kiểm thử", "validate · run 7 profile"),
                     ("Pull Request", "Mô tả thay đổi"), ("CI + Review", "Tự động + chủ dự án"), ("Phát hành", "Lên danh mục website")],
        "guide_cta": "Đọc hướng dẫn chi tiết",
        "community_title": "Tham gia cộng đồng",
        "community_body": "Hỏi đáp, đề xuất tính năng, báo lỗi hoặc khoe plugin của bạn.",
        "discussions": "Thảo luận", "issues": "Báo lỗi / đề xuất", "contribute": "Hướng dẫn đóng góp",
        "safety": "Chỉ mô phỏng · không điều khiển phần cứng thật · physical_release_allowed = false",
        "footer_note": "VBrobot Community — dự án mã mở cho học tập, nghiên cứu và phát triển robot.",
        "sim_title": "Trình mô phỏng robot",
        "sim_body": "Mô hình JavaScript minh hoạ chạy trong trình duyệt, dùng đúng giới hạn khớp của SDK và quy tắc STOP một chiều. Đây không phải SDK thật — để có kết quả chính thức, chạy lệnh CLI bên dưới.",
        "play": "Chạy", "pause": "Tạm dừng", "stop": "STOP", "reset": "Phiên mới", "violate": "Gửi lệnh vượt giới hạn",
        "record": "Ghi clip 8 giây", "rate": "Tốc độ phát",
        "joints": "Khớp", "range": "Phạm vi", "position": "Vị trí", "velocity": "Vận tốc", "limits": "Giới hạn",
        "log": "Nhật ký phiên", "cli_equiv": "Lệnh tương đương bằng SDK",
        "sim_help": [
            "STOP khoá phiên: nút Chạy bị vô hiệu cho tới khi tạo Phiên mới.",
            "“Gửi lệnh vượt giới hạn” mô phỏng plan_motion với vận tốc lớn hơn max_velocity: lệnh bị từ chối và phiên bị STOP, giống runner của SDK.",
            "Hàng tô màu là khớp gần chạm giới hạn vị trí hoặc vận tốc.",
            "Ghi clip dùng MediaRecorder của trình duyệt; tệp được tạo ngay trên máy bạn, không tải lên đâu cả.",
        ],
        "docs_title": "Hướng dẫn",
        "docs_body": "Từ cài đặt, tích hợp, phát triển, chạy thử, đánh giá đến nâng cấp và đóng góp lại cộng đồng — mỗi bước có ví dụ chạy được.",
        "on_page": "Trong trang này",
        "api_title": "Tài liệu API",
        "api_body": "Sinh tự động từ docstring của các module công khai trong Community SDK.",
        "contrib_title": "Đóng góp cho cộng đồng",
        "contrib_body": "Mọi đóng góp đi qua Pull Request, CI tự động và review của chủ dự án.",
        "checklist": "Checklist trước khi gửi PR",
        "checks": ["manifest.json hợp lệ (validate)", "Chạy thử trên đủ 7 profile, không có violations", "Có test-vector.json và README.md",
                   "Chỉ khai báo quyền thật sự cần", "Không chứa mã, khoá hay dữ liệu private", "Không điều khiển phần cứng thật"],
        "copy": "Sao chép", "copied": "Đã chép",
        "ex_title": "60 ví dụ tích hợp SDK",
        "ex_body": "Code mẫu chạy được cho bài toán thực tế trên đủ 5 loại robot: lõi VBrobot đã biên dịch (vbrobot-core) kiểm soát lệnh, giới hạn và watchdog; Community SDK mô phỏng chuyển động. Mỗi ví dụ tự kiểm tra kết quả và được CI chạy lại ở mọi thay đổi.",
        "ex_run_title": "Chạy ví dụ",
        "ex_run_body": "Cần Python 3.10–3.12 và wheel vbrobot-core (Linux x86_64/aarch64, macOS Intel/Apple Silicon). Mỗi ví dụ in bản tóm tắt JSON và kết thúc bằng RESULT: OK.",
        "ex_how_title": "Cách tích hợp hoạt động",
        "ex_how_body": "Mọi ví dụ dùng chung module bridge.py, ghép hai lớp SDK theo một vòng điều khiển 20 ms:",
        "ex_how_steps": [("Bộ điều khiển của bạn", "Đề xuất vận tốc khớp cho bước kế tiếp."),
                         ("Dự đoán vị trí", "bridge tính vị trí khớp sau 20 ms."),
                         ("Cổng lệnh vbrobot-core", "Fleet.heartbeat + Fleet.submit kiểm tra giới hạn và watchdog."),
                         ("Mô phỏng", "Chỉ khi được chấp nhận, Sandbox mới chạy một bước."),
                         ("STOP chốt", "Bất kỳ từ chối nào cũng khoá STOP ở cả hai lớp.")],
        "ex_bridge_show": "Xem toàn bộ examples/bridge.py",
        "ex_catalog_title": "Danh mục ví dụ",
        "ex_search": "Tìm ví dụ", "ex_all": "Tất cả loại robot", "ex_multi": "Đội robot / tích hợp",
        "ex_sil_title": "Ví dụ SILSDK (31–35)",
        "ex_sil_body": "Từ vbrobot-core 1.1.0, create_sil_guardian() cho phép dùng SILSDK — phiên lệnh có kiểm soát của lõi — trực tiếp từ wheel biên dịch. Module sil_bridge.py đặt phiên lệnh này trước Cell:",
        "ex_sil_steps": [("Guardian SIL", "create_sil_guardian(permit=...) chạy trong tiến trình; permit = Fleet chưa STOP và rèm an toàn còn thông."),
                         ("Mở phiên", "SILSDK(guardian, SDKConfig(authority)).open() tạo một phiên lệnh duy nhất."),
                         ("Phong bì lệnh", "Mỗi lệnh có session, authority, số thứ tự kế tiếp, TTL và SHA-256 của payload."),
                         ("dispatch", "Chỉ lệnh hợp lệ mới tới handler điều khiển Cell; lệnh phát lại hoặc bị sửa đều bị từ chối."),
                         ("STOP vĩnh viễn", "Fleet STOP, permit từ chối, trip() hay lỗi handler dừng mọi lớp; phục hồi = phiên mới.")],
        "ex_sil_show": "Xem toàn bộ examples/sil_bridge.py",
        "ex_hil_title": "Mô phỏng vật lý 3D và HIL",
        "ex_hil_body": "Từ vbrobot-core 1.2.0, module vbrobot.physics mô phỏng robot 3D bằng MuJoCo với khối lượng, kích thước, ma sát, va chạm và động cơ có hộp số — xem trực tiếp hoặc xuất video (44–49), kể cả mô hình robot thật Unitree Go2, H1, UR5e, Franka Panda, TIAGo nạp bằng import_model() của 1.3.0 (50–55) — rồi chạy bộ điều khiển trên vi xử lý thật hoặc MCU ảo trong vòng kín (hardware-in-the-loop):",
        "ex_hil_steps": [("Mô hình vật lý", "robot_model() dựng robot: khối lượng, hình học, ma sát, động cơ (hộp số, giới hạn dòng, đường mô-men–tốc độ)."),
                         ("PhysicsSim", "Servo vị trí/vận tốc/mô-men, cảm biến có lượng tử hoá encoder, độ rơ, nhiễu, IMU, lực tiếp xúc; STOP an toàn chốt."),
                         ("Giao thức HIL", "Khung COBS + CRC-32C qua UART/USB, UDP, TCP; HELLO → CONFIG → READY rồi SENSOR(k) ↔ COMMAND(k)."),
                         ("Thiết bị", "ESP32, STM32, Arduino, RP2040 (firmware PlatformIO), Raspberry Pi/Jetson (client Python) hoặc MCU ảo C99 trên PC."),
                         ("An toàn", "Lỡ lệnh liên tiếp, mất kết nối, lệnh sai, quá tốc, va chạm → STOP, drive phanh; không điều khiển phần cứng thật.")],
        "ex_hil_show": "Xem toàn bộ examples/physics_bridge.py",
        "ex_featured_title": "Một ví dụ đầy đủ",
        "ex_featured_body": "Ví dụ 01 — chu trình gắp–đặt trên robot công nghiệp 6 trục, có đo thời gian chu kỳ và tự kiểm tra:",
        "ex_home_title": "60 ví dụ tích hợp thực tế",
        "ex_home_body": "Gắp–đặt, hàn, xếp pallet, in 3D, điều hướng AGV, dáng đi robot bốn chân, cử chỉ robot hình người, robot hình người 26/42 bậc đi bộ, bê thùng, cầm nắm, watchdog, telemetry HTTP, KPI, test hồi quy và phiên lệnh SILSDK — dùng lõi biên dịch và SDK mở.",
        "ex_home_cta": "Xem 60 ví dụ",
        "lang_name": "Tiếng Việt", "skip": "Bỏ qua tới nội dung", "menu": "Menu",
    },
    "en": {
        "nav": ["Simulator", "Guides", "Examples", "Plugins", "API", "Contribute"],
        "tagline": "Community robotics SDK · SIL simulation",
        "hero_kicker": "Community SDK 0.1.0 · Apache-2.0",
        "hero_title": "Build robot software with the community — safely in simulation",
        "hero_body": "Write Python plugins, try them on seven simulated robot profiles (including 26- and 42-DOF humanoids) and in 3D physics, run controllers on real microcontrollers (HIL), test automatically in CI and share them back. The VBrobot core ships compiled; the SDK layer is fully open for you to extend.",
        "cta_start": "Start in 5 minutes",
        "cta_sim": "Open the simulator",
        "stats": [("7", "robot profiles"), ("102", "simulated joints"), ("3", "plugin capabilities"), ("60", "integration examples")],
        "profiles_title": "Five robot types, one API",
        "profiles_body": "The same plugin runs on every profile. Pick a robot to open the interactive simulator.",
        "open_sim": "Open simulator",
        "arch_title": "Architecture: closed core, open SDK",
        "arch_body": "The core technology is kept private and distributed only as compiled binaries. Everything you need to build — plugin interfaces, capabilities, profiles, telemetry, CLI and test tools — is open source you can read and change.",
        "layers": [
            ("VBrobot core", "Compiled · closed source", "The vbrobot-core package: binary wheels only (currently Linux x86_64/aarch64 and Intel/Apple Silicon macOS, Python 3.10–3.12); source is not published and is not part of the community repository's code."),
            ("Community SDK", "Open · Apache-2.0", "Plugin API, capability declarations, simulated profiles, telemetry, SIL sandbox, CLI and test kit — readable and extensible."),
            ("Community plugins", "Open · written by you", "Algorithms, monitors and dashboards contributed by the community through pull requests and CI."),
        ],
        "features_title": "What you get",
        "features": [
            ("Deterministic SIL sandbox", "20 ms virtual ticks; the same seed gives the same result, so bugs reproduce."),
            ("Deny-by-default capabilities", "Plugins only use what they declare: read_telemetry, plan_motion, ui_panel."),
            ("Motion limits", "Every velocity command is checked against per-joint max_velocity and position limits."),
            ("Latched STOP", "Once STOP latches, the simulation session cannot resume — just like a real safety rule."),
            ("Complete CLI", "new-plugin, validate, test, run — with machine-readable JSON reports."),
            ("CI on every PR", "GitHub Actions tests the SDK and each plugin on 7 profiles × 3 Python versions."),
        ],
        "quick_title": "Quick start",
        "quick_body": "Requires Python 3.10+. A virtual environment is recommended.",
        "quick_steps": ["Install the SDK", "Create a plugin", "Validate & run"],
        "trust_note": "--trust-local runs the plugin with your user permissions and is not a security boundary. Use it only for code you have read and trust; by default the SDK refuses execution.",
        "catalog_title": "Plugin catalog",
        "catalog_body": "Generated from manifests in plugins/. Being listed is not a security certification.",
        "search": "Search plugins", "all": "All capabilities", "source": "Source",
        "workflow_title": "From idea to community",
        "workflow": [("Fork", "Copy the repository"), ("Develop", "Plugin + test vector"), ("Test", "validate · run 7 profiles"),
                     ("Pull request", "Describe the change"), ("CI + review", "Automated + maintainer"), ("Release", "Listed on the website")],
        "guide_cta": "Read the full guide",
        "community_title": "Join the community",
        "community_body": "Ask questions, propose features, report bugs or show off your plugin.",
        "discussions": "Discussions", "issues": "Issues / proposals", "contribute": "Contribution guide",
        "safety": "Simulation only · no physical hardware control · physical_release_allowed = false",
        "footer_note": "VBrobot Community — an open project for robotics learning, research and development.",
        "sim_title": "Robot simulator",
        "sim_body": "An illustrative JavaScript model running in your browser, using the SDK's joint limits and latched-STOP rule. It is not the SDK itself — run the CLI command below for authoritative results.",
        "play": "Run", "pause": "Pause", "stop": "STOP", "reset": "New session", "violate": "Send over-limit command",
        "record": "Record 8 s clip", "rate": "Playback speed",
        "joints": "Joint", "range": "Range", "position": "Position", "velocity": "Velocity", "limits": "Limits",
        "log": "Session log", "cli_equiv": "Equivalent SDK command",
        "sim_help": [
            "STOP latches the session: Run stays disabled until you start a New session.",
            "“Send over-limit command” simulates plan_motion above max_velocity: it is rejected and the session stops, as in the SDK runner.",
            "Highlighted rows are joints close to a position or velocity limit.",
            "Clip recording uses the browser's MediaRecorder; the file is created on your machine and never uploaded.",
        ],
        "docs_title": "Guides",
        "docs_body": "From installation and integration to development, test runs, evaluation, upgrades and contributing back — each step with a runnable example.",
        "on_page": "On this page",
        "api_title": "API reference",
        "api_body": "Generated from the docstrings of the Community SDK's public modules.",
        "contrib_title": "Contribute to the community",
        "contrib_body": "Every contribution goes through a pull request, automated CI and maintainer review.",
        "checklist": "Checklist before opening a PR",
        "checks": ["manifest.json is valid (validate)", "Runs on all 7 profiles with no violations", "Includes test-vector.json and README.md",
                   "Declares only the capabilities it needs", "Contains no private code, keys or data", "Does not control physical hardware"],
        "copy": "Copy", "copied": "Copied",
        "ex_title": "60 SDK integration examples",
        "ex_body": "Runnable code for real-world tasks on all 5 robot types: the compiled VBrobot core (vbrobot-core) gates commands, limits and the watchdog; the Community SDK simulates motion. Every example checks its own result and CI re-runs all of them on every change.",
        "ex_run_title": "Run the examples",
        "ex_run_body": "Requires Python 3.10–3.12 and the vbrobot-core wheel (Linux x86_64/aarch64, Intel/Apple Silicon macOS). Each example prints a JSON summary and ends with RESULT: OK.",
        "ex_how_title": "How the integration works",
        "ex_how_body": "All examples share bridge.py, which joins the two SDK layers in a 20 ms control loop:",
        "ex_how_steps": [("Your controller", "Proposes joint velocities for the next step."),
                         ("Predict positions", "The bridge computes joint positions 20 ms ahead."),
                         ("vbrobot-core gate", "Fleet.heartbeat + Fleet.submit check limits and the watchdog."),
                         ("Simulate", "Only when accepted does the Sandbox advance one step."),
                         ("Latched STOP", "Any rejection latches STOP in both layers.")],
        "ex_bridge_show": "Show the full examples/bridge.py",
        "ex_catalog_title": "Example catalogue",
        "ex_search": "Search examples", "ex_all": "All robot types", "ex_multi": "Fleet / integration",
        "ex_sil_title": "SILSDK examples (31–35)",
        "ex_sil_body": "Since vbrobot-core 1.1.0, create_sil_guardian() makes SILSDK — the core's admitted command session — usable straight from the compiled wheels. sil_bridge.py puts that session in front of the Cell:",
        "ex_sil_steps": [("SIL Guardian", "create_sil_guardian(permit=...) runs in-process; permit = Fleet not STOPPED and light curtain clear."),
                         ("Open a session", "SILSDK(guardian, SDKConfig(authority)).open() opens exactly one command session."),
                         ("Command envelope", "Each command carries session, authority, the next sequence, a TTL and the payload SHA-256."),
                         ("dispatch", "Only admitted commands reach the handler that drives the Cell; replays and tampering are refused."),
                         ("Permanent STOP", "Fleet STOP, permit denial, trip() or a handler fault stops every layer; recovery = a new session.")],
        "ex_sil_show": "Show the full examples/sil_bridge.py",
        "ex_hil_title": "3D physics simulation and HIL",
        "ex_hil_body": "Since vbrobot-core 1.2.0, the vbrobot.physics module simulates robots in 3D with MuJoCo — mass, dimensions, friction, collisions and geared motors, shown live or exported as video (44–49), including the published models of real robots — Unitree Go2 and H1, UR5e, Franka Panda, TIAGo — loaded with import_model() of 1.3.0 (50–55) — and runs your controller on a real microcontroller or the virtual MCU in a closed loop (hardware-in-the-loop):",
        "ex_hil_steps": [("Physical model", "robot_model() builds the robot: masses, geometry, friction, motors (gear ratio, current limit, torque–speed curve)."),
                         ("PhysicsSim", "Position/velocity/torque servos, sensors with encoder quantisation, backlash, noise, IMU, contact forces; latched safety STOP."),
                         ("HIL protocol", "COBS + CRC-32C frames over UART/USB, UDP, TCP; HELLO → CONFIG → READY, then SENSOR(k) ↔ COMMAND(k)."),
                         ("Devices", "ESP32, STM32, Arduino, RP2040 (PlatformIO firmware), Raspberry Pi/Jetson (Python client) or the C99 virtual MCU on a PC."),
                         ("Safety", "Missed commands, lost link, bad commands, overspeed, collisions → STOP, drives brake; never drives real hardware.")],
        "ex_hil_show": "Show the full examples/physics_bridge.py",
        "ex_featured_title": "One complete example",
        "ex_featured_body": "Example 01 — a pick-and-place cycle on the industrial 6-axis arm with cycle-time reporting and self-checks:",
        "ex_home_title": "60 integration examples",
        "ex_home_body": "Pick-and-place, welding, palletizing, 3D printing, AGV navigation, quadruped gaits, humanoid gestures, 26/42-DOF humanoid walking, lifting and grasping, watchdog, HTTP telemetry, KPIs and regression tests — built on the compiled core and the open SDK.",
        "ex_home_cta": "Browse 60 examples",
        "lang_name": "English", "skip": "Skip to content", "menu": "Menu",
    },
}

# ---------------------------------------------------------------- guides
# Block types: p, h3, code(lang, text), ul, ol, table(head, rows), note, warn, source(path, lang)
L = lambda vi, en: {"vi": vi, "en": en}

BEFORE_FIX = '''    def on_tick(self, context):
        state = context.telemetry()
        context.plan_motion(sweep(state["tick"], len(state["positions"])))'''

AFTER_FIX = '''def keep_above_start(velocities, positions, step=STEP_S):
    """Never drive a joint below its zero start pose (some joints have minimum 0)."""
    return tuple(max(v, -0.999 * p / step) for v, p in zip(velocities, positions))

    # in on_tick:
        velocities = keep_above_start(sweep(state["tick"], len(state["positions"])),
                                      state["positions"])'''

REJECTED = '''{
  "plugin": "sine-sweep",
  "profile": "humanoid",
  "seed": 42,
  "ticks": 0,
  "violations": ["ValueError: Motion rejected"],
  "stopped": true,
  "physical_release_allowed": false,
  "telemetry": {"positions": [0.0, 0.0, "…"], "velocities": [0.0, 0.0, "…"], "time_ns": 0},
  "panels": [],
  "mode": "trust-local",
  "os_isolated": false
}'''

PASSED = '''industrial-6  ticks=200  violations=[]  exit=0
linear-3      ticks=200  violations=[]  exit=0
mobile        ticks=200  violations=[]  exit=0
quadruped     ticks=200  violations=[]  exit=0
humanoid      ticks=200  violations=[]  exit=0'''

MATRIX = '''for p in industrial-6 linear-3 mobile quadruped humanoid humanoid-26 humanoid-42; do
  vbrobot-community run plugins/sine-sweep --trust-local \\
      --profile "$p" --ticks 200 --seed 42 > "report-$p.json"
  echo "$p exit=$?"
done'''

SUMMARY = '''import json, pathlib

for path in sorted(pathlib.Path(".").glob("report-*.json")):
    r = json.loads(path.read_text())
    ok = not r["violations"] and r["stopped"] and not r["physical_release_allowed"]
    print(f'{r["profile"]:13} ticks={r["ticks"]:4} ok={ok} panels={r["panels"]}')'''

UNIT_TEST = '''# tests/plugins/test_sine_sweep.py   (python -m unittest discover -s tests/plugins)
"""Unit tests for the sine-sweep pure helpers (kept outside the plugin folder)."""
import importlib.util
import json
import pathlib
import unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[2] / "plugins" / "sine-sweep"
spec = importlib.util.spec_from_file_location("sine_sweep_plugin", PLUGIN / "plugin.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)


class SweepTests(unittest.TestCase):
    def test_vector(self):
        v = json.loads((PLUGIN / "test-vector.json").read_text(encoding="utf-8"))
        got = [round(x, 12) + 0.0 for x in plugin.sweep(v["tick"], v["joint_count"])]
        self.assertEqual(got, v["expected"])

    def test_bounded(self):
        for tick in range(100):
            self.assertTrue(all(abs(x) <= 0.25 for x in plugin.sweep(tick, 12)))

    def test_never_below_start(self):
        out = plugin.keep_above_start((-0.2,), (0.001,))
        self.assertGreaterEqual(0.001 + out[0] * 0.02, 0.0)


if __name__ == "__main__":
    unittest.main()'''

GUIDES = [

    {
        "id": "distributed-hil",
        "title": {"vi": "Mô phỏng robot với nhiều vi xử lý", "en": "Simulating robots with multiple processors"},
        "blocks": [
            ("p", {"vi": "VBrobot Core 1.5.0 bổ sung DistributedHil trong vbrobot.physics. Một host điều phối đồng thời nhiều liên kết HIL. Mỗi robot mô phỏng chia khớp thành các vùng chức năng như tay, chân hoặc đế. Mỗi MCU chỉ nhận thứ tự khớp, giới hạn, chu kỳ và dữ liệu của nhóm được giao.",
                   "en": "VBrobot Core 1.5.0 adds DistributedHil to vbrobot.physics. One host coordinates independent HIL links concurrently. Each simulated robot divides its joints by function, such as arm, leg or base. Each MCU receives only the joint order, limits, period and data for its assigned group."}),
            ("table", {
                "vi": (["Thành phần", "Trách nhiệm"], [
                    ["MCU chuyển động", "Đọc vị trí, vận tốc và lực của nhóm khớp. Trả COMMAND cùng tick cho đúng nhóm."],
                    ["MCU quan sát", "Đọc các khớp đã chọn, IMU và tiếp xúc nếu bật. COMMAND xác nhận lượt đọc. FAULT phủ quyết tick."],
                    ["Não trung tâm", "Host ghép lệnh theo tên khớp. Có thể thêm nhiều callback giám sát. Tất cả phải đồng ý để tiến tick."],
                ]),
                "en": (["Component", "Responsibility"], [
                    ["Motion MCU", "Reads position, velocity and effort for its joint group and returns a same-tick COMMAND."],
                    ["Observation MCU", "Reads selected joints, IMU and optional contacts. COMMAND acknowledges the sample. FAULT vetoes the tick."],
                    ["Central brain", "The host merges commands by joint name. Optional named reviewers all have to approve a tick."],
                ]),
            }),
            ("p", {"vi": "Khai báo một RobotPartition cho mỗi PhysicsSim và một Processor kèm Transport riêng cho từng MCU. Mỗi khớp có đúng một chủ điều khiển. Nhóm quan sát có thể đọc khớp đã được nhóm khác điều khiển. Một robot dùng một vi xử lý có thể tiếp tục chạy HilBridge hoặc gán toàn bộ khớp cho một Processor.",
                   "en": "Create one RobotPartition for each PhysicsSim and one Processor with its own Transport per MCU. Each joint has exactly one control owner. Observer groups can read joints owned by other groups. A single-controller robot can continue using HilBridge or assign every joint to one Processor."}),
            ("p", {"vi": "Ở mỗi tick, host lấy một mẫu mỗi robot, phát SENSOR song song, kiểm tra session và tick trên từng COMMAND rồi ghép lệnh theo cấu hình. Nhóm thiếu phản hồi, gửi FAULT, gửi lệnh sai hoặc bị não trung tâm phủ quyết sẽ chốt STOP toàn fleet mô phỏng. Từ Core 1.5.1, run() chạy theo thời lượng và report() trả số lệnh, lỡ nhịp, gói trễ và RTT của từng liên kết; robot hơn 64 khớp được chia cho nhiều MCU (mỗi liên kết tối đa 64 khớp).",
                   "en": "At each tick the host samples each robot once, sends SENSOR concurrently, checks the session and tick of every COMMAND, then merges the values by configuration. A missing reply, FAULT, invalid command or central veto latches STOP for the simulated fleet. From Core 1.5.1, run() runs for a duration and report() gives each link's commands, missed ticks, stale replies and round-trip times; robots with more than 64 joints are split across MCUs (up to 64 joints per link)."}),
            ("h3", {"vi": "Chạy ví dụ", "en": "Run the example"}),
            ("p", {"vi": "Dùng Python có vbrobot-core 1.5.1 và MuJoCo 3.3.7. Mỗi MCU trong ví dụ chạy ở một tiến trình riêng. Chế độ mặc định dùng ba MCU cho một cánh tay. Hai cánh tay chạy chung sáu liên kết.",
                   "en": "Use Python with vbrobot-core 1.5.1 and MuJoCo 3.3.7. Each MCU in the example runs in a separate process. The default uses three MCUs on one arm. Two arms share the scheduler across six links."}),
            ("code", "bash", "python examples/60_distributed_hil.py\npython examples/60_distributed_hil.py --robots 2\npython examples/60_distributed_hil.py --mono\npython examples/60_distributed_hil.py --robots 2 --mcu-program hil/build/virtual_mcu"),
            ("warn", {"vi": "Dùng transport HIL tin cậy trong phòng lab. HIL kiểm tra lỗi khung và session. Khi đi qua mạng không tin cậy, cần tích hợp lớp xác thực riêng. Mô phỏng chưa xác nhận thời gian thực hay vận hành cơ cấu chấp hành vật lý.",
                     "en": "Use trusted HIL transports in the lab. HIL checks frame integrity and session identity. Untrusted networks need a separate authentication layer. Simulation does not establish real-time performance or approval to operate physical actuators."}),
            ("h3", {"vi": "Kết nối nhiều board", "en": "Connecting multiple boards"}),
            ("p", {"vi": "Tạo một SerialTransport cho từng cổng USB hoặc dùng TcpTransport / UdpTransport cho từng endpoint HIL trong mạng phòng lab. Gán mỗi transport vào một Processor theo đúng thứ tự tên khớp. Cấu hình chu kỳ là bội số của bước vật lý và chọn deadline đủ cho board chậm nhất. Bộ não host nhận mẫu và lệnh của toàn fleet qua callback chỉ đọc. Một robot có thể dùng một MCU duy nhất trong khi robot khác dùng nhiều MCU.",
                   "en": "Create a SerialTransport for each USB port or a TcpTransport / UdpTransport for each HIL endpoint on a trusted lab network. Assign each transport to a Processor with its local joint order. Set the period to a multiple of the physics step and allow enough deadline for the slowest board. Host reviewers receive read-only fleet samples and commands. A single-MCU robot can share the fleet with a partitioned robot."}),
            ("source", "examples/60_distributed_hil.py", "python"),
        ],
    },
    dict(id="architecture", title=L("1. Kiến trúc & phạm vi", "1. Architecture & scope"), blocks=[
        ("p", L("VBrobot gồm hai phần tách biệt. **Lõi VBrobot** chứa công nghệ cốt lõi, được giữ riêng tư và chỉ phân phối dưới dạng nhị phân đã biên dịch — người dùng sử dụng được nhưng không xem được mã nguồn. **Community SDK** (repository này) là lớp mở: mọi API, công cụ và ví dụ đều đọc, sửa và mở rộng được.",
                "VBrobot has two separate parts. The **VBrobot core** holds the core technology; it stays private and is distributed only as compiled binaries — usable, but its source is not visible. The **Community SDK** (this repository) is the open layer: every API, tool and example can be read, changed and extended.")),
        ("table", L(
            (["Thành phần", "Hình thức", "Bạn có thể"], [
                ["Lõi VBrobot", "Nhị phân biên dịch, mã đóng", "Sử dụng qua API công khai"],
                ["`vbrobot_community` (SDK)", "Mã nguồn mở Apache-2.0", "Đọc, sửa, mở rộng, gửi PR"],
                ["`plugins/*`", "Mã nguồn mở", "Viết mới, cải tiến, chia sẻ"],
                ["Website, CI", "Mã nguồn mở", "Đề xuất cải tiến"]]),
            (["Component", "Form", "You can"], [
                ["VBrobot core", "Compiled binary, closed source", "Use it through the public API"],
                ["`vbrobot_community` (SDK)", "Open source, Apache-2.0", "Read, change, extend, open PRs"],
                ["`plugins/*`", "Open source", "Write, improve, share"],
                ["Website, CI", "Open source", "Propose improvements"]]))),
        ("note", L("Repository cộng đồng không chứa mã nguồn lõi. Đừng gửi lên đây mã dịch ngược, khoá hay tài liệu nội bộ của lõi.",
                   "The community repository contains no core source code. Do not submit decompiled code, keys or internal core documents here.")),
        ("h3", L("Module của Community SDK", "Community SDK modules")),
        ("table", L(
            (["Module", "Vai trò"], [
                ["`plugin`", "Manifest và vòng đời Plugin (setup / on_tick / teardown)"],
                ["`capabilities`", "Quyền read_telemetry, plan_motion, ui_panel — mặc định từ chối"],
                ["`profiles`", "7 profile robot giả lập và giới hạn khớp"],
                ["`sandbox`", "Mô phỏng SIL rời rạc, kiểm tra giới hạn, STOP một chiều"],
                ["`telemetry`", "Đồng hồ ảo và ảnh chụp trạng thái"],
                ["`cli`, `testing`, `local_runner`", "Công cụ dòng lệnh, kiểm tra tĩnh và chạy thử"]]),
            (["Module", "Role"], [
                ["`plugin`", "Manifest and Plugin lifecycle (setup / on_tick / teardown)"],
                ["`capabilities`", "read_telemetry, plan_motion, ui_panel — deny by default"],
                ["`profiles`", "Five simulated robot profiles and joint limits"],
                ["`sandbox`", "Discrete SIL simulation, limit checks, latched STOP"],
                ["`telemetry`", "Virtual clock and state snapshots"],
                ["`cli`, `testing`, `local_runner`", "Command line, static checks and test runs"]]))),
        ("warn", L("Chỉ mô phỏng. SDK không điều khiển phần cứng thật và luôn báo `physical_release_allowed = false`.",
                   "Simulation only. The SDK never controls physical hardware and always reports `physical_release_allowed = false`.")),
    ]),
    dict(id="install", title=L("2. Cài đặt", "2. Installation"), blocks=[
        ("p", L("Cần Python 3.10 trở lên và Git. Nên cài vào môi trường ảo riêng cho từng dự án.",
                "You need Python 3.10 or newer and Git. Install into a separate virtual environment per project.")),
        ("tabs", [
            ("macOS / Linux", "python3 -m venv .venv\nsource .venv/bin/activate\n" + INSTALL),
            ("Windows (PowerShell)", "py -m venv .venv\n.venv\\Scripts\\Activate.ps1\n" + INSTALL.replace("python3", "py")),
            (L("Từ mã nguồn", "From source"), f"git clone {REPO}.git\ncd vbrobot-community\npython3 -m pip install -e ./sdk"),
        ]),
        ("p", L("Kiểm tra cài đặt:", "Verify the installation:")),
        ("code", "bash", "vbrobot-community --help\npython3 -c \"from vbrobot_community.profiles import PROFILES; print(list(PROFILES))\"\n# ['industrial-6', 'linear-3', 'mobile', 'quadruped', 'humanoid', 'humanoid-26', 'humanoid-42']"),
        ("h3", L("Cài lõi VBrobot đã biên dịch (vbrobot-core)", "Install the compiled VBrobot core (vbrobot-core)")),
        ("p", L(f"Lõi {CORE_VERSION} được phát hành dưới dạng wheel trên [GitHub Releases]({CORE_RELEASE}). Dùng Python 3.10–3.12 và chọn wheel đúng với hệ điều hành, kiến trúc của máy. Xem danh sách tệp trên trang phát hành.",
                f"Core {CORE_VERSION} ships as wheels on [GitHub Releases]({CORE_RELEASE}). Use Python 3.10–3.12 and choose the wheel for your operating system and CPU architecture. See the release for the asset list.")),
        ("code", "bash", f"python3 -m pip install {CORE_INSTALL}\npython3 -c \"import vbrobot; print(vbrobot.__version__)\""),
        ("note", L("Lõi dùng **VBrobot Core Binary License 1.0** (VBGroup): miễn phí sử dụng, được phân phối lại nguyên bản, không được dịch ngược, chỉ dùng cho mô phỏng. Kiểm tra tệp tải về bằng `SHA256SUMS` trong release. Giấy phép này không thay đổi giấy phép Apache-2.0 của Community SDK.",
                   "The core uses the **VBrobot Core Binary License 1.0** (VBGroup): free to use, redistribute unmodified, no reverse engineering, simulation only. Verify downloads with the release's `SHA256SUMS`. This license does not change the Apache-2.0 license of the Community SDK.")),
    ]),
    dict(id="integrate", title=L("3. Tích hợp vào dự án", "3. Integrate into your project"), blocks=[
        ("p", L("Có hai cách tích hợp: (a) nhúng bộ mô phỏng trực tiếp vào ứng dụng Python của bạn, hoặc (b) đóng gói logic thành plugin để chạy qua CLI và chia sẻ.",
                "There are two ways to integrate: (a) embed the simulator directly in your Python application, or (b) package your logic as a plugin to run through the CLI and share.")),
        ("h3", L("Khai báo phụ thuộc", "Declare the dependency")),
        ("code", "toml", f'# pyproject.toml\n[project]\ndependencies = [\n  "vbrobot-community-sdk @ git+{REPO}.git#subdirectory=sdk",\n]'),
        ("h3", L("(a) Nhúng sandbox vào ứng dụng", "(a) Embed the sandbox")),
        ("p", L("Ví dụ dưới đây được CI chạy ở mỗi commit (`examples/integrate_sandbox.py`). Ứng dụng của bạn đóng vai trò chủ (owner): cấp quyền, gửi lệnh vận tốc, tiến thời gian ảo và đọc telemetry.",
                "The example below runs in CI on every commit (`examples/integrate_sandbox.py`). Your application is the owner: it grants capabilities, sends velocity commands, advances virtual time and reads telemetry.")),
        ("source", "examples/integrate_sandbox.py", "python"),
        ("code", "text", "100 [0.4, 0.2, -0.1]\nafter STOP: STOP latched\nphysical_release_allowed = False"),
        ("note", L("Kết hợp với lõi biên dịch: [60 ví dụ tích hợp](https://nguyenthanhhoan.github.io/vbrobot-community/vi/examples/) dùng `vbrobot-core` (Registry, Fleet, watchdog, telemetry, SILSDK) cùng Sandbox cho đủ 5 loại robot — gắp–đặt, hàn, xếp pallet, AGV, dáng đi, cử chỉ, KPI, test hồi quy, phiên lệnh SILSDK.",
                   "With the compiled core: the [60 integration examples](https://nguyenthanhhoan.github.io/vbrobot-community/en/examples/) combine `vbrobot-core` (Registry, Fleet, watchdog, telemetry, SILSDK) with the Sandbox for all 5 robot types — pick-and-place, welding, palletizing, AGVs, gaits, gestures, KPIs, regression tests and SILSDK command sessions.")),
        ("h3", L("(b) Plugin và vòng đời", "(b) Plugins and their lifecycle")),
        ("p", L("Runner gọi `setup` một lần, `on_tick` mỗi tick và `teardown` khi kết thúc. Đối tượng `context` chỉ cho phép những gì manifest đã khai báo:",
                "The runner calls `setup` once, `on_tick` every tick and `teardown` at the end. The `context` object only allows what the manifest declares:")),
        ("table", L(
            (["Gọi trong plugin", "Quyền cần có", "Kết quả"], [
                ["`context.telemetry()`", "`read_telemetry`", "dict: profile, tick, time_ns, joint_names, positions, velocities, stopped"],
                ["`context.plan_motion(v)`", "`plan_motion`", "Đề xuất vector vận tốc cho tick tiếp theo (một lần, kiểm tra giới hạn)"],
                ["`context.ui_panel(data)`", "`ui_panel`", "Xuất dữ liệu JSON cho bảng điều khiển"],
                ["`context.random`", "—", "`random.Random(seed)` xác định theo `--seed`"]]),
            (["Call in plugin", "Required capability", "Result"], [
                ["`context.telemetry()`", "`read_telemetry`", "dict: profile, tick, time_ns, joint_names, positions, velocities, stopped"],
                ["`context.plan_motion(v)`", "`plan_motion`", "Proposes a velocity vector for the next tick (one-shot, limit-checked)"],
                ["`context.ui_panel(data)`", "`ui_panel`", "Publishes JSON data for a dashboard panel"],
                ["`context.random`", "—", "`random.Random(seed)`, deterministic per `--seed`"]]))),
        ("p", L("Gọi một hàm khi chưa khai báo quyền sẽ gây `PermissionError` trong plugin; runner dừng phiên và ghi vi phạm `RuntimeError: Worker IPC failure`.",
                "Calling a function without the capability raises `PermissionError` in the plugin; the runner stops the session and records the violation `RuntimeError: Worker IPC failure`.")),
    ]),
    dict(id="develop", title=L("4. Phát triển plugin — ví dụ", "4. Develop a plugin — worked example"), blocks=[
        ("p", L("Ta sẽ viết plugin `sine-sweep`: quét mọi khớp với vận tốc hình sin nhỏ và xuất một bảng UI. Bản hoàn chỉnh nằm ở `plugins/sine-sweep/`.",
                "We will write `sine-sweep`: it sweeps every joint with a small sine velocity and publishes a UI panel. The finished version lives in `plugins/sine-sweep/`.")),
        ("h3", L("Bước 1 — Tạo khung", "Step 1 — Scaffold")),
        ("code", "bash", "vbrobot-community new-plugin sine-sweep\n# Created: sine-sweep\n# sine-sweep/manifest.json  sine-sweep/plugin.py"),
        ("h3", L("Bước 2 — Khai báo manifest", "Step 2 — Declare the manifest")),
        ("p", L("Tên dạng kebab-case, phiên bản SemVer, `sdk_version` phải là `0.1.0`. Chỉ khai báo những quyền thật sự dùng.",
                "Use a kebab-case name, a SemVer version, and `sdk_version` must be `0.1.0`. Declare only the capabilities you use.")),
        ("source", "plugins/sine-sweep/manifest.json", "json"),
        ("h3", L("Bước 3 — Viết logic", "Step 3 — Write the logic")),
        ("p", L("Tách phần tính toán thành hàm thuần (`sweep`) để kiểm thử độc lập; lớp `Plugin` chỉ nối dữ liệu vào/ra. Mỗi tệp `plugin.py` chứa đúng một lớp kế thừa `Plugin`.",
                "Keep the maths in pure functions (`sweep`) so they can be tested alone; the `Plugin` class only wires inputs and outputs. Each `plugin.py` holds exactly one `Plugin` subclass.")),
        ("source", "plugins/sine-sweep/plugin.py", "python"),
        ("h3", L("Bước 4 — Test vector và README", "Step 4 — Test vector and README")),
        ("p", L("`test-vector.json` ghi lại một cặp đầu vào/kết quả mong đợi của hàm thuần — người review đọc là hiểu, unit test dùng lại được.",
                "`test-vector.json` records one input/expected-output pair for the pure helper — reviewers understand it at a glance and unit tests reuse it.")),
        ("source", "plugins/sine-sweep/test-vector.json", "json"),
    ]),
    dict(id="test", title=L("5. Chạy thử & kiểm thử", "5. Run & test"), blocks=[
        ("table", L(
            (["Lệnh", "Làm gì", "Chạy mã plugin?"], [
                ["`validate DIR`", "Kiểm tra manifest và cú pháp", "Không"],
                ["`test DIR`", "validate + kiểm tra mô phỏng phía host", "Không"],
                ["`test DIR --trust-local`", "Chạy plugin trong tiến trình con, báo cáo JSON", "Có (mã tin cậy)"],
                ["`run DIR --trust-local`", "Như trên, dùng cho thử nghiệm", "Có (mã tin cậy)"],
                ["`run DIR`", "Từ chối: chưa có cô lập hệ điều hành", "Không — exit 3"]]),
            (["Command", "Does", "Executes plugin code?"], [
                ["`validate DIR`", "Checks manifest and syntax", "No"],
                ["`test DIR`", "validate + host-side simulation checks", "No"],
                ["`test DIR --trust-local`", "Runs the plugin in a child process, JSON report", "Yes (trusted code)"],
                ["`run DIR --trust-local`", "Same, for experiments", "Yes (trusted code)"],
                ["`run DIR`", "Refused: no OS isolation available", "No — exit 3"]]))),
        ("code", "bash", "vbrobot-community validate plugins/sine-sweep\n# Static validation passed: sine-sweep\n\nvbrobot-community run plugins/sine-sweep --trust-local --profile industrial-6 --ticks 50 --seed 42"),
        ("h3", L("Chạy trên cả 7 profile", "Run on all seven profiles")),
        ("code", "bash", MATRIX),
        ("h3", L("Unit test cho hàm thuần", "Unit tests for the pure helpers")),
        ("p", L("`validate` chỉ cho phép một số import trong thư mục plugin (`math`, `dataclasses`, `typing`, `unittest`, `vbrobot_community.plugin`) và cấm `open`, `eval`… Vì vậy hãy đặt unit test ở `tests/plugins/`, bên ngoài thư mục plugin.",
                "`validate` only allows a few imports inside a plugin folder (`math`, `dataclasses`, `typing`, `unittest`, `vbrobot_community.plugin`) and forbids `open`, `eval`… so keep unit tests in `tests/plugins/`, outside the plugin folder.")),
        ("code", "python", UNIT_TEST),
        ("note", L("Cùng `--seed` và cùng mã luôn cho cùng báo cáo — hãy so sánh hai lần chạy để phát hiện trạng thái ẩn hoặc phụ thuộc thời gian thực.",
                   "The same `--seed` and code always give the same report — diff two runs to catch hidden state or wall-clock dependencies.")),
    ]),
    dict(id="evaluate", title=L("6. Đánh giá kết quả", "6. Evaluate results"), blocks=[
        ("p", L("Mỗi lần chạy `--trust-local` in ra một báo cáo JSON. Plugin đạt khi: `violations` rỗng, `stopped` là `true` (runner luôn khoá STOP khi kết thúc), `ticks` bằng số tick yêu cầu và mã thoát bằng 0.",
                "Each `--trust-local` run prints a JSON report. A plugin passes when `violations` is empty, `stopped` is `true` (the runner always latches STOP at the end), `ticks` equals the requested count and the exit code is 0.")),
        ("table", L(
            (["Trường", "Ý nghĩa"], [
                ["`ticks`", "Số tick hoàn thành trước khi dừng"], ["`violations`", "Danh sách lỗi; bất kỳ lỗi nào cũng khoá STOP ngay"],
                ["`telemetry`", "Vị trí, vận tốc và thời gian ảo cuối"], ["`panels`", "Dữ liệu `ui_panel` gần nhất"],
                ["`mode`, `os_isolated`", "`trust-local`, `false` — nhắc rằng đây không phải sandbox bảo mật"]]),
            (["Field", "Meaning"], [
                ["`ticks`", "Ticks completed before stopping"], ["`violations`", "Errors; any error latches STOP immediately"],
                ["`telemetry`", "Final positions, velocities and virtual time"], ["`panels`", "Latest `ui_panel` data"],
                ["`mode`, `os_isolated`", "`trust-local`, `false` — a reminder this is not a security sandbox"]]))),
        ("table", L(
            (["Mã thoát", "Ý nghĩa"], [["0", "Đạt"], ["1", "Có vi phạm hoặc kiểm tra thất bại"], ["3", "Từ chối thực thi (thiếu --trust-local)"]]),
            (["Exit code", "Meaning"], [["0", "Passed"], ["1", "Violation or failed check"], ["3", "Execution refused (no --trust-local)"]]))),
        ("h3", L("Ví dụ thật: phát hiện lỗi trên humanoid", "Real example: a failure on humanoid")),
        ("p", L("Bản đầu tiên của `sine-sweep` gửi thẳng vận tốc hình sin:", "The first version of `sine-sweep` sent the sine velocity directly:")),
        ("code", "python", BEFORE_FIX),
        ("p", L("Bốn profile đầu đạt, nhưng `humanoid` bị từ chối ngay ở tick đầu tiên:", "The first four profiles passed, but `humanoid` was rejected on the very first tick:")),
        ("code", "json", REJECTED),
        ("p", L("Nguyên nhân: khuỷu tay và đầu gối của humanoid có giới hạn dưới là `0.0`. Vận tốc âm ở vị trí 0 sẽ đưa khớp ra ngoài giới hạn, nên sandbox từ chối lệnh và khoá STOP. Cách sửa — không bao giờ đẩy khớp xuống dưới tư thế bắt đầu:",
                "Cause: the humanoid's elbows and knees have a lower limit of `0.0`. A negative velocity at position 0 would leave the limits, so the sandbox rejects the command and latches STOP. The fix — never drive a joint below its start pose:")),
        ("code", "python", AFTER_FIX),
        ("code", "text", PASSED),
        ("h3", L("Tổng hợp báo cáo", "Summarise reports")),
        ("code", "python", SUMMARY),
        ("ul", L(["Đạt trên đủ 7 profile, không có vi phạm.", "Hai lần chạy cùng seed cho kết quả giống hệt.", "Vận tốc luôn dưới `max_velocity` nhỏ nhất (0.25).", "Chỉ khai báo quyền thật sự dùng."],
                 ["Passes on all seven profiles with no violations.", "Two runs with the same seed are identical.", "Velocities stay under the smallest `max_velocity` (0.25).", "Declares only the capabilities it uses."])),
    ]),
    dict(id="upgrade", title=L("7. Nâng cấp & cập nhật", "7. Upgrade & update"), blocks=[
        ("h3", L("Cập nhật SDK", "Update the SDK")),
        ("code", "bash", INSTALL.replace("pip install", "pip install --upgrade") + "\npython3 -m pip show vbrobot-community-sdk   # Version: 0.1.0"),
        ("h3", L("Phiên bản plugin (SemVer)", "Plugin versions (SemVer)")),
        ("table", L(
            (["Thay đổi", "Tăng", "Ví dụ"], [["Sửa lỗi, không đổi hành vi công khai", "PATCH", "0.1.0 → 0.1.1"],
                                            ["Thêm tính năng tương thích ngược", "MINOR", "0.1.1 → 0.2.0"],
                                            ["Đổi quyền, đổi định dạng ui_panel, phá vỡ tương thích", "MAJOR", "0.2.0 → 1.0.0"]]),
            (["Change", "Bump", "Example"], [["Bug fix, no public behaviour change", "PATCH", "0.1.0 → 0.1.1"],
                                            ["Backward-compatible feature", "MINOR", "0.1.1 → 0.2.0"],
                                            ["New capability, changed ui_panel format, breaking change", "MAJOR", "0.2.0 → 1.0.0"]]))),
        ("ol", L(["Tạo nhánh mới từ `main` mới nhất (`git pull upstream main`).", "Sửa mã, cập nhật `test-vector.json` nếu hành vi thay đổi.", "Tăng `version` trong `manifest.json` và ghi chú thay đổi vào README của plugin.", "Chạy lại ma trận 5 profile và unit test.", "Gửi PR; CI và review giống như plugin mới."],
                 ["Branch from the latest `main` (`git pull upstream main`).", "Change the code; update `test-vector.json` if behaviour changes.", "Bump `version` in `manifest.json` and note the change in the plugin README.", "Re-run the five-profile matrix and unit tests.", "Open a PR; CI and review work as for a new plugin."])),
        ("note", L("`sdk_version` hiện được cố định là `0.1.0`. Khi SDK có bản mới, ghi chú phát hành sẽ nêu cách chuyển đổi.",
                   "`sdk_version` is currently pinned to `0.1.0`. When the SDK releases a new version, the release notes will describe the migration.")),
    ]),
    dict(id="contribute", title=L("8. Đóng góp lại cộng đồng", "8. Contribute back"), blocks=[
        ("code", "bash", f"gh repo fork nguyenthanhhoan/vbrobot-community --clone\ncd vbrobot-community\ngit switch -c plugin/sine-sweep\n\n# plugins/sine-sweep/{{manifest.json,plugin.py,test-vector.json,README.md}}\npython3 -m pip install -e ./sdk\npython3 -m unittest discover -s sdk/tests\nvbrobot-community validate plugins/sine-sweep\n\ngit add plugins/sine-sweep\ngit commit -m \"plugins: add sine-sweep\"\ngit push -u origin plugin/sine-sweep\ngh pr create --fill"),
        ("ol", L(["CI chạy test SDK, test website, và chạy từng plugin trên 7 profile × Python 3.10/3.11/3.12.",
                  "Chủ dự án (CODEOWNERS) review mã, quyền và nội dung.", "Sau khi merge, website tự build lại và plugin xuất hiện trong danh mục."],
                 ["CI runs the SDK tests, website tests, and every plugin on 7 profiles × Python 3.10/3.11/3.12.",
                  "The maintainer (CODEOWNERS) reviews code, capabilities and content.", "After merge the website rebuilds and the plugin appears in the catalog."])),
        ("p", L(f"Không chỉ plugin: bạn có thể cải tiến SDK, tài liệu, website hoặc mở [Discussions]({REPO}/discussions) để thảo luận ý tưởng trước khi viết mã.",
                f"Not only plugins: you can improve the SDK, docs or website, or open [Discussions]({REPO}/discussions) to discuss an idea before writing code.")),
    ]),
    dict(id="troubleshoot", title=L("9. Xử lý lỗi thường gặp", "9. Troubleshooting"), blocks=[
        ("table", L(
            (["Thông báo", "Nguyên nhân", "Cách xử lý"], [
                ["`Execution denied: Untrusted plugin execution is disabled`", "Thiếu `--trust-local`", "Đọc mã rồi thêm `--trust-local` (exit 3 là bình thường)"],
                ["`Check failed: Unsupported SDK version`", "`sdk_version` khác `0.1.0`", "Đặt `\"sdk_version\": \"0.1.0\"`"],
                ["`Check failed: Invalid plugin name`", "Tên không phải kebab-case", "Dùng chữ thường, số, gạch nối: `my-plugin`"],
                ["`ValueError: Motion rejected`", "Vận tốc vượt `max_velocity` hoặc vị trí vượt giới hạn", "Giới hạn vận tốc; xem mục 6"],
                ["`RuntimeError: Worker IPC failure`", "Plugin ném ngoại lệ trong tiến trình con — ví dụ gọi hàm chưa khai báo quyền (`PermissionError`) hoặc plugin.py có 0/nhiều lớp `Plugin`", "Kiểm tra quyền trong manifest; giữ đúng một lớp kế thừa `Plugin`; chạy unit test hàm thuần"]]),
            (["Message", "Cause", "Fix"], [
                ["`Execution denied: Untrusted plugin execution is disabled`", "Missing `--trust-local`", "Read the code, then add `--trust-local` (exit 3 is expected)"],
                ["`Check failed: Unsupported SDK version`", "`sdk_version` is not `0.1.0`", "Set `\"sdk_version\": \"0.1.0\"`"],
                ["`Check failed: Invalid plugin name`", "Name is not kebab-case", "Use lowercase, digits and hyphens: `my-plugin`"],
                ["`ValueError: Motion rejected`", "Velocity above `max_velocity` or position out of limits", "Bound velocities; see section 6"],
                ["`RuntimeError: Worker IPC failure`", "The plugin raised inside the child process — e.g. a call without its capability (`PermissionError`) or zero/several `Plugin` classes in plugin.py", "Check manifest capabilities; keep exactly one `Plugin` subclass; unit-test the pure helpers"]]))),
    ]),
    dict(id="physics-hil", title=L("10. Mô phỏng vật lý & thử nghiệm phần cứng (HIL)", "10. Physics simulation & hardware-in-the-loop"), blocks=[
        ("p", L("Lõi `vbrobot-core` ≥ 1.2.0 có module `vbrobot.physics`: mô phỏng robot bằng MuJoCo với **khối lượng, kích thước, ma sát, va chạm, mô-men động cơ**, và chạy bộ điều khiển trên **vi xử lý thật** (ESP32, STM32, Arduino, RP2040, Raspberry Pi, Jetson) trong vòng kín — để thử nghiệm thiết bị xử lý trước khi có phần cứng robot hoàn chỉnh. Chạy trên Linux, macOS và Windows.",
                "`vbrobot-core` ≥ 1.2.0 ships `vbrobot.physics`: it simulates robots in MuJoCo with **mass, dimensions, friction, collisions and motor torque**, and runs your controller on a **real microcontroller** (ESP32, STM32, Arduino, RP2040, Raspberry Pi, Jetson) in a closed loop — so the processing hardware is tested before the robot exists. Runs on Linux, macOS and Windows.")),
        ("table", L(
            (["Thành phần", "Vai trò"], [
                ["`robot_model(family, joints)`", "Robot vật lý cho tay máy, gantry, xe vi sai, robot 4 chân, hình người (đến 42 khớp)"],
                ["`PhysicsSim`", "Động cơ có hộp số và giới hạn dòng, servo vị trí/vận tốc/mô-men, cảm biến thực tế, STOP an toàn"],
                ["`HilBridge` + `SerialTransport` / `UdpTransport` / `TcpTransport`", "Vòng HIL lockstep hoặc thời gian thực với thiết bị"],
                ["`hil/firmware` (PlatformIO)", "Firmware mẫu cho ESP32, STM32, Arduino Mega/Uno, Raspberry Pi Pico"],
                ["`hil/sbc/vbhil_client.py`", "Client cho Raspberry Pi / Jetson (UDP, TCP, serial)"],
                ["`hil/virtual_mcu`", "Cùng mã C99 của firmware chạy trên PC — kiểm thử CI không cần phần cứng"]]),
            (["Component", "Role"], [
                ["`robot_model(family, joints)`", "Physical robot for arms, gantries, diff-drive bases, quadrupeds, humanoids (up to 42 joints)"],
                ["`PhysicsSim`", "Geared, current-limited motors, position/velocity/torque servos, realistic sensors, safety STOP"],
                ["`HilBridge` + `SerialTransport` / `UdpTransport` / `TcpTransport`", "Lockstep or real-time HIL loop with the device"],
                ["`hil/firmware` (PlatformIO)", "Reference firmware for ESP32, STM32, Arduino Mega/Uno, Raspberry Pi Pico"],
                ["`hil/sbc/vbhil_client.py`", "Client for Raspberry Pi / Jetson (UDP, TCP, serial)"],
                ["`hil/virtual_mcu`", "The firmware's C99 code running on a PC — CI tests without hardware"]]))),
        ("note", L("**Mô phỏng 3D:** `Renderer3D`, `Recorder` và `open_viewer` hiển thị mô phỏng trong cửa sổ 3D tương tác (`mjpython` trên macOS) hoặc xuất video MP4/GIF; ví dụ 44–49 chạy 3D cho mọi loại robot; từ 1.3.0, `import_model()` nạp mô hình MJCF của robot thật (lưới 3D, khối lượng đo thật) — ví dụ 50–55 với Unitree Go2, H1, UR5e, Franka Panda, TIAGo trong `models/`. Xem trang [3D & HIL](https://nguyenthanhhoan.github.io/vbrobot-community/vi/3d/) để có video, bảng bo mạch và hướng dẫn nạp vi điều khiển từng bước.",
                   "**3D simulation:** `Renderer3D`, `Recorder` and `open_viewer` show the simulation in an interactive 3D window (`mjpython` on macOS) or export MP4/GIF video; examples 44–49 run every robot type in 3D; since 1.3.0 `import_model()` loads the MJCF model of a real robot (meshes, measured masses) — examples 50–55 with the Unitree Go2, H1, UR5e, Franka Panda and TIAGo in `models/`. See the [3D & HIL](https://nguyenthanhhoan.github.io/vbrobot-community/en/3d/) page for videos, the board table and a step-by-step flashing guide.")),
        ("h3", L("Quy trình: cài đặt → nạp firmware → chạy vòng kín", "Workflow: install → flash → run the loop")),
        ("code", "bash", f"python3 -m pip install mujoco pyserial platformio {CORE_INSTALL}\npython3 -c \"from vbrobot.physics import detect_boards; print(detect_boards())\"\nPLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\\\"crawl\\\"' pio run -d hil/firmware -e esp32dev -t upload   # or nucleo_f446re, megaatmega2560, uno, pico"),
        ("code", "python", "from vbrobot.physics import robot_model, PhysicsSim, HilBridge, SerialTransport\nfrom vbrobot_community.profiles import PROFILES\n\njoints = [dict(name=j.name, minimum=j.minimum, maximum=j.maximum, velocity=j.max_velocity)\n          for j in PROFILES[\"industrial-6\"].joints]\nsim = PhysicsSim(robot_model(\"industrial\", joints), seed=1)\nwith SerialTransport(\"/dev/ttyUSB0\", 921600) as link:          # COM5 on Windows\n    bridge = HilBridge(sim, link, mode=\"torque\", period_s=0.004)\n    print(bridge.connect())                                     # HELLO -> CONFIG -> READY\n    print(bridge.run(10.0))                                     # latency, misses, STOP reason"),
        ("p", L("Mỗi tick, mô phỏng gửi **SENSOR** (góc encoder, vận tốc, mô-men từ dòng động cơ, IMU, lực tiếp xúc) và chờ **COMMAND** (vị trí, vận tốc hoặc mô-men) của thiết bị. Viết bộ điều khiển của bạn trong `user_control()` (`hil/firmware/src/main.cpp`) hoặc `control()` (`hil/sbc/vbhil_client.py`).",
                "Every tick the simulator sends **SENSOR** (encoder angles, velocities, torque from motor current, IMU, contact forces) and waits for the device's **COMMAND** (position, velocity or torque). Write your controller in `user_control()` (`hil/firmware/src/main.cpp`) or `control()` (`hil/sbc/vbhil_client.py`).")),
        ("h3", L("Chọn đường truyền theo số khớp", "Pick the link for the joint count")),
        ("table", L(
            (["Robot", "UART 921600", "UART 2 Mbit/s", "USB / UDP"], [
                ["Tay máy 6 trục", "~375 Hz", "~810 Hz", "> 1 kHz"],
                ["4 chân, 12 khớp", "~225 Hz", "~490 Hz", "> 1 kHz"],
                ["Hình người 26 khớp", "~125 Hz", "~275 Hz", "~1 kHz"],
                ["Hình người 42 khớp", "~84 Hz", "~183 Hz", "~685 Hz (USB FS)"]]),
            (["Robot", "UART 921600", "UART 2 Mbit/s", "USB / UDP"], [
                ["6-axis arm", "~375 Hz", "~810 Hz", "> 1 kHz"],
                ["Quadruped, 12 joints", "~225 Hz", "~490 Hz", "> 1 kHz"],
                ["Humanoid, 26 joints", "~125 Hz", "~275 Hz", "~1 kHz"],
                ["Humanoid, 42 joints", "~84 Hz", "~183 Hz", "~685 Hz (USB FS)"]]))),
        ("note", L("Lỡ lệnh liên tiếp, mất kết nối, lệnh ngoài giới hạn, quá tốc, lỗi bám vị trí hoặc va chạm quá lực đều chốt **STOP**: drive mô phỏng phanh và thiết bị nhận STOP. Chỉ dùng cho mô phỏng — bridge không bao giờ điều khiển cơ cấu chấp hành thật. Đặc tả đầy đủ: [hil/PROTOCOL.md](https://github.com/nguyenthanhhoan/vbrobot-community/blob/main/hil/PROTOCOL.md).",
                   "Consecutive missed commands, a lost link, out-of-range commands, overspeed, following error or excessive contact force latch **STOP**: the simulated drives brake and the device is told to stop. Simulation only — the bridge never drives a physical actuator. Full specification: [hil/PROTOCOL.md](https://github.com/nguyenthanhhoan/vbrobot-community/blob/main/hil/PROTOCOL.md).")),
    ]),
]
