"""Show the real robot's joints in RViz. READ-ONLY: only Get... calls, never a move."""
import json
import math
import sys
import time
from pathlib import Path

PROJECT = Path.home() / "tal-brabo-ready"
sys.path.insert(0, str(PROJECT))
sys.path += [str(p) for p in (PROJECT / ".venv/lib").glob("python3*/site-packages")]

import rclpy
from sensor_msgs.msg import JointState

from tal_robot import AXES, LIVE_POSITION, TUA, RobotError, connect, someone_waiting

# NOT YET CONFIRMED on the real robot: adjust after comparing RViz with the arm.
DEGREES_PER_UNIT = [1.0, 1.0, 1.0, 1.0, 1.0]   # X Y Z U V
SIGN = [1, 1, 1, 1, 1]                         # use -1 if RViz turns the wrong way
OFFSET_DEG = [0.0, 0.0, 0.0, 0.0, 0.0]         # joint angle in RViz when the axis reads 0


def to_radians(units):
    return [math.radians(o + s * k * u) for u, k, s, o in zip(units, DEGREES_PER_UNIT, SIGN, OFFSET_DEG)]


def show(node, publisher, units):
    msg = JointState()
    msg.header.stamp = node.get_clock().now().to_msg()
    msg.name = [f"link_{i}_joint" for i in range(1, 6)]
    msg.position = to_radians(units)
    publisher.publish(msg)


def follow(node, publisher):
    """Read the controller until another script wants it."""
    with connect(viewer=True) as conn:
        while rclpy.ok() and not someone_waiting():
            if any(int(conn.GetAxisParameter_FRAME(a)) for a in range(5)):
                print("Robot kinematics are on: positions are tool positions, not joints. RViz not updated.")
                time.sleep(1)
                continue
            show(node, publisher, [conn.GetAxisParameter_DPOS(a) for a in AXES])
            time.sleep(0.1)


def follow_shared(node, publisher):
    """While another script has the controller, show the positions that jog.py shares."""
    print("Another robot script is using the controller. RViz is making way.")
    last = 0
    while rclpy.ok() and someone_waiting():
        try:
            shared = json.loads(LIVE_POSITION.read_text())
        except (OSError, ValueError):
            shared = {"time": 0}
        if shared["time"] > last and time.time() - shared["time"] < 2:
            last = shared["time"]
            show(node, publisher, shared["units"])
        time.sleep(0.05)


def main():
    rclpy.init()
    node = rclpy.create_node("brabo_live_joints")
    publisher = node.create_publisher(JointState, "joint_states", 10)
    try:
        while rclpy.ok():
            if someone_waiting():
                follow_shared(node, publisher)
                time.sleep(0.5)
                continue
            try:
                follow(node, publisher)
            except RobotError:
                time.sleep(0.5)
            except TUA.TrioConnectionError as e:
                print("Controller not available, retrying:", e)
                time.sleep(2)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
