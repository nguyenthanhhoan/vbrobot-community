"""52 · HIL real model: the board balances the real Unitree H1 humanoid, takes a shove, squats and waves (humanoid).

The H1 model comes from its maker's published description (models/unitree_h1:
51 kg, 19 actuated joints, measured inertias and motor torques). Like the real
robot it is torque controlled: every 5 ms the board -- balance() in
hil/c/vbhil_apps.c on the virtual MCU, an STM32 / ESP32 (--port) or a
Raspberry Pi / Jetson (--udp) -- reads the 19 joint angles and speeds and the
torso IMU, estimates the body tilt with a complementary filter (gyro +
accelerometer), leans the ankles and hips against it and sends 19 joint
torques from its own PD loops. At t = 2 s the pelvis gets a 40 N shove from
behind for 0.2 s (MuJoCo's external force); the robot catches itself, raises
its right arm and waves, and squats 15 cm with its torso upright.

Run:    python examples/52_hil_real_humanoid_balance.py                   (needs: pip install mujoco)
Live:   mjpython examples/52_hil_real_humanoid_balance.py --view          (macOS; python on Linux / Windows)
Board:  python examples/52_hil_real_humanoid_balance.py --port /dev/ttyACM0 --board stm32
        (flash first: PLATFORMIO_BUILD_FLAGS='-DVBHIL_APP=\"balance\"' pio run -d hil/firmware -e nucleo_f446re -t upload;
         19 joints at 200 Hz need the 921600 baud boards or --udp)
"""
import math

import mujoco

from bridge import check
from physics_bridge import finish, physics
from real_models import load, manifest
from view3d import Show, board_link, options

SECONDS = 12.0
SHOVE_T, SHOVE_S, SHOVE_N = 2.0, 0.2, 40.0


def tilt_deg(sim):
    """Angle between the pelvis' up axis and the vertical."""
    w, x, y, z = (float(v) for v in sim.d.qpos[3:7])
    return math.degrees(math.acos(max(-1.0, min(1.0, 1.0 - 2.0 * (x * x + y * y)))))


def main():
    args = options(__doc__, hil=True)
    ph = physics()
    check(hasattr(ph, "import_model"), "vbrobot-core >= 1.3.0 imports real robot models")
    man, model = manifest("h1"), load("h1")
    sim = ph.PhysicsSim(model, seed=11)
    pelvis = mujoco.mj_name2id(sim.m, mujoco.mjtObj.mjOBJ_BODY, "pelvis")
    show = Show(sim, args, "52_hil_real_humanoid_balance", view="iso", zoom=0.8, contacts=True)
    link, label = board_link(args, man["app"])
    stand = sim.body_position("pelvis")[2]
    lowest, max_tilt, after_shove, wave = 9.0, 0.0, 0.0, []
    with link:
        bridge = ph.HilBridge(sim, link, mode=man["mode"], period_s=man["period_s"], deadline_s=0.5)
        info = bridge.connect(timeout=10)

        def tick(b):
            nonlocal lowest, max_tilt, after_shove
            t = b.sim.time
            shove = SHOVE_T <= t < SHOVE_T + SHOVE_S
            b.sim.d.xfrc_applied[pelvis, 0] = SHOVE_N if shove else 0.0    # push from behind (+x)
            lowest = min(lowest, b.sim.body_position("pelvis")[2])
            tilt = tilt_deg(b.sim)
            max_tilt = max(max_tilt, tilt)
            if SHOVE_T < t < SHOVE_T + 1.5:
                after_shove = max(after_shove, tilt)
            if t > 4.0:
                wave.append(b.sim.sense()["position"][18])                # right elbow
            return show()

        report = bridge.run(SECONDS, on_tick=tick)
    check(not sim.stopped, f"no safety stop ({sim.reason})")
    check(lowest > 0.7, f"it never falls (pelvis {lowest:.2f} m lowest)")
    check(after_shove < 15.0, f"it catches the {SHOVE_N:.0f} N shove ({after_shove:.1f} deg tilt)")
    check(stand - lowest > 0.10, f"it squats ({(stand - lowest) * 100:.0f} cm down)")
    check(max_tilt < 15.0, f"the torso stays upright ({max_tilt:.1f} deg at most)")
    check(max(wave) - min(wave) > 0.6, f"the right arm waves ({max(wave) - min(wave):.2f} rad elbow swing)")
    finish("52_hil_real_humanoid_balance", sim, robot=man["title"], device=label, board=info.get("board"),
           control="torque, 200 Hz", shove=f"{SHOVE_N:.0f} N x {SHOVE_S} s", tilt_after_shove_deg=round(after_shove, 1),
           max_tilt_deg=round(max_tilt, 1), squat_cm=round((stand - lowest) * 100, 1),
           ticks=report["link"]["ticks"], rtt_ms_p50=report["link"]["rtt_ms_p50"], **show.close())


if __name__ == "__main__":
    main()
