# Codex cross computer handoff

## Current accepted state

On 2026-12-01 a physical UR5 CB3 was connected to the original Ubuntu 24.04.4 amd64 host using ROS 2 Jazzy. Calibration, real joint states, controller status, and External Control reverse connection were verified. A separately authorized wrist_3 +1 degree and return test completed both FollowJointTrajectory actions successfully. The motion controller was deactivated afterward. The operator then elected to shut down the robot.

The full evidence is in VALIDATION.md and wrist_check_result.json. Treat the robot as **offline or unknown** until a future operator independently confirms its current state. No further motion is authorized by this handoff.

## Original filesystem layout

```text
~/ur5_real_ws/
  src/Universal_Robots_ROS2_Driver/  # official tag 3.8.0
  src/ros2_controllers/             # official tag 4.36.0
  src/ros2_control_cmake/           # pinned build helper
  src/ros2_control/                 # investigation checkout, NOT built
  build/ install/ log/             # generated on original host
  real_robot_env.bash              # original host-specific helper
  start_ur5_readonly.bash           # original host-specific helper
~/ur_robot_config/
  lab_ur_calibration.yaml          # robot-specific, excluded from Git
~/ur5_ws/ur5_real_checks/
  wrist_one_degree.py              # exact original executed script
  wrist_check_result.json          # original test result
~/ur5_ws/ur5-ros2-jazzy-guide/
  ...                             # this independent documentation repo
```

The existing simulation project under `~/ur5_ws/src/ur5_moveit_demo` was not migrated or rewritten for this work. Do not use its automated movement programs on the physical driver.

The scripts packaged here use `$HOME` instead of the original username. `UR5_REAL_WS` overrides the overlay path; `UR5_ROBOT_IP`, `UR5_PC_IP`, and `UR5_CALIBRATION_FILE` override launcher defaults. Set those in the shell before calling the launcher. They must agree with the actual wired network and pendant Host IP.

## First read only intake on another computer

Run only these environment checks first:

```bash
whoami
pwd
uname -m
cat /etc/os-release
git status --short --branch
git rev-parse HEAD
ls /opt/ros
ip -br link
ip -br -4 address
nmcli device status
```

Then compare installed versions with `host-packages.tsv`. These are forensic records, not an instruction to blindly downgrade an otherwise coherent newer installation. ARM, Humble, UR5e, and PolyScope X require a separate plan. Do not copy compiled artifacts from the original x86_64 host.

## Dependencies and reconstruction

The original host already had ROS Jazzy, the UR packages, colcon, compiler tools, Python ROS libraries, controller interfaces, and the selected broadcaster/controller dependencies. Source builds used the installed underlay. A fresh machine must first satisfy dependencies using the official Jazzy installation and the selected source manifests. Check package origins before any install.

The three source repositories actually required for the overlay are pinned in `../ur5_real_overlay.repos`. If `vcs` is installed, import into a new empty directory:

```bash
mkdir -p ~/ur5_real_ws/src
cd ~/ur5_real_ws
vcs import src < /path/to/ur5-ros2-jazzy-guide/ur5_real_overlay.repos
source /opt/ros/jazzy/setup.bash
rosdep check --from-paths src --ignore-src --rosdistro jazzy
```

`rosdep check` reports missing dependencies without installing them. Resolve those for the destination host before building. Use the explicit package selection in README section 4. Do not run an unrestricted build of every package in the imported repositories; unrelated optional controllers may introduce additional dependencies.

The investigation-only ros2_control checkout is unnecessary for this reconstruction. The selected overlay uses installed core ros2_control libraries. The ros2_control_cmake build helper is a **separate repository**, not a subdirectory of the core checkout.

## Bring up only after a new connection request

1. Confirm the correct physical robot and pendant version.
2. Confirm exclusive/approved use of the control box and ROS domain.
3. Configure direct wired static addresses. Verify `ip route get ROBOT_IP` selects the intended interface.
4. Install the compatible External Control package, save Installation, and set Host IP to the new computer's wired IP.
5. Extract a calibration YAML from this robot. Do not use another robot's calibration.
6. Start the launcher with `headless_mode=false` and `activate_joint_controller=false`.
7. Ask the operator to start the pendant's minimal External Control program when ready.
8. Verify calibration, controller states, live JointState, and `robot_program_running=true`.

The motion script's default mode is a preflight. The `--execute` option is a real motion command and must not be used automatically. If any safety/program state is unknown, it aborts. The script has no collision model, no Cartesian tool checking, and no gripper control. It cannot replace the local operator.

## Why the DDS settings matter here

In the original configuration, nodes could start and hardware could initialize, but controller loading stalled. After using domain 61, LOCALHOST discovery, and Fast DDS UDPv4 together, all selected controllers loaded. Variables were not individually bisected. Copy the known-good combination for this baseline, then change one variable at a time if a new host requires adaptation.

All CLI commands and application nodes must share the same domain and ROS distribution. Local discovery does not prevent the UR driver from using raw TCP connections to the controller; the robot is not itself a ROS DDS participant in this setup.

The status publisher QoS is TRANSIENT_LOCAL. A new subscription must use matching durability to receive cached mode/program state; otherwise a state that has not changed may remain unknown. JointState uses a streaming sensor-data subscription in the test script.

## Stop and fault handling

- If External Control is stopped, do not secretly substitute headless mode or resend scripts. Have the operator review the state and press Play when appropriate.
- If protective stop, emergency stop, or a non-normal safety mode is present, do not clear it automatically.
- On test failure, do not automatically retry motion or send a return trajectory from an unverified state. Inspect action result, current measured state, controller state, and local physical conditions.
- Use pendant Stop first, then Ctrl+C for the launch terminal, then the normal controller shutdown procedure.
- A failure to deactivate a controller must be reported prominently; do not claim the system is stopped solely because a Python process exited.

## What remains unverified

- MoveIt configuration and collision geometry for the actual tool and workspace.
- Cartesian/TCP accuracy and real payload calibration.
- Gripper control and any grasp workflow.
- Long-duration transport reliability and real-time scheduling under load.
- Portability of this exact overlay to another host's installed dependency versions.
- Exact ABI root cause and exact DDS variable responsible for the original stalls.

## Copy this prompt into the next Codex session

> 請先完整讀取此 repo 的 AGENTS.md、README.md、docs/CODEX_HANDOFF.md、docs/VALIDATION.md、docs/host-packages.tsv 與 ur5_real_overlay.repos。這是一份真實 UR5 CB3 的 ROS 2 Jazzy 連線紀錄。先唯讀確認目前電腦、架構、ROS、套件來源、網卡、Git 狀態與程序，回報與原主機的差異。原先已完成一次第六軸 +1° 往返，但該授權不延續到這次工作階段。不要自動連線、上電、按 Play、啟用運動控制器或執行 --execute。先教我恢復狀態讀取；所有新實機動作都要另外確認現場安全。請區分網路可達、ROS 資料、反向控制連線、軌跡成功、MoveIt 規劃與碰撞安全，不要把它們混為一談。

## Publication and credentials

The requested publication account is **zhaoyuzheng1014**. The original host also had a different GitHub CLI account; do not use that account or change its login. Repository creation requires a separately authenticated session for the requested owner. Never place authentication material in this repo.
