"""Move to absolute targets, all axes together. Not guaranteed to be a straight toolpath."""
from tal_robot import AXES, main, parse_values, run_move


def send(conn, values):
    conn.SetMultiAxisBase(AXES)
    conn.MoveAbsMulti(values)


values, large = parse_values("move_linear_abs.py J1 J2 J3 J4 J5")
main(lambda: run_move("absolute", values, large, send))
