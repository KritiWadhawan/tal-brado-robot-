"""Print speed settings for each axis. Sends no movement."""
from tal_robot import AXES, NAMES, connect, main


def run():
    with connect() as conn:
        for n, a in zip(NAMES, AXES):
            print(f"{n} (axis {a}): speed {conn.GetAxisParameter_SPEED(a):.3f}, "
                  f"accel {conn.GetAxisParameter_ACCEL(a):.3f}, decel {conn.GetAxisParameter_DECEL(a):.3f}")


main(run)
