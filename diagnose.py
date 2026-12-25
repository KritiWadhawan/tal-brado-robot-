"""Read-only report on the controller. Uses only Get... calls: no movement, no changes."""
from tal_robot import AXES, NAMES, TUA, connect, main

SYSTEM = ["WDOG", "ERROR_AXIS", "MOTION_ERROR_COUNT", "SYSTEM_ERROR", "SERIAL_NUMBER", "NIO"]
AXIS = ["ATYPE", "AXIS_ENABLE", "SERVO", "IDLE", "AXISSTATUS", "ERRORMASK", "MPOS", "DPOS",
        "FE", "UNITS", "SPEED", "FS_LIMIT", "RS_LIMIT", "DRIVE_STATUS"]


def read(func, *args):
    try:
        value = func(*args)
        return f"{value:.4f}" if isinstance(value, float) else str(value)
    except TUA.TrioConnectionError as e:
        return "not available (" + str(e.args[0] if e.args else e) + ")"


def run():
    with connect() as conn:
        print("\nSYSTEM")
        for p in SYSTEM:
            print(f"  {p}: {read(getattr(conn, 'GetSystemParameter_' + p))}")
        for i in (0, 1):
            print(f"  MOTION_ERROR({i}): {read(conn.GetSystemParameter_MOTION_ERROR, i)}")
        for name, axis in zip(NAMES, AXES):
            print(f"\n{name} (axis {axis})")
            for p in AXIS:
                print(f"  {p}: {read(getattr(conn, 'GetAxisParameter_' + p), axis)}")
        print("\nALL AXES: number, type, measured position, demand position")
        for axis in range(16):
            print(f"  {axis:2}  {read(conn.GetAxisParameter_ATYPE, axis)}"
                  f"  {read(conn.GetAxisParameter_MPOS, axis)}  {read(conn.GetAxisParameter_DPOS, axis)}")
        print("\nREPORT DONE. Nothing was moved or changed.")


main(run)
