# TAL BRABO robot control and RViz

Python scripts that move a 5-joint TAL BRABO arm (TRIO MC405 controller) from a Windows PC, using Ubuntu in WSL. RViz can show the arm in 3D while it moves.

## Safety

- These scripts move a real robot. Have the person responsible for it present, keep everyone out of reach, and keep a hand on the physical emergency stop.
- After power-on the controller does not know where the arm is, and there is no useful software travel limit.
- `Ctrl+C` and the on-screen STOP button are not emergency stops.

## What you need

- Windows 10 (build 19044 or later) or Windows 11
- Ubuntu 26.04 in WSL 2
- An Ethernet cable to the controller (`192.168.0.250`)

## Setup (no movement)

Put this project in `Downloads\tal-brabo-ready`, so that `Downloads\tal-brabo-ready\jog.py` exists. The easiest way is **Code > Download ZIP** on GitHub, then rename the extracted folder to `tal-brabo-ready`.

If you use git on Windows instead, add `-c core.autocrlf=false` to `git clone`. Otherwise Windows changes the line endings and the Linux scripts stop working.

Run these in PowerShell. Replace `WINDOWS_NAME` with your Windows user folder and `UBUNTU_NAME` with the result of `wsl -d Ubuntu whoami`.

```powershell
wsl -d Ubuntu bash /mnt/c/Users/WINDOWS_NAME/Downloads/tal-brabo-ready/install-in-ubuntu.sh
wsl -d Ubuntu bash /mnt/c/Users/WINDOWS_NAME/Downloads/tal-brabo-ready/rviz/setup-rviz.sh
```

Set the robot adapter's address in PowerShell opened as administrator. Find the adapter name with `ipconfig`; ours was `Ethernet 3`.

```powershell
netsh interface ipv4 set address "Ethernet 3" static 192.168.0.100 255.255.255.0
```

## Use

Check the connection (no movement):

```powershell
wsl -d Ubuntu bash /home/UBUNTU_NAME/tal-brabo-ready/check.sh
```

After power-on it ends with `All positions read about 0`. That is expected, and the small moves below still work.

Open RViz. `demo` moves only the 3D model; `live` follows the real robot:

```powershell
wsl -d Ubuntu bash /home/UBUNTU_NAME/tal-brabo-rviz/show-rviz.sh demo
wsl -d Ubuntu bash /home/UBUNTU_NAME/tal-brabo-rviz/show-rviz.sh live
```

**These move the real arm:**

```powershell
# One joint (X Y Z U V), small step
wsl -d Ubuntu /home/UBUNTU_NAME/tal-brabo-ready/.venv/bin/python /home/UBUNTU_NAME/tal-brabo-ready/jog.py U 1

# Every joint, 5 units out and back
wsl -d Ubuntu /home/UBUNTU_NAME/tal-brabo-ready/.venv/bin/python /home/UBUNTU_NAME/tal-brabo-ready/demo.py

# Slider window
wsl -d Ubuntu bash /home/UBUNTU_NAME/tal-brabo-ready/sliders.sh
```

## Files

| File | Purpose | Moves the robot? |
| --- | --- | --- |
| `tal_robot.py` | Shared connection, checks and stop code | No |
| `check.sh`, `check_status.py`, `read_position.py`, `print_speed.py` | Checks and readings | No |
| `diagnose.py`, `diagnose_links.py` | Controller reports | No |
| `jog.py` | One small step | Yes |
| `test_joints.py` | Each joint 1 unit out and back, with notes | Yes |
| `demo.py` | Each joint 5 units out and back | Yes |
| `sliders.py`, `sliders.sh` | Slider window | Yes |
| `move_relative.py`, `move_abs.py`, `move_linear_abs.py` | Larger moves, blocked until the robot is homed | Yes |
| `install-in-ubuntu.sh`, `setup.sh` | Installation | No |
| `START-SETUP.bat`, `setup-windows.ps1` | Double-click setup; not tested on a real PC | No |
| `rviz/` | RViz installer, viewer and 3D model builder | No |

## Known limits

- The homing procedure is not known. The original notes give home as X 420.5 or 410.5, Z 839.428.
- RViz's starting pose, directions and the size of one unit have not been compared with the real arm.
- The slider window was tested with a simulated controller; a real-robot test has not been recorded.

## Credits

The 3D model is not included. `setup-rviz.sh` downloads it from [sudhirpratapyadav/TAL_BRABO](https://github.com/sudhirpratapyadav/TAL_BRABO), whose joint dimensions are also used in `rviz/make_urdf.py`.
