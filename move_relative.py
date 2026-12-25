"""Move all five axes by an increment: python move_relative.py 0 0 0 1 0"""
from tal_robot import AXES, main, parse_values, run_move


def send(conn, values):
    conn.SetMultiAxisBase(AXES)
    conn.MoveRelMulti(values)


values, large = parse_values("move_relative.py dJ1 dJ2 dJ3 dJ4 dJ5")
main(lambda: run_move("relative", values, large, send))
