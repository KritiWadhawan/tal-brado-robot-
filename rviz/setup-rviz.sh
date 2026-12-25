#!/usr/bin/env bash
# Installs ROS 2 Lyrical + RViz and the BRABO model in Ubuntu 26.04. Never contacts the robot.
set -eo pipefail
src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
dest="$HOME/tal-brabo-rviz"
. /etc/os-release
[ "$VERSION_CODENAME" = resolute ] || { echo "[STOP] This needs Ubuntu 26.04; you have $PRETTY_NAME."; exit 1; }

echo "[1/3] ROS 2 and RViz (large download, asks for your Ubuntu password)"
sudo apt-get update
sudo apt-get install -y software-properties-common curl git
sudo add-apt-repository -y universe
if ! dpkg -s ros2-apt-source >/dev/null 2>&1; then
  repo=https://github.com/ros-infrastructure/ros-apt-source/releases
  ver="$(basename "$(curl -fsSLI -o /dev/null -w '%{url_effective}' "$repo/latest")")"
  curl -fL -o /tmp/ros2-apt-source.deb "$repo/download/$ver/ros2-apt-source_$ver.${VERSION_CODENAME}_all.deb"
  sudo dpkg -i /tmp/ros2-apt-source.deb
fi
sudo apt-get update
sudo apt-get install -y ros-lyrical-rviz2 ros-lyrical-rviz-default-plugins \
  ros-lyrical-robot-state-publisher ros-lyrical-joint-state-publisher-gui \
  ros-lyrical-ros2run ros-lyrical-sensor-msgs python3-numpy

echo "[2/3] BRABO 3D model"
mkdir -p "$dest"
[ -d "$dest/model/.git" ] || git clone --depth 1 https://github.com/sudhirpratapyadav/TAL_BRABO.git "$dest/model"
cp -f "$src"/{make_urdf.py,live_joints.py,brabo.rviz,show-rviz.sh} "$dest/"

echo "[3/3] Preparing the model for RViz"
mkdir -p "$dest/meshes"
cp -f "$dest/model/ROS Packages/brabo_description/meshes/visual/"*.dae "$dest/meshes/"
python3 "$dest/make_urdf.py" "$dest/meshes" "$dest/brabo.urdf"
echo "RVIZ SETUP DONE."
