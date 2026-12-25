"""Small relative move of ONE axis, allowed before homing:  python jog.py U 1

Limits: one axis, a largest step per axis (MAX_JOG), asks for MOVE every time.
Before homing, an axis also may not end more than MAX_TOTAL from its power-on position.
Also reports whether the motor axes (0-4) followed.
"""
import sys

from tal_robot import (AXES, MOTOR_AXES, NAMES, RobotError, TUA, check_ready, connect,
                       demanded, main, not_referenced, share_position, wait_idle)

# Raise an axis only after watching it move correctly by 1 unit in both directions.
MAX_JOG = {"X": 1.0, "Y": 5.0, "Z": 5.0, "U": 10.0, "V": 5.0}
MAX_TOTAL = 20.0
MAX_SPEED = 5.0


def parse():
    try:
        name, step = sys.argv[1].upper(), float(sys.argv[2])
        if len(sys.argv) == 3 and name in NAMES and 0 < abs(step) <= MAX_JOG[name]:
            return NAMES.index(name), step
    except (IndexError, ValueError):
        pass
    limits = ", ".join(f"{n} {v:g}" for n, v in MAX_JOG.items())
    sys.exit(f"Usage: python jog.py AXIS STEP\nLargest step, plus or minus: {limits}")


def motors(conn):
    return [conn.GetAxisParameter_DPOS(a) for a in MOTOR_AXES]


def check_frame(conn):
    """With kinematics on and no home position, a small move could swing the arm unpredictably."""
    for a in MOTOR_AXES + AXES:
        try:
            frame = int(conn.GetAxisParameter_FRAME(a))
        except TUA.TrioConnectionError as e:
            raise RobotError(f"Could not read the kinematics setting on axis {a} ({e}). Not moving.")
        if frame:
            raise RobotError(f"Robot kinematics are active (FRAME {frame} on axis {a}) but the position is not "
                             "set. A small move could swing the arm. Home it first.")


def send_step(conn, index, step, each_poll=share_position):
    """Move one axis, watch for faults, and send a stop if anything goes wrong."""
    try:
        conn.SetMultiAxisBase(AXES)
        conn.MoveRelMulti([step if i == index else 0.0 for i in range(len(AXES))])
        wait_idle(conn, each_poll)
        share_position(conn)
    except BaseException:
        print("\nStopping all axes...", file=sys.stderr)
        try:
            conn.RapidStop(2)
            print("Stop command sent.", file=sys.stderr)
        except Exception:
            print("STOP COMMAND FAILED. PRESS THE EMERGENCY STOP.", file=sys.stderr)
        raise


def run():
    index, step = parse()
    with connect() as conn:
        check_ready(conn, need_home=False)
        check_frame(conn)
        axis, start, before = AXES[index], demanded(conn), motors(conn)
        target = start[index] + step
        if not_referenced(conn) and abs(target) > MAX_TOTAL:
            raise RobotError(f"That would put {NAMES[index]} at {target:g}. Before homing, the limit is "
                             f"{MAX_TOTAL:g} either side of the power-on position.")
        speed = conn.GetAxisParameter_SPEED(axis)
        if not 0 < speed <= MAX_SPEED:
            raise RobotError(f"Speed on this axis is {speed:g}; jogging is limited to {MAX_SPEED:g}.")
        print(f"\n{NAMES[index]} (axis {axis}): {start[index]:.3f} -> {target:.3f}, change {step:+g} units at speed {speed:g}")
        print("The controller does not know where the arm is, and there is no software travel limit.")
        print("Lab in-charge present? Area clear? Hand on the emergency stop?")
        if input("Type MOVE to continue: ").strip() != "MOVE":
            print("Cancelled. Nothing sent.")
            sys.exit(2)
        check_ready(conn, need_home=False)
        if demanded(conn) != start:
            raise RobotError("Position changed while waiting. Run the command again.")
        send_step(conn, index, step)
        print(f"\n{NAMES[index]}: {start[index]:.3f} -> {demanded(conn)[index]:.3f}")
        moved = [f"motor axis {a}: {n - b:+.4f}" for a, b, n in zip(MOTOR_AXES, before, motors(conn)) if n != b]
        if moved:
            print("Motor axes that followed: " + ", ".join(moved))
        else:
            print("NO motor axis followed. The scripts' axes are not linked to the motors right now, "
                  "so the arm should not have moved.")


if __name__ == "__main__":
    main(run)
