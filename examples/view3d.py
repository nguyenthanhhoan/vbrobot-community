"""3D view and controller-board options shared by the 3D examples (44-49).

Every 3D example runs the MuJoCo physics of the compiled core
(``vbrobot.physics``) and shows it in 3D:

    python examples/47_hil_3d_quadruped_crawl.py              # records a video (default)
    mjpython examples/47_hil_3d_quadruped_crawl.py --view     # live 3D window (macOS: mjpython)
    python examples/47_hil_3d_quadruped_crawl.py --view       # live 3D window (Linux / Windows)
    python examples/47_hil_3d_quadruped_crawl.py --hd --video crawl.mp4
    python examples/47_hil_3d_quadruped_crawl.py --no-video   # physics and checks only

The HIL examples (47-49) also take the controller board:

    --port /dev/ttyUSB0 --board esp32     a flashed ESP32 / STM32 / Arduino / RP2040 on USB serial
    --udp 192.168.1.50:9870               a Raspberry Pi / Jetson running hil/sbc/vbhil_client.py
    (nothing)                             the virtual MCU (hil/build/virtual_mcu) or the Python client

Videos are written to ``vbrobot-3d/<example>.mp4`` (with ``pip install imageio
imageio-ffmpeg``) or ``.gif`` (with ``pip install pillow``). On a headless
Linux machine set ``MUJOCO_GL=egl`` or ``MUJOCO_GL=osmesa``.
"""
import argparse
import importlib.util
import os
import sys
from pathlib import Path

from bridge import check
from physics_bridge import device, physics


def options(doc, *, hil=False):
    p = argparse.ArgumentParser(description=(doc or "").splitlines()[0])
    p.add_argument("--view", action="store_true", help="open the live 3D window")
    p.add_argument("--video", metavar="PATH", help="video file (.mp4, .gif or .png = last frame)")
    p.add_argument("--no-video", action="store_true", help="physics and checks only")
    p.add_argument("--hd", action="store_true", help="1280x720 at 30 fps (default 480x270 at 15 fps)")
    p.add_argument("--size", metavar="WxH", help="video size, e.g. 960x540")
    p.add_argument("--fps", type=int, help="video frames per second")
    p.add_argument("--speed", type=float, default=1.0, help="live view: 1 = real time, 0 = as fast as possible")
    if hil:
        p.add_argument("--port", help="serial port of a flashed board, e.g. /dev/ttyUSB0 or COM5")
        p.add_argument("--board", default="esp32", help="board name for --port (esp32, stm32, arduino-mega, rp2040)")
        p.add_argument("--udp", metavar="HOST:PORT", help="a Linux SBC running hil/sbc/vbhil_client.py --udp-listen")
    return p.parse_args()


def no_gl_reason():
    """Why offscreen OpenGL cannot start here, or None.

    On a Linux machine without a display MuJoCo's default (GLFW) backend aborts
    the whole process, so ask for a headless backend instead of trying it.
    """
    if (sys.platform.startswith("linux") and not os.environ.get("MUJOCO_GL")
            and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY")):
        return ("no display: set MUJOCO_GL=egl (GPU) or MUJOCO_GL=osmesa "
                "(apt install libosmesa6) to render 3D on a headless Linux machine")
    return None


def _default_video(name):
    ext = ".mp4" if importlib.util.find_spec("imageio_ffmpeg") else ".gif"
    return str(Path("vbrobot-3d") / f"{name}{ext}")


class Show:
    """Records a video or drives the live 3D window while a simulation runs.

    Call the object after every simulation step (or pass it as ``on_tick`` to
    ``HilBridge.run``); it returns False once the live window has been closed.
    """

    def __init__(self, sim, args, name, *, view="iso", zoom=1.0, contacts=False):
        ph = physics()
        self.ph, self.sim, self.name = ph, sim, name
        self.viewer = self.recorder = None
        self.video = None
        self.note = "3D output off (--no-video)"
        if args.view:
            ok, why = ph.viewer_available()
            if ok:
                self.viewer = ph.open_viewer(sim, view=view, zoom=zoom, contacts=True, speed=args.speed,
                                             title=name)
                self.note = "live 3D window"
                return
            print(f"[3D] live window unavailable: {why}; recording a video instead", file=sys.stderr)
        if args.no_video and not args.view:
            return
        w, h, fps = (1280, 720, 30) if args.hd else (480, 270, 15)
        if args.size:
            w, h = (int(v) for v in args.size.lower().split("x"))
        fps = args.fps or fps
        try:
            why = no_gl_reason()
            if why:
                raise RuntimeError(why)
            self.recorder = ph.Recorder(sim, fps=fps, width=w, height=h, view=view, zoom=zoom, contacts=contacts)
            self.video = args.video or _default_video(name)
            self.note = f"video {self.video}"
        except RuntimeError as e:
            check(not os.environ.get("VBROBOT_REQUIRE_3D"), f"3D rendering works here ({e})")
            print(f"[3D] {e}; continuing without video", file=sys.stderr)
            self.note = "3D rendering unavailable"

    def __call__(self, *_):
        if self.viewer is not None:
            return self.viewer.sync()
        if self.recorder is not None:
            self.recorder.capture()
        return True

    def frame(self, view=None):
        """A still image of the current state (numpy RGB), or None without a renderer."""
        return self.recorder.renderer.frame(view) if self.recorder is not None else None

    def close(self):
        """Save the video (or keep the live window open until it is closed); returns a summary dict."""
        out = {"output": self.note}
        if self.viewer is not None:
            print("[3D] run finished - close the window to exit", file=sys.stderr)
            self.viewer.hold()
            self.viewer.close()
        if self.recorder is not None:
            if self.recorder.frames:
                self.ph.save_video(self.recorder.frames, self.video, fps=self.recorder.fps)
                out.update(frames=len(self.recorder.frames), video=self.video)
            self.recorder.close()
        return out


def board_link(args, app):
    """HIL transport and a label: a real board (--port / --udp) or the virtual MCU running ``app``."""
    ph = physics()
    if args.port:
        spec = ph.BOARDS.get(args.board)
        check(spec is not None, f"--board is one of {', '.join(ph.BOARDS)}")
        print(f"[HIL] flash the sample first: PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\\\"{app}\\\"' "
              f"pio run -d hil/firmware -e {spec['env']} -t upload", file=sys.stderr)
        return ph.SerialTransport(args.port, baudrate=spec["baud"]), f"{args.board} on {args.port} (app {app})"
    if args.udp:
        host, _, port = args.udp.rpartition(":")
        check(bool(host) and port.isdigit(), "--udp HOST:PORT")
        print(f"[HIL] on the SBC run: python3 vbhil_client.py --udp-listen {port} --app {app}", file=sys.stderr)
        return ph.UdpTransport(host, int(port)), f"SBC at {args.udp} (app {app})"
    argv, label = device(app=app)
    return ph.ProcessTransport(argv), f"{label}, app {app}"
