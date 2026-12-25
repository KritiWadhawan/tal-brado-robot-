"""Guided check of all five joints: 1 unit out and back, one joint at a time.
Every movement goes through jog.py, with its checks and its own MOVE confirmation.
Writes your notes to joint_results.txt.   Start partway with e.g.: python test_joints.py Z Y X"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ["U", "V", "Z", "Y", "X"]      # wrist first, big joints last


def jog(axis, step):
    return subprocess.run([sys.executable, str(HERE / "jog.py"), axis, str(step)]).returncode


def stop(axis, why):
    sys.exit(f"\nTEST STOPPED at {axis}: {why}")


def run():
    axes = [a.upper() for a in sys.argv[1:]] or ORDER
    if any(a not in ORDER for a in axes):
        sys.exit("Axes must be from: " + " ".join(ORDER))
    results = HERE / "joint_results.txt"
    for axis in axes:
        print(f"\n===== {axis}: out by 1 unit =====")
        if jog(axis, 1) != 0:
            stop(axis, "the first move was cancelled, refused or failed. See the message above.")
        part = input("Which part moved, and which way? ").strip()
        size = input("Roughly how far? ").strip()
        ok = input("Did it look right and safe? (y/n) ").strip().lower() == "y"
        with results.open("a") as f:
            f.write(f"{axis} +1: moved={part or '?'}; distance={size or '?'}; ok={'yes' if ok else 'NO'}\n")
        if not ok:
            stop(axis, f"you said it did not look right. {axis} is still 1 unit out. Do not continue.")
        print(f"\n===== {axis}: back by 1 unit =====")
        if jog(axis, -1) != 0:
            stop(axis, f"the return move was not completed. {axis} may still be 1 unit out.")
        if input("Did it return to where it started? (y/n) ").strip().lower() != "y":
            stop(axis, "it did not return correctly. Do not continue.")
    print(f"\nALL REQUESTED JOINTS TESTED. Notes saved in {results}\n")
    print(results.read_text())


try:
    run()
except (KeyboardInterrupt, EOFError):
    sys.exit("\nTest interrupted. The last joint may be 1 unit out.")
