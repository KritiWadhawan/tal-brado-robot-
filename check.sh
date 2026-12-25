#!/usr/bin/env bash
# Run after connecting the robot. Sends NO movement.
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
stop() { echo "[STOP] $*" >&2; exit 1; }
WIN_IPCONFIG=/mnt/c/Windows/System32/ipconfig.exe
pc_has_address() {
  ip -br addr | grep -qF " 192.168.0.100/" && return 0
  # In WSL the wired address belongs to Windows, so look there too.
  [ -x "$WIN_IPCONFIG" ] && "$WIN_IPCONFIG" | tr -d '\r' | grep -qE 'IPv4.*: 192\.168\.0\.100$'
}
[ -x .venv/bin/python ] || stop "Run this first, with internet: bash setup.sh"
if ! pc_has_address; then
  ip -br addr
  stop "This PC is not 192.168.0.100. Plug in the cable and set the Ethernet address (in WSL: set it in Windows, not Ubuntu)."
fi
echo "[ OK ] PC address"
ping -c 4 192.168.0.250 || stop "Controller not answering. Check cable, controller power and Ethernet address."
echo "[ OK ] Controller answers"
.venv/bin/python read_position.py || stop "Could not read the position."
.venv/bin/python print_speed.py || stop "Could not read the speeds."
.venv/bin/python check_status.py || stop "Connection works, but the robot is not ready to move."
echo "ALL CHECKS PASSED. No movement was sent."
