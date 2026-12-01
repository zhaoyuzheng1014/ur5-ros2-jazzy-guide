# Instructions for Codex and other coding agents

This repository documents a real UR5 CB3 connection and one measured motion test. Read in this order before proposing any commands:

1. README.md — Traditional Chinese setup and troubleshooting.
2. docs/CODEX_HANDOFF.md — authoritative state, recovery steps, and boundaries.
3. docs/VALIDATION.md — measured evidence and unproven hypotheses.
4. docs/host-packages.tsv and ur5_real_overlay.repos — original host versions.
5. scripts/real_robot_env.bash and scripts/start_ur5_readonly.bash.
6. scripts/wrist_one_degree.py only if physical motion testing is requested.

## Physical hardware boundaries

- Reading this repository, rebuilding it, or being asked to inspect it does not authorize physical motion.
- The recorded +1 degree test was authorized for one session. That authorization does not transfer to another machine or session.
- Do not auto-run the motion script, enable command controllers, start pendant programs, clear protective stops, release brakes, or power the robot merely to reproduce the documentation.
- A local operator must confirm clearance, tooling/payload, and stop access before each new physical test. A 1-degree wrist rotation can sweep a long tool into an obstacle.
- Do not run a simulation pick/place or MoveIt demo against this driver. Those trajectories have not been accepted on the real robot.
- Never use headless mode as an automatic fallback when External Control is stopped.
- The operator decided to shut the robot down after validation. Documentation publication requires no robot communication.

## Machine and account boundaries

- Verify current user, repository root, architecture, ROS distribution, current Git state, and active processes before changes.
- Keep this Jazzy overlay separate from existing ROS/MoveIt/Newton workspaces. Never source Humble and Jazzy into one shell.
- Check interface names, subnet conflicts, IP routing, and ROS domain ownership on the destination machine. Do not blindly reuse a USB NIC name or domain number.
- Source scripts/real_robot_env.bash in every terminal working with this robot. It uses domain 61 and local discovery in the recorded configuration; coordinate any change across all terminals.
- Inspect apt package origins before installing. The original host had both ROS and NVIDIA repositories; the numerically highest candidate was not necessarily the desired distribution build.
- Do not overwrite another user's GitHub CLI login, shared account settings, containers, ports, or files. Check the destination GitHub account explicitly.
- Never commit tokens, auth.json, private keys, browser state, or robot calibration files.
- Stop only verified, current-user-owned processes; never broad pkill/killall.

## Reporting and tests

- Teach in Traditional Chinese with important English terms. State observations separately from hypotheses.
- Claim only the evidence in docs/VALIDATION.md. ROS state reception, reverse connection, action completion, and physical observation are different checks.
- Build success does not prove hardware connectivity; action success does not prove collision safety or Cartesian accuracy.
- The compatibility repair and combined DDS settings worked on the original host. Do not claim a specific ABI field or one specific DDS variable was proven responsible.
- Use static checks for documentation changes. Never move hardware to test a Markdown edit.
- If new evidence changes accepted behavior, update the handoff, technical validation record, and Chinese guide together.

## Recovery response expected from a new Codex session

First report the destination machine's environment, the original verified stack, which files will be read/written, whether hardware is currently connected, and the next single safe diagnostic. Identify any mismatch before building or connecting. Do not invent robot state when the controller is offline.
