#!/usr/bin/env bash
# No arm motion controller is activated. This is not an access-control boundary.
set -e
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$script_dir/real_robot_env.bash"
calibration_file="${UR5_CALIBRATION_FILE:-$HOME/ur_robot_config/lab_ur_calibration.yaml}"
if [[ ! -f "$calibration_file" ]]; then
  echo "Missing calibration file: $calibration_file" >&2
  exit 1
fi
exec ros2 launch ur_robot_driver ur_control.launch.py \
  ur_type:=ur5 \
  robot_ip:="${UR5_ROBOT_IP:-192.168.10.101}" \
  reverse_ip:="${UR5_PC_IP:-192.168.10.100}" \
  kinematics_params_file:="$calibration_file" \
  headless_mode:=false \
  activate_joint_controller:=false \
  launch_rviz:=false
