"""Sliders that MOVE THE REAL ROBOT, one joint at a time, when a slider is released.

Nothing moves until ENABLE ROBOT is pressed and confirmed. STOP, or any key, stops the move.
Only this program talks to the controller while it is open; RViz (live) follows it.
"""
import queue
import signal
import sys
import threading
import time
from pathlib import Path

sys.path += [str(p) for p in (Path(__file__).resolve().parent / ".venv/lib").glob("python3*/site-packages")]

from python_qt_binding.QtCore import Qt, QTimer
from python_qt_binding.QtWidgets import (QApplication, QGridLayout, QLabel, QMessageBox, QPushButton,
                                         QSlider, QVBoxLayout, QWidget)

from jog import MAX_SPEED, check_frame, send_step
from tal_robot import (AXES, NAMES, RobotError, TUA, check_ready, connect, demanded, not_referenced,
                       share_position)

RANGE = 10.0          # units either side of the power-on position
SCALE = 10            # slider steps per unit
IDLE_LIMIT = 120      # seconds without a move before the robot is disabled again


class StopPressed(RobotError):
    pass


class Robot(threading.Thread):
    """All controller calls happen in this one thread."""

    def __init__(self):
        super().__init__(daemon=True)
        self.jobs = queue.Queue()
        self.stop = threading.Event()
        self.quit = threading.Event()
        self.units = None          # latest positions
        self.moving = False
        self.message = "Connecting..."
        self.failed = False
        self.trips = 0             # goes up whenever the panel must disable itself

    def poll(self, conn):
        share_position(conn)
        self.units = demanded(conn)
        if self.stop.is_set() or self.quit.is_set():
            raise StopPressed("Stop pressed.")

    def trip(self, text):
        self.message = text
        self.trips += 1

    def run(self):
        try:
            with connect() as conn:
                self.prepare(conn)
                while not self.quit.is_set():
                    try:
                        index, target = self.jobs.get(timeout=0.3)
                    except queue.Empty:
                        share_position(conn)
                        self.units = demanded(conn)
                        continue
                    self.move(conn, index, target)
        except (RobotError, TUA.TrioConnectionError, OSError) as e:
            self.failed = True
            self.trip(f"Ended: {e}  Close this window and check the robot.")
        finally:
            self.moving = False

    def prepare(self, conn):
        check_ready(conn, need_home=False)
        check_frame(conn)
        if not not_referenced(conn):
            raise RobotError("The robot is homed, so its numbers mean something else. These sliders are not for that.")
        self.units = demanded(conn)
        if any(abs(u) > RANGE for u in self.units):
            raise RobotError(f"A joint is already more than {RANGE:g} units from its power-on position.")
        self.message = "Connected. Robot is DISABLED."

    def move(self, conn, index, target):
        name = NAMES[index]
        try:
            self.poll(conn)
            check_ready(conn, need_home=False)
            check_frame(conn)
            speed = conn.GetAxisParameter_SPEED(AXES[index])
            if not 0 < speed <= MAX_SPEED:
                raise RobotError(f"Speed on {name} is {speed:g}; the limit is {MAX_SPEED:g}.")
            target = max(-RANGE, min(RANGE, target))
            step = target - demanded(conn)[index]
            if abs(step) < 0.05:
                return
            self.message = f"Moving {name} to {target:.1f}"
            send_step(conn, index, step, self.poll)
            self.message = f"{name} is at {demanded(conn)[index]:.1f}"
        except StopPressed:
            self.settle(conn)
            self.trip("STOPPED. Robot is disabled.")
        except RobotError as e:
            self.settle(conn)
            self.trip(f"STOPPED: {e}")
        finally:
            self.moving = False

    def settle(self, conn):
        """After a stop, wait for standstill so the sliders show the true position."""
        end = time.monotonic() + 3
        while time.monotonic() < end and not all(conn.GetAxisParameter_IDLE(a) for a in AXES):
            time.sleep(0.05)
        share_position(conn)
        self.units = demanded(conn)


class Slider(QSlider):
    def wheelEvent(self, event):
        event.ignore()         # scrolling must never move the robot


class Panel(QWidget):
    def __init__(self, robot):
        super().__init__()
        self.robot, self.enabled, self.trips, self.last_move = robot, False, 0, 0.0
        self.setWindowTitle("REAL ROBOT sliders")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.enable_button = QPushButton("ENABLE ROBOT")
        self.enable_button.clicked.connect(self.toggle)
        self.stop_button = QPushButton("STOP  (or press any key)")
        self.stop_button.setMinimumHeight(70)
        self.stop_button.setStyleSheet("background:#c00000;color:white;font-size:20px;font-weight:bold")
        self.stop_button.pressed.connect(self.stop)
        self.status = QLabel()
        self.status.setWordWrap(True)
        grid, self.sliders, self.values = QGridLayout(), [], []
        for i, name in enumerate(NAMES):
            slider = Slider(Qt.Orientation.Horizontal)
            slider.setRange(int(-RANGE * SCALE), int(RANGE * SCALE))
            slider.setPageStep(0)      # clicking beside the handle does nothing
            slider.setSingleStep(0)
            slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            slider.setMinimumWidth(360)
            slider.sliderReleased.connect(lambda i=i: self.released(i))
            value = QLabel("-")
            value.setMinimumWidth(170)
            grid.addWidget(QLabel(name), i, 0)
            grid.addWidget(slider, i, 1)
            grid.addWidget(value, i, 2)
            self.sliders.append(slider)
            self.values.append(value)
        for button in (self.enable_button, self.stop_button):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout = QVBoxLayout(self)
        layout.addWidget(self.enable_button)
        layout.addLayout(grid)
        layout.addWidget(self.status)
        layout.addWidget(self.stop_button)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(100)
        self.refresh()

    def confirm(self):
        yes, no = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No
        return QMessageBox.question(
            self, "Move the real robot?",
            "Releasing a slider will move the REAL arm.\n\nLab in-charge present?\nEveryone out of reach?\n"
            "A hand on the emergency stop?", yes | no, no) == yes

    def toggle(self):
        if self.enabled:
            self.enabled = False
            self.stop()
        elif self.robot.units is not None and not self.robot.failed and not self.robot.moving and self.confirm():
            self.robot.stop.clear()
            self.trips = self.robot.trips
            self.enabled, self.last_move = True, time.monotonic()
            self.robot.message = "ENABLED. Drag a slider and let go to move that joint."

    def released(self, index):
        target = self.sliders[index].value() / SCALE
        if self.enabled and not self.robot.moving and not self.robot.stop.is_set():
            self.robot.moving = True
            self.last_move = time.monotonic()
            self.robot.jobs.put((index, target))
        self.refresh()

    def stop(self):
        self.robot.stop.set()
        self.enabled = False
        if not self.robot.moving and not self.robot.failed:
            self.robot.message = "Robot is DISABLED."

    def keyPressEvent(self, event):
        self.stop()

    def refresh(self):
        robot = self.robot
        if robot.trips != self.trips or robot.failed:
            self.trips, self.enabled = robot.trips, False
        if robot.moving:
            self.last_move = time.monotonic()
        elif self.enabled and time.monotonic() - self.last_move > IDLE_LIMIT:
            self.stop()
            robot.message = "Disabled after 2 minutes without a move."
        can_drag = self.enabled and not robot.moving
        for i, slider in enumerate(self.sliders):
            if robot.units is not None:
                if not robot.moving and not slider.isSliderDown():
                    slider.setValue(round(robot.units[i] * SCALE))
                self.values[i].setText(f"now {robot.units[i]:.1f}   target {slider.value() / SCALE:.1f}")
            slider.setEnabled(can_drag)
        self.enable_button.setText("DISABLE ROBOT" if self.enabled else "ENABLE ROBOT")
        self.enable_button.setEnabled(self.enabled or not (robot.failed or robot.moving or robot.units is None))
        self.status.setText(robot.message)

    def closeEvent(self, event):
        self.robot.stop.set()
        self.robot.quit.set()
        self.robot.join(8)
        event.accept()


def main():
    app = QApplication(sys.argv[:1])
    robot = Robot()
    panel = Panel(robot)
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda *_: panel.close())
    robot.start()
    panel.show()
    (app.exec if hasattr(app, "exec") else app.exec_)()
    return 1 if robot.failed else 0


if __name__ == "__main__":
    sys.exit(main())
