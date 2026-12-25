"""Show whether the controller looks ready to move. Sends no movement."""
from tal_robot import AXES, NAMES, check_ready, connect, faults, main


def run():
    with connect() as conn:
        print("Drives enabled (WDOG):", bool(conn.GetSystemParameter_WDOG()))
        print("Axis faults:", ", ".join(faults(conn)) or "none")
        for n, a in zip(NAMES, AXES):
            print(f"{n} (axis {a}): idle={conn.GetAxisParameter_IDLE(a)}, "
                  f"status={conn.GetAxisParameter_AXISSTATUS(a)!r}")
        check_ready(conn)
        print("READY: enabled, no axis faults, idle.")


main(run)
