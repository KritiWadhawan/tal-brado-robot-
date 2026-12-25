#!/usr/bin/env bash
# Slider window that MOVES THE REAL ROBOT. Messages go to a log so a paused terminal cannot freeze it.
source /opt/ros/lyrical/setup.bash || { echo "[STOP] ROS 2 is not installed."; exit 1; }
export QT_QPA_PLATFORM=xcb
log="$HOME/tal-brabo-sliders.log"
echo "Opening the slider window. Close that window to finish."
/usr/bin/python3 "$(dirname "${BASH_SOURCE[0]}")/sliders.py" > "$log" 2>&1 || { echo "[STOP] It ended with a problem:"; tail -n 15 "$log"; exit 1; }
echo "Slider window closed."
