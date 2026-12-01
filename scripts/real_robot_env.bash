# Source in every terminal used with the real robot.
source /opt/ros/jazzy/setup.bash
source "${UR5_REAL_WS:-$HOME/ur5_real_ws}/install/local_setup.bash"
export ROS_DOMAIN_ID=61
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export FASTDDS_BUILTIN_TRANSPORTS=UDPv4
