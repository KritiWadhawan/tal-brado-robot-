#!/usr/bin/env bash
# bash show-rviz.sh demo   sliders move the 3D model only; the robot is not contacted
# bash show-rviz.sh live   the 3D model follows the real robot (read-only)
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
mode="${1:-demo}"
case "$mode" in demo|live) ;; *) echo "Use: demo or live"; exit 1;; esac
# RViz cannot open mesh paths that contain spaces, so keep the meshes in ./meshes.
if [ ! -f meshes/Link_05.dae ]; then
  mkdir -p meshes && cp "model/ROS Packages/brabo_description/meshes/visual/"*.dae meshes/ \
    || { echo "[STOP] 3D model missing. Run setup-rviz.sh first."; exit 1; }
fi
/usr/bin/python3 make_urdf.py meshes brabo.urdf || { echo "[STOP] Could not write the model."; exit 1; }
source /opt/ros/lyrical/setup.bash || { echo "[STOP] ROS 2 is not installed. Run setup-rviz.sh."; exit 1; }
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE="${LIBGL_ALWAYS_SOFTWARE:-1}"
# This ROS version takes the model as a parameter, not as a file name. JSON text is valid YAML.
/usr/bin/python3 - <<'PY' || { echo "[STOP] Could not prepare the model."; exit 1; }
import json
urdf = open("brabo.urdf").read()
with open("brabo_params.yaml", "w") as f:
    f.write('/**:\n  ros__parameters:\n    robot_description: ' + json.dumps(urdf) + '\n')
PY
pids=()
trap 'kill "${pids[@]}" 2>/dev/null' EXIT
ros2 run robot_state_publisher robot_state_publisher --ros-args --params-file "$PWD/brabo_params.yaml" & pids+=($!)
if [ "$mode" = live ]; then
  /usr/bin/python3 live_joints.py & pids+=($!)
else
  ros2 run joint_state_publisher_gui joint_state_publisher_gui & pids+=($!)
fi
ros2 run rviz2 rviz2 -d "$PWD/brabo.rviz"
