"""Content of the "Secure link" page (vi / en)."""
from content import CORE_ASSETS as RELEASE, REPO

INSTALL = ("python3 -m pip install ./sdk vbrobot-core==1.5.1 \\\n"
           f"  --find-links {RELEASE}                  # installs cryptography too\n"
           "python3 examples/56_secure_identity_ledger.py\n"
           "python3 examples/57_secure_robot_centre_udp.py\n"
           "python3 examples/58_secure_part_bus_quadruped.py\n"
           "python3 -m pip install mujoco pillow imageio imageio-ffmpeg\n"
           "python3 examples/59_secure_hil_quadruped_stop.py     # 3D video in vbrobot-3d/")

LEDGER_PY = '''from vbrobot import securelink as sl

# control centre: 3 authority keys, any 2 must sign each block
auths = [sl.Authority(sl.generate_key()) for _ in range(3)]
ledger = sl.TrustLedger.create("my-fleet", auths, quorum=2)

# a robot: identity key, bus master key, one id + key per part
key, master = sl.generate_key(), sl.master_key()
rid = sl.node_id(sl.public_key(key))                 # "vbr1-..." = hash of the public key
parts, part_keys = sl.enroll_parts(rid, master, ["hip", "knee", "imu"],
                                   {"knee": b"STM32-UID-0042"})   # hardware serial
ledger.enroll(sl.public_key(key), sl.ROBOT, auths[:2], parts=parts)

ledger.save("fleet.ledger")                          # every node keeps a copy
copy = sl.TrustLedger.load("fleet.ledger", genesis_hash=ledger.genesis_hash)
ledger.revoke(rid, auths[1:], reason="stolen")       # a new block; peers sync it
copy.extend(ledger.blocks_since(copy.height))
assert not copy.is_active(rid)'''

SESSION_PY = '''from vbrobot import securelink as sl

centre = sl.SecureEndpoint(ledger, centre_id, centre_key)
robot = sl.SecureEndpoint(robot_ledger, robot_id, robot_key,
                          on_tamper=lambda peer, why: print("ALARM", peer, why))

hs = centre.connect(robot_id)            # 3 messages over UDP, TCP, MQTT, ROS 2 ...
hr = robot.accept(hs.message)            # HELLO  ->
fin = hs.receive(hr.message)             # REPLY  <-  (signed, checked against the ledger)
hr.receive(fin)                          # FINISH ->

frame = hs.channel.seal(b'{"cmd": "goto", "x": 1.2}', b"cmd")   # ChaCha20-Poly1305
print(hr.channel.open(frame, b"cmd"))    # replayed / modified / foreign frames raise SecurityError'''

BUS_PY = '''from vbrobot import securelink as sl

# main controller: one link per part listed in the ledger
bus = sl.bus_for(ledger, robot_id, master)

# inside the knee board (the C library for MCUs makes the same frames)
knee = sl.BusPart(parts["knee"]["addr"], parts["knee"]["id"], part_keys["knee"])

addr, keys = bus.receive(knee.join())    # start-up: fresh session keys
knee.receive(keys)

frame = bus.send(addr, b"\\x00\\x00\\xc0\\xbf")   # 8-byte header + payload + 8-byte BLAKE2s tag
target = knee.receive(frame)             # replay, forged tag or another part's key -> refused
reply = knee.send(b"encoder")            # 3 bad frames in a row -> TRIP, hold the joint'''

EXAMPLES = [
    ("56_secure_identity_ledger.py", "ledger"),
    ("57_secure_robot_centre_udp.py", "network"),
    ("58_secure_part_bus_quadruped.py", "bus"),
    ("59_secure_hil_quadruped_stop.py", "video"),
    ("61_secure_bus_board.py", "board"),
]

VIDEO = ("hil_secure_quadruped_stop", "59_secure_hil_quadruped_stop.py")

T = {
    "vi": {
        "nav": "Bảo mật",
        "kicker": "vbrobot-core 1.5.1 · vbrobot.securelink",
        "title": "Giao tiếp bảo mật cho robot",
        "lead": ("Robot với robot, robot với trung tâm điều khiển, và giữa các bộ phận trên cùng một robot: định danh duy nhất "
                 "không giả mạo được, xác thực từng gói, chống phát lại và chống can thiệp. Xây trên chuẩn mật mã phổ biến, chạy "
                 "trên giao thức sẵn có, không cần phần cứng mới."),
        "cta_how": "Cách hoạt động", "cta_try": "Chạy thử", "cta_examples": "Ví dụ 56–59, 61",
        "hero_caption": "Ví dụ 59: Go2 bỏ qua lệnh STOP giả mạo và phát lại, dừng ngay khi nhận STOP có xác thực của trung tâm.",
        "layers_title": "Ba lớp bảo vệ",
        "layers_body": "Mỗi kênh có yêu cầu riêng: mạng robot cần định danh và mã hoá, bus trong robot cần tốc độ cho vòng điều khiển.",
        "layers": [
            ("ledger", "Sổ định danh", "Chuỗi khối đơn giản, có cấp phép",
             ["Mỗi khối nối hash SHA-256 với khối trước, được k/n cơ quan cấp ký Ed25519",
              "Định danh = hash khoá công khai: vbr1-… robot, vbc1-… trung tâm, vbp1-… bộ phận",
              "Đăng ký, cập nhật, thu hồi là khối mới; các nút đồng bộ và phát hiện rẽ nhánh",
              "Không đào, không đồng thuận nặng: chạy được trên máy tính nhúng"]),
            ("session", "Phiên robot ↔ robot / trung tâm", "Bắt tay ký số, mã hoá xác thực",
             ["X25519 tạm + chữ ký Ed25519 trên toàn bộ bản ghi bắt tay (kiểu TLS 1.3 / SIGMA)",
              "Khoá HKDF-SHA256, khung ChaCha20-Poly1305, số thứ tự 64 bit + cửa sổ chống phát lại",
              "Kiểm tra sổ ở mỗi lần bắt tay; robot bị thu hồi thì kênh đang mở tự đóng",
              "Chạy trên UDP, TCP, WebSocket, MQTT, ROS 2 / DDS"]),
            ("bus", "Bus bộ phận trong robot", "Vòng điều khiển 1 kHz trong mô phỏng",
             ["Kiểu AUTOSAR SecOC: header 8 byte, bộ đếm, tag BLAKE2s 4–16 byte",
              "Khoá riêng từng bộ phận; lộ khoá một bo không ảnh hưởng bo khác",
              "Khoá phiên mới mỗi lần khởi động; lỗi liên tiếp → ngắt và giữ an toàn",
              "CAN FD, UART / RS-485, SPI, Ethernet; thư viện C cho MCU"]),
        ],
        "diagram_ledger": "Sổ định danh — chuỗi khối, mỗi khối k/n chữ ký Ed25519",
        "diagram_centre": "Trung tâm điều khiển", "diagram_robot": "Robot", "diagram_parts": "Bộ phận",
        "diagram_session": "Phiên: X25519 + ChaCha20-Poly1305",
        "diagram_bus": "Bus: BLAKE2s + bộ đếm",
        "diagram_peer": "robot ↔ robot",
        "diagram_part_items": ["bo khớp 1…12", "IMU", "pin", "tay gắp"],
        "attacks_title": "Các tấn công bị chặn",
        "attacks_body": "Mỗi dòng dưới đây được ví dụ 56–59 và 61 thử thật và kiểm tra tự động trong CI.",
        "attacks_head": ("Tấn công", "Bị chặn bởi", "Lớp"),
        "attacks": [
            ("Mạo danh robot hoặc trung tâm", "Chữ ký Ed25519 trên bắt tay, khoá lấy từ sổ định danh", "Phiên"),
            ("Kẻ đứng giữa tráo khoá (MITM)", "Khoá tạm nằm trong bản ghi được ký", "Phiên"),
            ("Phát lại lệnh cũ", "Số thứ tự + cửa sổ chống phát lại; khoá phiên mới mỗi lần", "Phiên · Bus"),
            ("Sửa nội dung gói", "Tag ChaCha20-Poly1305 / BLAKE2s", "Phiên · Bus"),
            ("Chuyển gói sang robot / bộ phận khác", "Mã phiên, địa chỉ nguồn–đích trong phần được xác thực", "Phiên · Bus"),
            ("Robot bị mất / bị chiếm", "Khối thu hồi; kênh đang mở tự đóng", "Sổ"),
            ("Lộ khoá của một bộ phận", "Khoá riêng từng bộ phận, suy ra từ khoá chủ một chiều", "Bus"),
            ("Sửa hoặc xoá khối trong sổ", "Liên kết hash + chữ ký nhóm; phát hiện rẽ nhánh", "Sổ"),
            ("Ký khối bằng một khoá hoặc khoá lạ", "Cần đủ k/n chữ ký của cơ quan cấp đã khai", "Sổ"),
            ("Gửi dồn dập gói giả", "Ngắt kênh sau N lỗi, báo on_tamper; bộ phận giữ trạng thái an toàn", "Phiên · Bus"),
        ],
        "perf_title": "Hiệu năng đo được",
        "perf_body": "Số đo của các ví dụ và kiểm thử, trên máy tính phát triển.",
        "perf_head": ("Phép đo", "Kết quả"),
        "perf": [
            ("Bus bộ phận, thư viện C: đóng + kiểm một lệnh 16 byte", "≈ 0,9 µs"),
            ("Bus bộ phận, Python: đóng + kiểm một khung", "≈ 4–5 µs"),
            ("Robot 4 chân: 12 khớp + IMU ở 1 kHz (ví dụ 58)", "71 800 khung / 3 s, sai số bám 0,02 rad"),
            ("Bắt tay robot ↔ trung tâm qua UDP (ví dụ 57)", "≈ 2–4 ms"),
            ("Lệnh + telemetry qua UDP, có mã hoá (ví dụ 57)", "≈ 0,4 ms khứ hồi (trung vị)"),
            ("Thư viện C biên dịch cho Uno / ESP32 / STM32 / RP2040", "đạt; Uno 852 B RAM"),
        ],
        "standards_title": "Dựa trên chuẩn đã kiểm chứng",
        "standards": ["Ed25519 — RFC 8032", "X25519 — RFC 7748", "HKDF-SHA256 — RFC 5869", "ChaCha20-Poly1305 — RFC 8439",
                      "BLAKE2s — RFC 7693", "Mô hình bắt tay TLS 1.3 / SIGMA", "Xác thực bus kiểu AUTOSAR SecOC"],
        "video_title": "Go2 3D: STOP giả bị bỏ qua, STOP thật được thực thi",
        "video_body": ("walk4() trên MCU ảo cho Go2 chạy nước kiệu; lúc 2,5 s kẻ tấn công gửi STOP bị sửa, phát lại lệnh cũ và STOP từ "
                       "phiên khác — robot từ chối cả ba và vẫn đi; lúc 5 s trung tâm gửi STOP có xác thực, robot dừng an toàn ngay."),
        "examples_title": "Ví dụ 56–59 và 61",
        "examples_body": "Mỗi ví dụ tự kiểm tra kết quả và in tóm tắt JSON; CI chạy trên Linux và macOS.",
        "examples": {
            "ledger": ("Sổ định danh", "Đăng ký trung tâm và 3 robot với từng bộ phận, lưu–nạp–đồng bộ, thu hồi; 8 kiểu tấn công vào sổ."),
            "network": ("Trung tâm – robot qua UDP", "Kẻ tấn công kiểm soát mạng: phát lại, sửa, chuyển hướng, MITM, giả trung tâm, gói giả dồn dập; thu hồi lan qua kênh an toàn."),
            "bus": ("Bus bộ phận 1 kHz", "12 bo khớp + IMU bám dáng trot; khoá IMU bị lộ, tag giả, phát lại; khớp gối ngắt, giữ vị trí rồi JOIN lại."),
            "video": ("Go2 + STOP có xác thực", "Mô hình Go2 thật trong 3D, bộ điều khiển trên vi xử lý, lệnh của trung tâm qua kênh an toàn."),
            "board": ("Bus bảo mật trên board", "Firmware khớp trên ESP32/STM32/Arduino/RP2040 dùng thư viện C đã biên dịch (hil/securebus); phát lại, tag giả, tấn công dồn dập đều bị chặn."),
        },
        "code_title": "Dùng trong mã của bạn",
        "code_body": "API công khai của module vbrobot.securelink; mã xử lý nằm trong lõi biên dịch.",
        "start_title": "Chạy thử",
        "start_body": "Python 3.10–3.12 trên Linux hoặc macOS.",
        "deploy_title": "Khi triển khai thật",
        "deploy": [
            "Giữ khoá cơ quan cấp offline hoặc trong HSM; dùng quorum 2/3 để một khoá bị lộ không đủ ký.",
            "Khoá robot và khoá bộ phận đặt trong secure element (ATECC608, SE050), TPM hoặc vùng flash được bảo vệ.",
            "Ghim genesis hash trên mọi nút; đồng bộ sổ định kỳ và ngay khi có khối thu hồi.",
            "Nối sự kiện on_tamper và trạng thái TRIP của bus với chuỗi dừng an toàn của robot.",
            "Bus bộ phận chỉ xác thực (như SecOC); dùng phiên mã hoá khi nội dung cần giữ bí mật.",
        ],
        "source": "Mã ví dụ",
        "cta_title": "Mã ví dụ mở, lõi bảo mật biên dịch",
        "cta_body": "Ví dụ 56–59, 61, trình trợ giúp secure_bridge.py và firmware mẫu là mã nguồn mở; thư viện C cho MCU phát hành dạng đã biên dịch; phần xử lý mật mã nằm trong vbrobot-core.",
        "cta_repo": "Xem ví dụ trên GitHub", "cta_release": "Tải vbrobot-core 1.5.1",
    },
    "en": {
        "nav": "Security",
        "kicker": "vbrobot-core 1.5.1 · vbrobot.securelink",
        "title": "Secure communication for robots",
        "lead": ("Robot to robot, robot to control centre, and between the parts of one robot: unique identities that cannot be "
                 "forged, every packet authenticated, replay and tampering refused. Built on widely used cryptography, carried "
                 "over the protocols you already run, no new hardware."),
        "cta_how": "How it works", "cta_try": "Try it", "cta_examples": "Examples 56–59, 61",
        "hero_caption": "Example 59: the Go2 ignores a forged and a replayed STOP, and halts at once on the centre's authenticated STOP.",
        "layers_title": "Three layers of protection",
        "layers_body": "Each channel has its own needs: the robot network needs identity and encryption, the bus inside a robot needs speed for the control loop.",
        "layers": [
            ("ledger", "Identity ledger", "A simple, permissioned blockchain",
             ["Each block links to the previous one by SHA-256 and is signed (Ed25519) by k of n authorities",
              "Id = hash of the public key: vbr1-… robot, vbc1-… centre, vbp1-… part",
              "Enroll, update and revoke are new blocks; nodes sync and detect forks",
              "No mining, no heavy consensus: runs on embedded computers"]),
            ("session", "Robot ↔ robot / centre sessions", "Signed handshake, authenticated encryption",
             ["Ephemeral X25519 + Ed25519 signatures over the whole handshake transcript (TLS 1.3 / SIGMA style)",
              "HKDF-SHA256 keys, ChaCha20-Poly1305 frames, 64-bit sequence + replay window",
              "The ledger is checked at every handshake; a revoked robot's open sessions close",
              "Over UDP, TCP, WebSocket, MQTT, ROS 2 / DDS"]),
            ("bus", "Part bus inside a robot", "1 kHz control loop in simulation",
             ["AUTOSAR SecOC style: 8-byte header, counter, 4–16 byte BLAKE2s tag",
              "A key per part; one board's leaked key does not expose the others",
              "Fresh session keys at every start-up; repeated failures → trip to the safe state",
              "CAN FD, UART / RS-485, SPI, Ethernet; C library for MCUs"]),
        ],
        "diagram_ledger": "Identity ledger — hash chain, every block signed by k of n (Ed25519)",
        "diagram_centre": "Control centre", "diagram_robot": "Robot", "diagram_parts": "Parts",
        "diagram_session": "Session: X25519 + ChaCha20-Poly1305",
        "diagram_bus": "Bus: BLAKE2s + counter",
        "diagram_peer": "robot ↔ robot",
        "diagram_part_items": ["joint boards 1…12", "IMU", "battery", "gripper"],
        "attacks_title": "Attacks refused",
        "attacks_body": "Every row is attempted by examples 56–59 and 61 and checked automatically in CI.",
        "attacks_head": ("Attack", "Refused by", "Layer"),
        "attacks": [
            ("Posing as a robot or the centre", "Ed25519 signatures on the handshake, keys from the ledger", "Session"),
            ("Man in the middle swapping keys", "Ephemeral keys are inside the signed transcript", "Session"),
            ("Replaying an old command", "Sequence numbers + replay window; new session keys every time", "Session · Bus"),
            ("Modifying a packet", "ChaCha20-Poly1305 / BLAKE2s tag", "Session · Bus"),
            ("Redirecting a packet to another robot / part", "Session id, source and destination are authenticated", "Session · Bus"),
            ("A lost or captured robot", "Revocation block; open sessions close", "Ledger"),
            ("One part's key extracted", "A key per part, derived one-way from the master key", "Bus"),
            ("Editing or deleting ledger blocks", "Hash links + quorum signatures; forks are detected", "Ledger"),
            ("Signing with one key or an unknown key", "k of n signatures of the declared authorities required", "Ledger"),
            ("A flood of forged packets", "Session closes after N failures and raises on_tamper; parts hold the safe state", "Session · Bus"),
        ],
        "perf_title": "Measured performance",
        "perf_body": "Figures from the examples and tests, on a development computer.",
        "perf_head": ("Measurement", "Result"),
        "perf": [
            ("Part bus, C library: seal + check a 16-byte command", "≈ 0.9 µs"),
            ("Part bus, Python: seal + check a frame", "≈ 4–5 µs"),
            ("Quadruped: 12 joints + IMU at 1 kHz (example 58)", "71,800 frames / 3 s, 0.02 rad tracking error"),
            ("Robot ↔ centre handshake over UDP (example 57)", "≈ 2–4 ms"),
            ("Encrypted command + telemetry over UDP (example 57)", "≈ 0.4 ms round trip (median)"),
            ("C library built for Uno / ESP32 / STM32 / RP2040", "passes; Uno 852 B RAM"),
        ],
        "standards_title": "Built on proven standards",
        "standards": ["Ed25519 — RFC 8032", "X25519 — RFC 7748", "HKDF-SHA256 — RFC 5869", "ChaCha20-Poly1305 — RFC 8439",
                      "BLAKE2s — RFC 7693", "TLS 1.3 / SIGMA handshake pattern", "AUTOSAR SecOC style bus authentication"],
        "video_title": "Go2 in 3D: forged STOPs ignored, the real STOP obeyed",
        "video_body": ("walk4() on the virtual MCU trots the Go2; at 2.5 s an attacker sends a modified STOP, a replayed command and a "
                       "STOP from another session — all refused, it keeps going; at 5 s the centre's authenticated STOP halts it safely."),
        "examples_title": "Examples 56–59 and 61",
        "examples_body": "Each example checks its own results and prints a JSON summary; CI runs them on Linux and macOS.",
        "examples": {
            "ledger": ("Identity ledger", "Enroll a centre and 3 robots with every part, save, reload, sync, revoke; 8 attacks on the ledger."),
            "network": ("Centre and robots over UDP", "The attacker owns the network: replay, modify, redirect, MITM, fake centre, forged floods; revocation over the secure sessions."),
            "bus": ("1 kHz part bus", "12 joint boards + IMU track a trot; leaked IMU key, forged tags, replay; the knee trips, holds and rejoins."),
            "video": ("Go2 + authenticated STOP", "The real Go2 model in 3D, its controller on a microcontroller, centre commands over a secure session."),
            "board": ("Secure bus on a board", "Joint firmware on ESP32/STM32/Arduino/RP2040 linked with the compiled C library (hil/securebus); replay, forged tags and floods refused."),
        },
        "code_title": "Use it in your code",
        "code_body": "Public API of the vbrobot.securelink module; the processing lives in the compiled core.",
        "start_title": "Try it",
        "start_body": "Python 3.10–3.12 on Linux or macOS.",
        "deploy_title": "For real deployments",
        "deploy": [
            "Keep authority keys offline or in an HSM; a 2-of-3 quorum means one leaked key cannot sign.",
            "Put robot and part keys in a secure element (ATECC608, SE050), a TPM or protected flash.",
            "Pin the genesis hash on every node; sync the ledger regularly and at once on revocations.",
            "Wire on_tamper and the bus TRIP state into the robot's safety stop chain.",
            "The part bus authenticates only (like SecOC); use a session when content must stay secret.",
        ],
        "source": "Example code",
        "cta_title": "Open examples, compiled security core",
        "cta_body": "Examples 56–59, 61, the secure_bridge.py helper and the sample firmware are open source; the MCU C library ships compiled; the cryptographic processing is in vbrobot-core.",
        "cta_repo": "Examples on GitHub", "cta_release": "Download vbrobot-core 1.5.1",
    },
}
