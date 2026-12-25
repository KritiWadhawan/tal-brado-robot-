"""Shared code for the TAL BRABO scripts (TRIO MC405, Trio Unified API).

Never enables drives, clears faults, or changes speed, units or limits.
"""
import fcntl
import json
import math
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import Trio_UnifiedApi as TUA

CONTROLLER_IP = "192.168.0.250"
NAMES = ["X", "Y", "Z", "U", "V"]
AXES = [8, 9, 10, 11, 13]      # J1..J5 logical axes, from the project doc
MOTOR_AXES = [0, 1, 2, 3, 4]   # step/direction outputs reported by this controller
FAULT_BITS = 4 | 8 | 256       # comms error, drive error, following error limit
MAX_STEP = 10.0                # largest change per axis without --allow-large
TOLERANCE = 0.1                # controller units
MOVE_TIMEOUT = 120             # seconds


class RobotError(Exception):
    pass


# Only one program may talk to the controller at a time: two at once caused timeouts.
IN_USE = Path.home() / ".tal_brabo_in_use.lock"      # held while connected
WANTED = Path.home() / ".tal_brabo_wanted.lock"      # held by scripts that RViz must make way for
LIVE_POSITION = Path.home() / ".tal_brabo_position"  # positions shared with RViz during a move


@contextmanager
def _lock(path, wait):
    with open(path, "a") as f:
        end = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= end:
                    raise RobotError("Another program is using the controller. Close it and try again.")
                time.sleep(0.1)
        yield


def someone_waiting():
    """For the RViz viewer: True if another script wants the controller."""
    try:
        with _lock(WANTED, 0):
            return False
    except RobotError:
        return True


def share_position(conn):
    temp = LIVE_POSITION.with_suffix(".tmp")
    temp.write_text(json.dumps({"time": time.time(), "units": demanded(conn)}))
    temp.replace(LIVE_POSITION)


@contextmanager
def connect(viewer=False):
    if viewer:
        with _lock(IN_USE, 0), _connection() as conn:
            yield conn
    else:
        with _lock(WANTED, 2), _lock(IN_USE, 20):
            time.sleep(0.5)      # let the controller finish closing the previous connection
            with _connection() as conn:
                yield conn


@contextmanager
def _connection():
    conn = TUA.TrioConnectionTCP(None, CONTROLLER_IP)
    conn.OpenConnection()
    try:
        print("Connected to TRIO MC405")
        yield conn
    finally:
        conn.CloseConnection()


def measured(conn):
    return [conn.GetAxisParameter_MPOS(a) for a in AXES]


def demanded(conn):
    return [conn.GetAxisParameter_DPOS(a) for a in AXES]


def faults(conn):
    """List axis faults. This firmware does not support MOTION_ERROR, so read AXISSTATUS."""
    found = []
    for a in MOTOR_AXES + AXES:
        status = int(conn.GetAxisParameter_AXISSTATUS(a))
        bad = status & (FAULT_BITS | int(conn.GetAxisParameter_ERRORMASK(a)))
        if bad:
            found.append(f"axis {a} (status bits {bad})")
    return found


def not_referenced(conn):
    """True if every position is near 0 (still true after small jogs). The doc's home has Z = 839.428."""
    return all(abs(v) < 50 for v in measured(conn) + demanded(conn))


def check_ready(conn, need_home=True):
    """Refuse to move unless the controller is enabled, fault-free and idle."""
    if not conn.GetSystemParameter_WDOG():
        raise RobotError("Drives are not enabled (WDOG is off). Enable them using your approved procedure.")
    bad = faults(conn)
    if bad:
        raise RobotError("Controller reports a fault on " + ", ".join(bad) + ". Find the cause before moving.")
    if need_home and not_referenced(conn):
        raise RobotError("All positions read about 0, so the robot looks un-homed. The project doc expects "
                         "X 410.5 or 420.5 and Z 839.428 at home. Have it homed before moving.")
    busy = [n for n, a in zip(NAMES, AXES) if not conn.GetAxisParameter_IDLE(a)]
    if busy:
        raise RobotError("Axes already moving: " + ", ".join(busy))


def wait_idle(conn, each_poll=None):
    time.sleep(0.2)
    end = time.monotonic() + MOVE_TIMEOUT
    while not all(conn.GetAxisParameter_IDLE(a) for a in AXES):
        if faults(conn) or not conn.GetSystemParameter_WDOG():
            raise RobotError("Motion error or drives disabled during the move.")
        if time.monotonic() > end:
            raise RobotError(f"Move not finished after {MOVE_TIMEOUT} s.")
        if each_poll:
            each_poll(conn)
        time.sleep(0.05)
    if faults(conn) or not conn.GetSystemParameter_WDOG():
        raise RobotError("Motion error or drives disabled during the move.")


def parse_values(usage):
    args = sys.argv[1:]
    large = "--allow-large" in args
    args = [a for a in args if a != "--allow-large"]
    try:
        values = [float(a) for a in args]
    except ValueError:
        values = []
    if len(values) != 5 or not all(math.isfinite(v) for v in values):
        sys.exit(f"Usage: python {usage} [--allow-large]\nGive exactly five numbers.")
    return values, large


def run_move(kind, values, large, send):
    """Show the plan, ask for MOVE, send it, wait, then report the position."""
    with connect() as conn:
        check_ready(conn)
        start = demanded(conn)
        if kind == "relative":
            target = [s + v for s, v in zip(start, values)]
        else:
            target = values
        steps = [t - s for t, s in zip(target, start)]

        print(f"\n{'':4}{'now':>12}{'change':>12}{'target':>12}{'speed':>10}")
        for n, a, s, d, t in zip(NAMES, AXES, start, steps, target):
            print(f"{n:4}{s:12.3f}{d:12.3f}{t:12.3f}{conn.GetAxisParameter_SPEED(a):10.3f}")
        print("Values are controller units, not necessarily mm or degrees.")

        if all(abs(d) < 1e-9 for d in steps):
            print("Already at the target. Nothing sent.")
            return
        if max(abs(d) for d in steps) > MAX_STEP and not large:
            raise RobotError(f"A change is larger than {MAX_STEP:g}. If that is intended, add --allow-large.")

        print("\nRobot area clear? Emergency stop within reach?")
        if input("Type MOVE to continue: ").strip() != "MOVE":
            print("Cancelled. Nothing sent.")
            return

        check_ready(conn)
        if max(abs(a - b) for a, b in zip(start, demanded(conn))) > 1e-3:
            raise RobotError("Position changed while waiting. Run the command again.")
        try:
            send(conn, values)
            wait_idle(conn)
        except BaseException:
            print("\nStopping all axes...", file=sys.stderr)
            try:
                conn.RapidStop(2)
                print("Stop command sent.", file=sys.stderr)
            except Exception:
                print("STOP COMMAND FAILED. PRESS THE EMERGENCY STOP.", file=sys.stderr)
            raise

        end = demanded(conn)
        print("\nPosition now:")
        for n, e in zip(NAMES, end):
            print(f"{n} = {e:.3f}")
        off = [n for n, e, t in zip(NAMES, end, target) if abs(e - t) > TOLERANCE]
        if off:
            raise RobotError("Not at the target: " + ", ".join(off))
        print("Controller reports the target was reached. Check the physical robot too.")


def main(func):
    try:
        func()
    except RobotError as e:
        sys.exit(f"STOPPED: {e}")
    except TUA.TrioConnectionError as e:
        sys.exit(f"CONTROLLER ERROR: {e}")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nInterrupted.")
