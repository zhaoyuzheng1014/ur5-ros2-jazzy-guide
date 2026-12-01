# UR5 CB3 ROS 2 Jazzy validation record

Date: 2026-12-01, Asia/Taipei. This record covers a physical UR5 CB3, not mock hardware or a simulator.

## Environment and scope

- Ubuntu 24.04.4 amd64; ROS 2 Jazzy.
- PolyScope pendant version 3.15.8.106339; driver-reported controller version 3.15.8.0.
- External Control URCap 1.0.5.
- UR ROS 2 driver 3.8.0 rebuilt against this host's installed dependencies.
- Core controller_manager, hardware_interface, and controller_interface: installed 4.42.2 binaries.
- UR client library: installed 2.12.0 binary.
- Relevant ros2_controllers 4.36.0 packages rebuilt in the overlay.
- RTDE negotiated protocol version 2 at 125 Hz.
- Direct wired connection: PC 192.168.10.100/24, robot 192.168.10.101/24.
- Isolated ROS domain 61, discovery range LOCALHOST, Fast DDS UDPv4 transport.

The overlay was built without replacing system ROS packages or modifying the pre-existing simulation project. It is a machine-specific compatibility repair, not a universal version recommendation.

## Failures and resolution

1. Initial ping followed the Wi-Fi default gateway because the wired USB adapter had carrier but no IPv4 address. A dedicated static NetworkManager connection fixed routing. Four replies then arrived with zero packet loss.
2. The downloaded External Control 1.0.6 failed at pendant startup with `unsupported major.minor version 52.0`. Its class version was 52, while 1.0.5 had class version 50. Replacing it with 1.0.5 allowed the URCap to load.
3. The installed UR hardware plugin threw `std::length_error` / `basic_string::_M_create`, with an invalid-pointer abort in one run. The failure persisted in a clean shell. Rebuilding the same driver and UR controllers against this host passed hardware initialization. This supports a binary compatibility explanation; no exact ABI field or dependency was isolated.
4. Controller loading still stalled in the original DDS environment. Rebuilding the selected ros2_controllers packages alone did not resolve it. The combined local discovery/domain/UDPv4 settings passed. These DDS variables were not independently bisected, so the exact cause remains unproven.
5. A custom preflight originally subscribed with volatile durability and did not receive cached status. The publishers were confirmed TRANSIENT_LOCAL; matching subscription durability fixed state acquisition.
6. One preflight correctly rejected `program=False`; no motion controller was activated. The operator pressed Play on the External Control program, and the next preflight passed.

The initial FIFO real-time scheduling warning was not the cause of the initialization crash. Real-time scheduling and sustained-load reliability remain separate work.

## Connection evidence

- Calibration extraction wrote its YAML file and exited cleanly.
- Driver printed `Calibration checked successfully.`
- All six real JointState positions were received.
- State broadcasters were active; all arm command controllers were initially inactive.
- `robot_program_running` was true.
- `Robot connected to reverse interface. Ready to receive control commands.` was reported.

An occasional CLI sample-loss notice occurred at subscription startup. It does not by itself identify loss on the robot link, and this session did not quantify long-duration DDS loss.

## Authorized physical motion

The operator explicitly approved a wrist_3 +1 degree and return test after being asked to confirm clearance, tool/payload configuration, and access to stop/emergency stop. The script does not contain a collision model; the operator's physical inspection was necessary.

The preflight required fresh finite joint data, RUNNING robot mode (7), NORMAL safety mode (1), a running External Control program, and no existing active arm command controller. It activated only scaled_joint_trajectory_controller. Each trajectory contained the current position at t=1 s and its endpoint at t=7 s, with zero endpoint velocity and acceleration. Return was sent only after successful outward completion and endpoint checking. No automatic motion retries were used.

| Measurement | Value |
|---|---:|
| Initial wrist_3 | 0.07057547569274902 rad |
| Outward wrist_3 target | 0.08802876821269232 rad |
| Measured outward wrist_3 | 0.08810540288686752 rad |
| Maximum outward six-joint endpoint error | 0.00007663467417520775 rad |
| Return wrist_3 target | 0.07057547569274902 rad |
| Measured return wrist_3 | 0.07062341272830963 rad |
| Maximum return six-joint endpoint error | 0.000048160552978515625 rad |
| Wrist return error | approximately 0.00275 degrees |
| Both action results | status 4 (SUCCEEDED), error_code 0 |
| Final controller deactivation | service returned ok=true |

Raw results are in [wrist_check_result.json](wrist_check_result.json). Measured joints are encoder states; this was not an independent optical measurement. Non-commanded joint targets remained at their initial nominal values, with small measured encoder/servo variation.

This establishes one successful small joint-space motion and return. It does not validate MoveIt planning, Cartesian accuracy, collision avoidance, gripper control, autonomous grasping, or long-duration operation. After this test the operator elected to shut the robot down. No further robot commands are required to publish these documents.

## Repository checks

- Shell scripts checked with `bash -n`.
- Python parsed with `ast.parse`; the underlying motion logic was exercised once in the authorized physical test.
- Packaged script differs from the executed local script only in the location of its output JSON file.
- Recorded result asserts two successful actions, a one-degree commanded offset, a matching return target, and a final successful controller deactivation.
- Local Markdown links and required source files checked before publication.

Do not commit authentication files or robot calibration files. The recorded private-network IP addresses are configuration examples. Each future physical motion requires a fresh site-specific safety assessment.
