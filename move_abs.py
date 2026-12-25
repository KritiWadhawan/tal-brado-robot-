"""Move to absolute targets, one axis at a time, X first."""
from tal_robot import AXES, main, parse_values, run_move, wait_idle


def send(conn, values):
    for axis, value in zip(AXES, values):
        conn.MoveAbs(value, axis)
        wait_idle(conn)


values, large = parse_values("move_abs.py J1 J2 J3 J4 J5")
main(lambda: run_move("absolute", values, large, send))
