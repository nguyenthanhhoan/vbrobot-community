"""Content of the "3D physics & HIL" page (vi / en)."""
from content import REPO

RELEASE = f"{REPO}/releases/expanded_assets/core-v1.3.0"

INSTALL_UNIX = (f"git clone {REPO}.git && cd vbrobot-community\n"
                "python3 -m venv .venv && . .venv/bin/activate\n"
                "python3 -m pip install ./sdk mujoco pillow imageio imageio-ffmpeg pyserial platformio \\\n"
                f"  vbrobot-core==1.3.0 --find-links {RELEASE}")
INSTALL_WIN = (f"git clone {REPO}.git; cd vbrobot-community\n"
               "py -3.12 -m venv .venv; .venv\\Scripts\\activate\n"
               "python -m pip install ./sdk mujoco pillow imageio imageio-ffmpeg pyserial platformio\n"
               "# vbrobot-core for Windows is not published yet: run the core on Linux / macOS / WSL2,\n"
               "# the board, firmware build and HIL client work on Windows.")
RUN_3D = ("python3 examples/47_hil_3d_quadruped_crawl.py              # -> vbrobot-3d/47_hil_3d_quadruped_crawl.mp4\n"
          "python3 examples/45_3d_humanoid_squat_wave.py --hd         # 1280x720 video\n"
          "mjpython examples/45_3d_humanoid_squat_wave.py --view      # live 3D window on macOS\n"
          "python3 examples/45_3d_humanoid_squat_wave.py --view       # live 3D window on Linux / Windows\n"
          "MUJOCO_GL=egl python3 examples/44_3d_robot_gallery.py      # headless Linux server (or MUJOCO_GL=osmesa)\n"
          "python3 examples/52_hil_real_humanoid_balance.py           # the real Unitree H1 model, balanced by the board code")
VIRTUAL_MCU = ("cmake -S hil -B hil/build && cmake --build hil/build      # C99 library, tests, virtual MCU\n"
               "ctest --test-dir hil/build                                 # protocol + sample controller tests\n"
               "python3 examples/48_hil_3d_mobile_square.py                # board firmware code runs on the PC\n"
               "hil/build/virtual_mcu --app crawl < /dev/null              # sends HELLO, then waits for CONFIG")
FLASH = {
    "esp32": ("ESP32", "esp32dev", "esp32", "/dev/ttyUSB0"),
    "stm32": ("STM32 Nucleo-F446RE", "nucleo_f446re", "stm32", "/dev/ttyACM0"),
    "mega": ("Arduino Mega 2560", "megaatmega2560", "arduino-mega", "/dev/ttyACM0"),
    "uno": ("Arduino Uno", "uno", "arduino-uno", "/dev/ttyACM0"),
    "pico": ("Raspberry Pi Pico (RP2040)", "pico", "rp2040", "/dev/ttyACM0"),
}


def flash_cmd(key, app):
    title, env, board, port = FLASH[key]
    return (f"# {title}: build + upload the sample controller \"{app}\"\n"
            f"PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\\\"{app}\\\"' pio run -d hil/firmware -e {env} -t upload\n"
            f"python3 -c \"from vbrobot.physics import detect_boards; print(detect_boards())\"\n"
            f"python3 -c \"from vbrobot.physics import verify_board; print(verify_board('{board}', '{port}'))\"")


FLASH_APPS = {"esp32": "walk4", "stm32": "balance", "mega": "push", "uno": "sweep", "pico": "pick"}
RUN_BOARD = ("# a flashed board on USB (Windows: --port COM5)\n"
             "python3 examples/47_hil_3d_quadruped_crawl.py --port /dev/ttyUSB0 --board esp32 --view\n"
             "python3 examples/48_hil_3d_mobile_square.py   --port /dev/ttyACM0 --board stm32\n"
             "python3 examples/49_hil_3d_arm_sweep.py       --port /dev/ttyACM0 --board arduino-uno\n"
             "python3 examples/51_hil_real_quadruped_trot.py --port /dev/ttyUSB0 --board esp32      # real Go2\n"
             "python3 examples/53_hil_real_arm_pick_place.py --port /dev/ttyACM0 --board rp2040     # real Panda\n\n"
             "# Raspberry Pi / Jetson: copy hil/sbc/vbhil_client.py + sdk/src/vbrobot_community/hil.py, then on the SBC\n"
             "python3 vbhil_client.py --udp-listen 9870 --app crawl\n"
             "# and on the PC\n"
             "python3 examples/47_hil_3d_quadruped_crawl.py --udp 192.168.1.50:9870")
USER_C = '''// hil/firmware/src/main.cpp -- runs on ESP32, STM32, Arduino, RP2040 and in the virtual MCU
static void user_control(void *user, const vbhil_config *cfg, const vbhil_sensor *s, vbhil_command *cmd) {
    // s->position[j], s->velocity[j], s->effort[j]   encoders, speeds, motor torque
    // s->gyro[3], s->accel[3], s->contact[k]          IMU and contact forces
    for (unsigned j = 0; j < cfg->n_joints; ++j) {   // cfg->mode: position / velocity / torque
        float target = 0.0f;
        cmd->value[j] = 40.0f * (target - s->position[j]) - 2.0f * s->velocity[j];   // PD torque
    }
}   // every value is clamped to the CONFIG limits before it leaves the board'''
USER_PY = '''# hil/sbc/vbhil_client.py -- Raspberry Pi / Jetson (Python 3.8+, standard library)
def control(cfg, s):
    """Called for every SENSOR; returns one value per joint in cfg.mode."""
    return [40.0 * (0.0 - q) - 2.0 * v for q, v in zip(s.position, s.velocity)]'''
HOST_PY = '''from vbrobot.physics import robot_model, PhysicsSim, HilBridge, SerialTransport, Recorder, open_viewer

sim = PhysicsSim(robot_model("quadruped", joints), seed=1)      # mass, size, friction, motors
viewer = open_viewer(sim)                                          # live 3D (macOS: mjpython)
with SerialTransport("/dev/ttyUSB0", 921600) as link:              # the board under test
    bridge = HilBridge(sim, link, mode="position", period_s=0.01)
    print(bridge.connect())                                        # HELLO -> CONFIG -> READY
    report = bridge.run(20.0, on_tick=viewer.sync)                 # SENSOR(k) <-> COMMAND(k)
print(report["link"], sim.summary())                               # latency, misses, STOP reason'''
IMPORT_PY = '''from vbrobot.physics import import_model, PhysicsSim, Renderer3D, save_image

# any MuJoCo MJCF file with meshes: the published model of a real robot (here models/unitree_go2)
go2 = import_model("models/unitree_go2/go2.xml", "quadruped",
                   velocity={"*_calf_joint": 15.7, "*": 30.1},   # rad/s, by name or glob
                   contacts=["FL", "FR", "RL", "RR"])            # foot touch sensors
sim = PhysicsSim(go2)                  # starts in the "home" keyframe, standing on the floor
print(go2.mass, go2.joint_names)       # 15.2 kg, the 12 actuated joints in controller order
sim.step(1.0)
print(sum(sim.sense()["contact"]))     # 149 N on the feet = m * g
with Renderer3D(sim, 960, 540) as r:
    save_image(r.frame("iso"), "go2.png")'''
RENDER_PY = '''from vbrobot.physics import robot_model, PhysicsSim, Renderer3D, Recorder, save_video

sim = PhysicsSim(robot_model("humanoid", joints))
rec = Recorder(sim, fps=30, width=1280, height=720, view="iso", contacts=True)
for _ in range(3000):
    sim.command("position", targets)
    sim.step(0.002)
    rec.capture()                     # one frame every 1/30 s of simulated time
rec.save("run.mp4")                   # .mp4 (imageio-ffmpeg), .gif (Pillow) or .png
with Renderer3D(sim, 960, 540) as r:  # still images from any camera preset
    front, top = r.frame("front"), r.frame("top")'''

ROBOTS = [  # profile, joints, mass kg
    ("industrial-6", 6, 28.7), ("linear-3", 3, 54.7), ("mobile", 2, 16.6), ("quadruped", 12, 20.0),
    ("humanoid", 11, 67.8), ("humanoid-26", 26, 67.8), ("humanoid-42", 42, 68.1),
]
VIDEOS = [  # file stem, example script
    ("hil_3d_quadruped_crawl", "47_hil_3d_quadruped_crawl.py"),
    ("hil_3d_mobile_square", "48_hil_3d_mobile_square.py"),
    ("hil_3d_arm_sweep", "49_hil_3d_arm_sweep.py"),
    ("3d_humanoid_squat_wave", "45_3d_humanoid_squat_wave.py"),
    ("3d_gantry_drawing", "46_3d_gantry_drawing.py"),
]
REAL = [  # model, maker's name, joints driven, mass kg, sample controller, license
    ("go2", "Unitree Go2", "12", 15.2, "walk4", "BSD-3-Clause"),
    ("h1", "Unitree H1", "19", 51.4, "balance", "BSD-3-Clause"),
    ("ur5e", "Universal Robots UR5e", "6", 21.0, "push", "BSD-3-Clause"),
    ("panda", "Franka Emika Panda", "7 + 1", 17.5, "pick", "Apache-2.0"),
    ("tiago", "PAL Robotics TIAGo", "2", 73.3, "drive", "Apache-2.0"),
]
REAL_VIDEOS = [  # file stem, example script
    ("hil_real_quadruped_trot", "51_hil_real_quadruped_trot.py"),
    ("hil_real_humanoid_balance", "52_hil_real_humanoid_balance.py"),
    ("hil_real_arm_pick_place", "53_hil_real_arm_pick_place.py"),
    ("hil_real_arm_push", "54_hil_real_arm_push.py"),
    ("hil_real_mobile_square", "55_hil_real_mobile_square.py"),
]
BOARDS = [  # board, PlatformIO env, link, max joints, sample RAM / flash
    ("ESP32 DevKit", "esp32dev", "USB-UART 921600", "64", "28.6 KB / 300 KB"),
    ("STM32 Nucleo-F446RE", "nucleo_f446re", "ST-Link VCP 921600", "64", "6.7 KB / 28 KB"),
    ("Arduino Mega 2560", "megaatmega2560", "USB 115200", "16", "2.5 KB / 15 KB"),
    ("Arduino Uno", "uno", "USB 115200", "6", "1.3 KB / 12.7 KB"),
    ("Raspberry Pi Pico (RP2040)", "pico", "USB CDC", "64", "46 KB / 4 KB"),
    ("Raspberry Pi / Jetson", "—", "UDP · TCP · UART", "64", "Python 3.8+"),
]

T = {
    "vi": {
        "nav": "3D & HIL",
        "kicker": "vbrobot-core 1.3 · MuJoCo · Hardware-in-the-loop",
        "title": "Mô phỏng robot 3D có vật lý thật — thử vi điều khiển trước khi có robot",
        "lead": "Dựng robot với khối lượng, kích thước, ma sát, va chạm và động cơ có mô-men thật; xem trực tiếp trong cửa sổ 3D hoặc xuất video. Nạp code điều khiển lên ESP32, STM32, Arduino, RP2040 hay Raspberry Pi/Jetson rồi chạy vòng kín với mô phỏng: board nhận cảm biến, trả lệnh, mô phỏng phản hồi bằng vật lý.",
        "cta_start": "Bắt đầu trong 6 bước", "cta_flash": "Nạp vi điều khiển", "cta_examples": "Ví dụ 44–55",
        "hero_caption": "Ví dụ 51 — mô hình thật của Unitree Go2 chạy nước kiệu bằng code walk4() trên firmware của board",
        "features_title": "Đặc tính vật lý đầy đủ",
        "features_body": "Mọi con số đều đến từ mô hình vật lý — không phải hoạt cảnh.",
        "features": [
            ("box", "Khối lượng & quán tính", "Mỗi khâu có khối lượng, hình học và tâm khối; tổng lực chân robot bằng đúng m·g."),
            ("gauge", "Động cơ & mô-men", "Hộp số, giới hạn dòng, đường mô-men–tốc độ, quán tính quy đổi, ma sát nhớt và Coulomb."),
            ("shield", "Va chạm & ma sát", "Tiếp xúc mềm, ma sát trượt/lăn/xoắn; vật thể tự do bị đẩy bằng lực tiếp xúc thật."),
            ("ci", "Cảm biến thực tế", "Encoder lượng tử hoá, độ rơ bánh răng, nhiễu có seed, IMU có bias, lực chân, lực-mô-men 6 trục."),
            ("stop", "STOP an toàn chốt", "Lệnh sai, vượt giới hạn, quá tốc, lỗi bám, va chạm quá lực, mất kết nối → drive phanh."),
            ("term", "Nhiều nền tảng", "Mô phỏng trên Linux x86_64/ARM64, macOS Intel/Apple Silicon; board và firmware build cả trên Windows."),
        ],
        "robots_title": "7 robot, 5 loại — đứng trên sàn vật lý",
        "robots_body": "Mô hình vật lý sinh tự động từ profile cộng đồng (ví dụ 44): tay máy, gantry, xe vi sai, robot 4 chân, robot hình người 11/26/42 khớp.",
        "joints": "khớp", "mass": "kg",
        "real_title": "Robot thật — mô hình do hãng công bố",
        "real_body": "5 robot thật trong models/ (MuJoCo Menagerie, kèm giấy phép): lưới 3D, khối lượng, quán tính, giới hạn khớp và mô-men động cơ đo thật. import_model() của vbrobot-core 1.3 nạp tệp MJCF bất kỳ; mỗi robot có bộ điều khiển mẫu chạy trên vi điều khiển.",
        "real_controller": "bộ điều khiển", "real_license": "giấy phép", "real_joints": "khớp điều khiển",
        "real_videos_title": "Vi điều khiển điều khiển robot thật",
        "real_note": "Tên robot và nhãn hiệu thuộc về chủ sở hữu; mô hình chỉ dùng cho mô phỏng. Nguồn và giấy phép: models/README.md.",
        "videos_title": "Video mô phỏng 3D",
        "videos_body": "Quay trực tiếp từ các ví dụ — chạy lại trên máy bạn bằng lệnh bên dưới mỗi video.",
        "videos": {
            "hil_3d_quadruped_crawl": ("Robot 4 chân bò — code trên board", "crawl() trong firmware nhận 12 góc encoder, IMU, 4 lực chân mỗi 10 ms và trả 12 vị trí khớp; robot đi 0,87 m."),
            "hil_3d_mobile_square": ("Xe tự hành chạy hình vuông bằng con quay", "drive() chỉ dùng tốc độ quay IMU để giữ hướng và quay 90°; vật lý quyết định trượt bánh — xe về đúng điểm xuất phát (±2 cm)."),
            "hil_3d_arm_sweep": ("Tay máy 6 trục gạt hộp", "sweep() chạy quỹ đạo khớp theo giới hạn tốc độ; hộp 0,5 kg bị đẩy bằng lực tiếp xúc (mũi tên) đi 0,49 m."),
            "3d_humanoid_squat_wave": ("Robot hình người ngồi xổm và vẫy tay", "26 khớp, tự đứng không giá đỡ; hai chân luôn chịu tải, IMU nghiêng < 8°, tay vẫy cao 1,56 m."),
            "3d_gantry_drawing": ("Gantry 3 trục vẽ hình", "Đầu công cụ vẽ hình chữ nhật và đường tròn; sai lệch quỹ đạo đo trong vật lý < 5 mm."),
            "hil_real_quadruped_trot": ("Unitree Go2 chạy nước kiệu", "walk4() trên board nhận 12 encoder, IMU, 4 lực chân mỗi 10 ms; cặp chân chéo đánh nhịp 0,2 s — robot 15 kg đi 2,6 m trong 10 s, lệch < 4 cm."),
            "hil_real_humanoid_balance": ("Unitree H1 giữ thăng bằng, chịu đẩy, ngồi xổm", "balance() chạy chế độ mô-men 200 Hz: lọc bù gyro + gia tốc kế, PD 19 khớp; đỡ cú đẩy 40 N (nghiêng 2,6°), ngồi xổm 17 cm, vẫy tay."),
            "hil_real_arm_pick_place": ("Franka Panda gắp và đặt khối hộp", "pick() phát bảng điểm khớp (IK giải trước) cho 7 khớp + tay gắp; khối 100 g được kẹp, nhấc 21 cm, mang 0,4 m và đặt lệch < 1 mm."),
            "hil_real_arm_push": ("UR5e đẩy hộp trên sàn", "push() hạ mặt bích sau hộp 1 kg và đẩy 4 đoạn thẳng ở độ cao 6 cm; hộp trượt 0,33 m, cảm biến lực cổ tay ghi 18 N."),
            "hil_real_mobile_square": ("TIAGo chạy hình vuông theo gyro", "Cùng mã drive() lái robot 73 kg: 2 bánh chủ động, 4 bánh tự lựa, thân và tay khoá; khép kín hình vuông lệch 6 mm."),
        },
        "arch_title": "Hardware-in-the-loop hoạt động thế nào",
        "arch_body": "Mô phỏng thay thế robot; thiết bị xử lý là thật. Hai bên nói chung một giao thức mở, theo từng tick lockstep:",
        "arch_steps": [("Cảm biến mô phỏng", "Mô phỏng gửi SENSOR(k): encoder, vận tốc, mô-men, IMU, lực tiếp xúc."),
                       ("Code trên board", "user_control() tính lệnh vị trí / vận tốc / mô-men trên vi điều khiển."),
                       ("Lệnh trả về", "Board gửi COMMAND(k); thư viện kẹp giá trị theo giới hạn CONFIG."),
                       ("Vật lý phản hồi", "Mô hình động cơ + MuJoCo chạy một chu kỳ, cửa sổ 3D cập nhật."),
                       ("Giám sát", "Trễ, lỡ hạn, mất kết nối, lỗi vật lý → STOP chốt ở cả hai phía.")],
        "diagram_pc": "Máy tính — vbrobot-core", "diagram_board": "Thiết bị xử lý thật",
        "diagram_pc_items": ["MuJoCo: khối lượng, ma sát, va chạm", "Mô hình động cơ & cảm biến", "Cửa sổ 3D / video", "STOP an toàn"],
        "diagram_board_items": ["ESP32 · STM32 · Arduino · RP2040", "Raspberry Pi · Jetson", "Firmware C99 / client Python", "Bộ điều khiển của bạn"],
        "diagram_link": "COBS + CRC-32C · USB/UART · UDP · TCP",
        "boards_title": "Bo mạch hỗ trợ",
        "boards_body": "Firmware mẫu build sẵn bằng PlatformIO cho từng board (đã kiểm thử bằng CI). RAM/Flash là bản firmware mẫu.",
        "boards_head": ["Bo mạch", "Môi trường PlatformIO", "Đường truyền", "Khớp tối đa", "RAM / Flash"],
        "apps_title": "8 bộ điều khiển mẫu dùng chung",
        "apps_body": "Cùng một mã C99 (hil/c/vbhil_apps.c) chạy trên vi điều khiển, MCU ảo và client Python — chọn bằng VBHIL_APP khi build hoặc --app:",
        "apps": [("sine", "Mọi robot, mọi chế độ — dao động sin quanh tư thế ban đầu"),
                 ("crawl", "Robot 4 chân, vị trí — dáng bò ổn định tĩnh, 12 khớp"),
                 ("drive", "Xe vi sai, vận tốc — chạy hình vuông, giữ hướng bằng con quay"),
                 ("sweep", "Tay máy 6 trục, vị trí — hạ xuống sàn, gạt vật, về gốc"),
                 ("walk4", "Unitree Go2 thật, vị trí — đứng dậy rồi chạy nước kiệu"),
                 ("balance", "Unitree H1 thật, mô-men 200 Hz — giữ thăng bằng theo IMU, ngồi xổm, vẫy tay"),
                 ("pick", "Franka Panda thật, vị trí — gắp khối hộp và đặt sang chỗ khác"),
                 ("push", "UR5e thật, vị trí — đẩy hộp dọc sàn bằng mặt bích")],
        "guide_title": "Bắt đầu trong 6 bước",
        "guide_body": "Từ cài đặt tới chạy bộ điều khiển của bạn trên board thật — mỗi bước có lệnh chạy được.",
        "steps": [
            ("Cài đặt", "Python 3.10–3.12, wheel vbrobot-core 1.3.0 (biên dịch, không kèm mã nguồn), MuJoCo và công cụ build firmware."),
            ("Chạy mô phỏng 3D", "Mỗi ví dụ 44–55 tự kiểm tra kết quả vật lý và xuất video vào vbrobot-3d/; --view mở cửa sổ 3D tương tác (xoay, zoom, Ctrl + kéo chuột phải để đẩy robot)."),
            ("HIL không cần phần cứng", "Build thư viện C và MCU ảo — chính mã firmware chạy trên PC. CI dùng cách này cho mọi thay đổi."),
            ("Build & nạp firmware", "Chọn board, chọn bộ điều khiển mẫu bằng VBHIL_APP; kiểm tra board bằng detect_boards() và verify_board() (bắt tay HELLO)."),
            ("Chạy vòng kín với board thật", "Cùng ví dụ, thêm --port (USB) hoặc --udp (Raspberry Pi / Jetson). LED trên board sáng khi phiên chạy, nháy nhanh sau STOP."),
            ("Viết bộ điều khiển của bạn", "Thay user_control() (C) hoặc control() (Python). Thư viện lo giao thức, kẹp giới hạn và STOP."),
        ],
        "tab_unix": "Linux / macOS", "tab_win": "Windows",
        "code_title": "API 3D và HIL trong Python",
        "code_body": "Vài dòng để ghép mô phỏng, cửa sổ 3D và board thật; hoặc tự quay video từ bất kỳ góc nhìn nào:",
        "trouble_title": "Xử lý sự cố",
        "trouble_head": ["Hiện tượng", "Cách xử lý"],
        "trouble": [
            ("macOS: cửa sổ 3D không mở", "Chạy bằng mjpython (cài cùng MuJoCo): mjpython examples/…py --view"),
            ("Linux server: lỗi OpenGL khi quay video", "Đặt MUJOCO_GL=egl (có GPU) hoặc MUJOCO_GL=osmesa (apt install libosmesa6)"),
            ("Không thấy board / Permission denied", "Linux: sudo usermod -aG dialout $USER rồi đăng nhập lại; kiểm tra cáp USB có dây dữ liệu"),
            ("STOP: missed commands / link lost", "Giảm tần số tick (period_s) hoặc tăng baud; 42 khớp ở 921600 baud tối đa ~84 Hz"),
            ("STOP: following error / overspeed", "Lệnh vượt khả năng động cơ: giảm biên độ hoặc tăng thời gian chuyển động"),
            ("verify_board báo sai board", "Firmware cũ hoặc sai môi trường: nạp lại đúng -e cho board"),
        ],
        "cta_title": "Thử bộ điều khiển trước khi có robot",
        "cta_body": "Mã nguồn mở: giao thức HIL, thư viện C, firmware, client, 5 mô hình robot thật và 55 ví dụ. Lõi vật lý phân phối dạng biên dịch.",
        "cta_repo": "Mã nguồn hil/", "cta_protocol": "Đặc tả giao thức",
        "run": "Chạy", "source": "Mã nguồn",
        "home_title": "Mô phỏng 3D vật lý & thử nghiệm vi điều khiển",
        "home_body": "Robot có khối lượng, ma sát, va chạm và mô-men động cơ thật trong MuJoCo — kể cả mô hình robot thật như Unitree Go2, H1, UR5e, Franka Panda; cửa sổ 3D hoặc video. Nạp code lên ESP32, STM32, Arduino, RP2040, Raspberry Pi/Jetson và chạy vòng kín với mô phỏng.",
        "home_cta": "Khám phá 3D & HIL",
    },
    "en": {
        "nav": "3D & HIL",
        "kicker": "vbrobot-core 1.3 · MuJoCo · Hardware-in-the-loop",
        "title": "3D robot simulation with real physics — test your microcontroller before the robot exists",
        "lead": "Build robots with mass, dimensions, friction, collisions and torque-limited motors; watch them live in a 3D window or export video. Flash your controller to an ESP32, STM32, Arduino, RP2040 or a Raspberry Pi / Jetson and close the loop with the simulator: the board receives sensors, returns commands and the physics responds.",
        "cta_start": "Start in 6 steps", "cta_flash": "Flash a board", "cta_examples": "Examples 44–55",
        "hero_caption": "Example 51 — the real Unitree Go2 model trots, driven by walk4() in the board firmware",
        "features_title": "Complete physical properties",
        "features_body": "Every number comes from the physics model — not from an animation.",
        "features": [
            ("box", "Mass & inertia", "Every link has mass, geometry and a centre of mass; the feet carry exactly m·g."),
            ("gauge", "Motors & torque", "Gearbox, current limit, torque–speed curve, reflected inertia, viscous and Coulomb friction."),
            ("shield", "Collisions & friction", "Soft contacts with sliding, rolling and torsional friction; free objects are pushed by real contact forces."),
            ("ci", "Realistic sensors", "Quantised encoders, gear backlash, seeded noise, IMU bias, foot forces, 6-axis force-torque."),
            ("stop", "Latched safety STOP", "Invalid commands, limits, overspeed, following error, excessive force or a lost link → the drives brake."),
            ("term", "Cross-platform", "Simulation on Linux x86_64/ARM64 and macOS Intel/Apple Silicon; boards and firmware builds on Windows too."),
        ],
        "robots_title": "7 robots, 5 types — standing on a physical floor",
        "robots_body": "Physical models generated from the community profiles (example 44): arm, gantry, diff-drive base, quadruped and 11/26/42-joint humanoids.",
        "joints": "joints", "mass": "kg",
        "real_title": "Real robots — the makers' published models",
        "real_body": "Five real robots in models/ (MuJoCo Menagerie, with their licenses): mesh geometry, measured masses and inertias, joint limits and motor torques. import_model() of vbrobot-core 1.3 loads any MJCF file; each robot has a sample controller that runs on a microcontroller.",
        "real_controller": "controller", "real_license": "license", "real_joints": "joints driven",
        "real_videos_title": "A microcontroller drives the real robots",
        "real_note": "Robot names and trademarks belong to their owners; the models are for simulation only. Sources and licenses: models/README.md.",
        "videos_title": "3D simulation videos",
        "videos_body": "Recorded from the examples — re-run them on your machine with the command under each video.",
        "videos": {
            "hil_3d_quadruped_crawl": ("Quadruped crawl — code on the board", "crawl() in the firmware gets 12 encoder angles, the IMU and 4 foot forces every 10 ms and returns 12 joint targets; the robot walks 0.87 m."),
            "hil_3d_mobile_square": ("Mobile base drives a square on its gyro", "drive() only uses the IMU yaw rate to hold heading and turn 90°; physics decides the wheel slip — it ends where it started (±2 cm)."),
            "hil_3d_arm_sweep": ("6-axis arm sweeps a box", "sweep() plays a joint-space motion timed from the speed limits; the 0.5 kg box is pushed by contact forces (arrows) for 0.49 m."),
            "3d_humanoid_squat_wave": ("Humanoid squats and waves", "26 joints, standing on its own; both feet stay loaded, IMU tilt < 8°, the waving hand reaches 1.56 m."),
            "3d_gantry_drawing": ("3-axis gantry draws shapes", "The tool draws a rectangle and a circle; the path error measured in the physics stays under 5 mm."),
            "hil_real_quadruped_trot": ("Unitree Go2 trots", "walk4() on the board gets 12 encoders, the IMU and four foot forces every 10 ms; diagonal leg pairs swing every 0.2 s — the 15 kg robot covers 2.6 m in 10 s, < 4 cm off line."),
            "hil_real_humanoid_balance": ("Unitree H1 balances, takes a shove, squats", "balance() runs in torque mode at 200 Hz: gyro + accelerometer complementary filter, PD on 19 joints; it catches a 40 N shove (2.6° tilt), squats 17 cm and waves."),
            "hil_real_arm_pick_place": ("Franka Panda picks and places a cube", "pick() plays joint waypoints (IK solved offline) for 7 joints + gripper; the 100 g cube is gripped, lifted 21 cm, carried 0.4 m and set down < 1 mm off target."),
            "hil_real_arm_push": ("UR5e pushes a box across the floor", "push() lowers the flange behind a 1 kg box and pushes it in four straight segments at 6 cm height; the box slides 0.33 m, the wrist sensor logs 18 N."),
            "hil_real_mobile_square": ("TIAGo drives a gyro square", "The same drive() code steers the 73 kg robot: two driven wheels, four casters, torso and arm locked; the square closes within 6 mm."),
        },
        "arch_title": "How hardware-in-the-loop works",
        "arch_body": "The simulation replaces the robot; the processing hardware is real. Both sides speak one open protocol, tick by tick in lockstep:",
        "arch_steps": [("Simulated sensors", "The simulator sends SENSOR(k): encoders, velocities, torques, IMU, contact forces."),
                       ("Code on the board", "user_control() computes position / velocity / torque commands on the microcontroller."),
                       ("Command back", "The board sends COMMAND(k); the library clamps it to the CONFIG limits."),
                       ("Physics responds", "Motor models + MuJoCo advance one period and the 3D view updates."),
                       ("Supervision", "Latency, missed deadlines, a lost link or a physical fault → STOP latched on both sides.")],
        "diagram_pc": "Computer — vbrobot-core", "diagram_board": "Real processing device",
        "diagram_pc_items": ["MuJoCo: mass, friction, contact", "Motor & sensor models", "3D window / video", "Safety STOP"],
        "diagram_board_items": ["ESP32 · STM32 · Arduino · RP2040", "Raspberry Pi · Jetson", "C99 firmware / Python client", "Your controller"],
        "diagram_link": "COBS + CRC-32C · USB/UART · UDP · TCP",
        "boards_title": "Supported boards",
        "boards_body": "Reference firmware built with PlatformIO for each board (tested in CI). RAM/flash is for the sample firmware.",
        "boards_head": ["Board", "PlatformIO env", "Link", "Max joints", "RAM / flash"],
        "apps_title": "8 shared sample controllers",
        "apps_body": "The same C99 code (hil/c/vbhil_apps.c) runs on the microcontroller, the virtual MCU and the Python client — pick it with VBHIL_APP at build time or --app:",
        "apps": [("sine", "Any robot, any mode — sine around the start pose"),
                 ("crawl", "Quadruped, position — statically stable crawl, 12 joints"),
                 ("drive", "Diff-drive base, velocity — drives a square, heading held on the gyro"),
                 ("sweep", "6-axis arm, position — reaches the floor, sweeps an object, returns home"),
                 ("walk4", "Real Unitree Go2, position — stands up, then trots"),
                 ("balance", "Real Unitree H1, torque at 200 Hz — balances on the IMU, squats, waves"),
                 ("pick", "Real Franka Panda, position — picks a cube up and places it"),
                 ("push", "Real UR5e, position — pushes a box along the floor with the flange")],
        "guide_title": "Start in 6 steps",
        "guide_body": "From installation to your own controller on a real board — every step has commands that run.",
        "steps": [
            ("Install", "Python 3.10–3.12, the vbrobot-core 1.3.0 wheel (compiled, no source), MuJoCo and the firmware tools."),
            ("Run the 3D simulation", "Each example 44–55 checks its physics results and writes a video to vbrobot-3d/; --view opens the interactive 3D window (rotate, zoom, Ctrl + right-drag to push the robot)."),
            ("HIL without hardware", "Build the C library and the virtual MCU — the firmware's own code running on the PC. CI does this on every change."),
            ("Build & flash the firmware", "Pick the board and the sample controller with VBHIL_APP; check the board with detect_boards() and verify_board() (HELLO handshake)."),
            ("Close the loop with a real board", "Same examples, plus --port (USB) or --udp (Raspberry Pi / Jetson). The board LED is lit while a session runs and blinks fast after a STOP."),
            ("Write your controller", "Replace user_control() (C) or control() (Python). The library handles the protocol, clamping and STOP."),
        ],
        "tab_unix": "Linux / macOS", "tab_win": "Windows",
        "code_title": "3D and HIL API in Python",
        "code_body": "A few lines connect the simulation, the 3D window and a real board — or record video from any camera:",
        "trouble_title": "Troubleshooting",
        "trouble_head": ["Symptom", "Fix"],
        "trouble": [
            ("macOS: the 3D window does not open", "Run with mjpython (installed with MuJoCo): mjpython examples/…py --view"),
            ("Linux server: OpenGL error when recording", "Set MUJOCO_GL=egl (GPU) or MUJOCO_GL=osmesa (apt install libosmesa6)"),
            ("Board not found / Permission denied", "Linux: sudo usermod -aG dialout $USER and log in again; use a USB cable with data lines"),
            ("STOP: missed commands / link lost", "Lower the tick rate (period_s) or raise the baud rate; 42 joints at 921600 baud top out near 84 Hz"),
            ("STOP: following error / overspeed", "The command exceeds the motors: lower the amplitude or slow the motion down"),
            ("verify_board reports another board", "Old firmware or wrong env: flash again with the right -e for the board"),
        ],
        "cta_title": "Test the controller before the robot exists",
        "cta_body": "Open source: HIL protocol, C library, firmware, client, five real robot models and 55 examples. The physics core ships compiled.",
        "cta_repo": "Source: hil/", "cta_protocol": "Protocol specification",
        "run": "Run", "source": "Source",
        "home_title": "3D physics simulation & microcontroller testing",
        "home_body": "Robots with real mass, friction, collisions and motor torque in MuJoCo — including the published models of real robots such as the Unitree Go2 and H1, UR5e and Franka Panda; a 3D window or video. Flash code to an ESP32, STM32, Arduino, RP2040, Raspberry Pi / Jetson and close the loop with the simulator.",
        "home_cta": "Explore 3D & HIL",
    },
}
