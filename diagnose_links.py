"""Read-only: how virtual axes 8-13 link to motor axes 0-4, and which programs run.
Uses only read calls: no movement, no program is started or stopped, nothing is changed.
Each part uses its own connection, so one unsupported request cannot spoil the rest."""
import time

from tal_robot import TUA, connect, main

AXIS = ["MTYPE", "NTYPE", "ADDAX_AXIS", "LINK_AXIS", "FRAME", "AXIS_ENABLE", "UNITS", "SPEED",
        "FS_LIMIT", "RS_LIMIT", "DATUM_IN", "FWD_IN", "REV_IN", "AXISSTATUS"]


class Lost(Exception):
    pass


def attempt(func, *args):
    try:
        return str(func(*args))
    except TUA.TrioConnectionError as e:
        text = str(e.args[0] if e.args else e)
        if "No connection" in text or "unexpected response" in text:
            raise Lost(text)
        return "n/a (" + text + ")"


def section(title, body):
    print("\n" + title)
    try:
        with connect() as conn:
            body(conn)
    except Lost as e:
        print("   part stopped early:", e)
    except TUA.TrioConnectionError as e:
        print("   could not connect:", e.args[0] if e.args else e)
    time.sleep(1)


def axis_part(axis):
    def body(conn):
        for p in AXIS:
            print(f"   {p}={attempt(getattr(conn, 'GetAxisParameter_' + p), axis)}", flush=True)
    return body


def processes(conn):
    for i in range(22):
        status = attempt(conn.GetProcessParameter_PROC_STATUS, i)
        if status.startswith("n/a"):
            print(f"   process {i}: {status}")
            break
        if status != "0" and "Stopped" not in status:
            print(f"   process {i}: {status}, line {attempt(conn.GetProcessParameter_PROC_LINE, i)}")
    print("   (stopped processes are not listed)")


def stored(conn):
    def show(info, *rest):
        print("  ", [f"{n}={getattr(info, n)}" for n in dir(info)
                     if not n.startswith("_") and not callable(getattr(info, n))], *rest)
    print("   result:", attempt(conn.Dir, show))


def run():
    for axis in [0, 1, 2, 3, 4, 8, 9, 10, 11, 12, 13]:
        section(f"AXIS {axis}", axis_part(axis))
    section("PROCESSES", processes)
    section("PROGRAMS STORED", stored)
    print("\nREPORT DONE. Nothing was moved or changed.")


main(run)
