#!/usr/bin/env bash
# Run once, WITH INTERNET, before connecting to the robot.
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
stop() { echo "[STOP] $*" >&2; exit 1; }
if ! python3 -c "import venv, ensurepip" 2>/dev/null; then
  sudo apt update && sudo apt install -y python3 python3-venv python3-pip || stop "Could not install Python tools."
fi
[ -x .venv/bin/python ] || python3 -m venv .venv || stop "Could not create .venv."
.venv/bin/python -m pip install numpy Trio-UnifiedApi \
  || stop "Install failed. Check the internet. Python here is $(python3 --version), CPU $(uname -m); TRIO may not publish a build for it."
.venv/bin/python -c "import tal_robot; print('API OK:', tal_robot.TUA.__file__)" || stop "TRIO API does not import."
echo "SETUP DONE. Connect the robot's Ethernet cable, then run: bash check.sh"
