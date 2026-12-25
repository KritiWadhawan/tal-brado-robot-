"""Read the five axis positions. Sends no movement."""
from tal_robot import NAMES, connect, demanded, main, measured


def run():
    with connect() as conn:
        for n, m, d in zip(NAMES, measured(conn), demanded(conn)):
            print(f"{n} = {m:.3f}   (demand {d:.3f})")


main(run)
