"""Move each joint 5 units out and back, one at a time, while RViz (live) follows.
One MOVE per joint. X was not tested before, so it first does 1 unit and asks if that looked right.
Some joints only:  python demo.py U V"""
import sys
import time

from jog import MAX_SPEED, MAX_TOTAL, check_frame, send_step
from tal_robot import AXES, NAMES, TOLERANCE, RobotError, check_ready, connect, demanded, main, not_referenced

STEP = 5.0
ORDER = ["U", "V", "Z", "Y", "X"]       # wrist first, base last


def out_and_back(conn, index, step):
    name, start = NAMES[index], demanded(conn)[index]
    for change in (step, -step):
        check_ready(conn, need_home=False)
        send_step(conn, index, change)
        print(f"  {name} = {demanded(conn)[index]:.3f}")
        time.sleep(1)
    if abs(demanded(conn)[index] - start) > TOLERANCE:
        raise RobotError(f"{name} did not come back to {start:.3f}.")


def joint(name):
    index = NAMES.index(name)
    with connect() as conn:
        check_ready(conn, need_home=False)
        check_frame(conn)
        start, speed = demanded(conn), conn.GetAxisParameter_SPEED(AXES[index])
        if not 0 < speed <= MAX_SPEED:
            raise RobotError(f"Speed on {name} is {speed:g}; the limit here is {MAX_SPEED:g}.")
        if not_referenced(conn) and abs(start[index] + STEP) > MAX_TOTAL:
            raise RobotError(f"{name} would go past {MAX_TOTAL:g} units from its power-on position.")
        for step in ([1.0, STEP] if name == "X" else [STEP]):
            print(f"\n{name}: {start[index]:.3f} -> {start[index] + step:.3f} -> {start[index]:.3f} at speed {speed:g}")
            if input("Everyone clear, hand on the emergency stop? Type MOVE: ").strip() != "MOVE":
                sys.exit("Stopped. Nothing more was sent.")
            if max(abs(a - b) for a, b in zip(demanded(conn), start)) > 1e-3:
                raise RobotError("Position changed while waiting. Run the command again.")
            out_and_back(conn, index, step)
            if step != STEP and input("Did that look right and safe? (y/n) ").strip().lower() != "y":
                sys.exit("Stopped. Do not continue until you know why.")


def run():
    names = [a.upper() for a in sys.argv[1:]] or ORDER
    if any(n not in ORDER for n in names):
        sys.exit("Joints must be from: " + " ".join(ORDER))
    for name in names:
        joint(name)
    print("\nDEMO DONE. Every joint is back where it started.")


main(run)
