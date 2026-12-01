# Real robot models / Mô hình robot thật

**EN** — Published 3D descriptions of real robots (MuJoCo MJCF: mesh geometry, measured
masses and inertias, joint limits, motor torques) for the VBrobot physics simulator and
hardware-in-the-loop testing. Load one with `vbrobot.physics.import_model()`
(`vbrobot-core` ≥ 1.3.0) or with [`examples/real_models.py`](../examples/real_models.py):

**VI** — Mô tả 3D do hãng / cộng đồng công bố của các robot thật (MuJoCo MJCF: lưới 3D,
khối lượng và quán tính đo thật, giới hạn khớp, mô-men động cơ) cho trình mô phỏng vật lý
VBrobot và thử nghiệm HIL. Nạp bằng `import_model()` hoặc `examples/real_models.py`:

```python
from real_models import load            # run from examples/
sim = physics().PhysicsSim(load("go2"))  # starts in its home pose, standing
```

| Folder | Robot | Joints driven | Sample controller | License |
|---|---|---|---|---|
| [`unitree_go2`](unitree_go2) | Unitree Go2 quadruped, 15.2 kg | 12, position | `walk4` (trot) | BSD-3-Clause |
| [`unitree_h1`](unitree_h1) | Unitree H1 humanoid, 51.4 kg | 19, torque | `balance` | BSD-3-Clause |
| [`universal_robots_ur5e`](universal_robots_ur5e) | Universal Robots UR5e arm, 21 kg | 6, position | `push` | BSD-3-Clause |
| [`franka_emika_panda`](franka_emika_panda) | Franka Emika Panda arm + gripper, 17.5 kg | 7 + gripper, position | `pick` | Apache-2.0 |
| [`pal_tiago`](pal_tiago) | PAL Robotics TIAGo mobile robot, 73.3 kg | 2 wheels, velocity (torso, head, arm locked) | `drive` | Apache-2.0 |

Each folder holds:

* the model files **unchanged** (`*.xml`, `assets/`), with only the asset files the model
  uses — the upstream folders also hold other scenes and images, left out here;
* `LICENSE` and `README.md` from upstream (copyright, origin, changes they made);
* `vbrobot.json` (ours, Apache-2.0): the joints the controller drives in order, joint
  speeds, contact bodies, home pose, control mode and period, the sample controller, and
  the source (repository, commit, path, license).

## Source and attribution / Nguồn và ghi công

All five come from **MuJoCo Menagerie** —
https://github.com/google-deepmind/mujoco_menagerie, commit
`79a68d43c43bf2a2b281495be4c0fe7759506db2` — a collection of robot models curated by
Google DeepMind and contributors, each derived from the robot maker's public description:

* Unitree Go2, Unitree H1 — © HangZhou YuShu TECHNOLOGY CO., LTD. ("Unitree Robotics"), BSD-3-Clause.
* UR5e — © ROS Industrial Consortium, BSD-3-Clause; robot by Universal Robots.
* Franka Emika Panda — Apache-2.0; robot by Franka Emika.
* TIAGo — Apache-2.0; robot by PAL Robotics.

Robot names and trademarks belong to their owners. The models are used for simulation
only; nothing in this repository is made, endorsed or supported by those companies.
Tên robot và nhãn hiệu thuộc về chủ sở hữu; mô hình chỉ dùng cho mô phỏng.

## Add your own robot / Thêm robot của bạn

Any MuJoCo MJCF file works. A URDF loads in MuJoCo and can be saved as MJCF:
`m = mujoco.MjModel.from_xml_path("robot.urdf"); mujoco.mj_saveLastXML("robot.xml", m)`.

```python
model = physics().import_model("my_robot/robot.xml", "industrial",
                               joints=["j1", "j2", "j3"],          # controller order
                               velocity=2.0,                        # rad/s (or a dict by name / glob)
                               contacts=["finger_l", "finger_r"],   # touch sensors on bodies or geoms
                               tool_body="flange")                  # 6-axis force-torque
```

Effort limits are read from the file's actuators (`forcerange`, `ctrlrange` × `gear`) unless
given; the robot starts in the `home` keyframe with a floating base resting on the floor.
