import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))

from robot import RobotApplication


class FakeDrive:
    def __init__(self):
        self.calls = []

    def yMove(self, direction, speed):
        self.calls.append(("yMove", direction, speed))

    def xMove(self, direction, speed):
        self.calls.append(("xMove", direction, speed))

    def rotate(self, direction, speed):
        self.calls.append(("rotate", direction, speed))

    def stop(self):
        self.calls.append(("stop",))


class FakeArm:
    def __init__(self):
        self.calls = []

    def move_up(self):
        self.calls.append(("move_up",))

    def move_down(self):
        self.calls.append(("move_down",))

    def rotate_left(self):
        self.calls.append(("rotate_left",))

    def rotate_right(self):
        self.calls.append(("rotate_right",))

    def toggle_claw(self):
        self.calls.append(("toggle_claw",))

    def stop_all(self):
        self.calls.append(("stop_all",))


class RobotApplicationTests(unittest.TestCase):
    def setUp(self):
        self.drive = FakeDrive()
        self.arm = FakeArm()
        self.robot = RobotApplication(
            robot_id=1,
            drive=self.drive,
            arm=self.arm,
        )

    def test_idle_robot_ignores_commands_and_stops_motion(self):
        handled = self.robot.handle_drive_command({
            "action": "forward",
            "state": "start",
        })

        self.assertFalse(handled)
        self.assertEqual(self.robot.state, self.robot.IDLE)
        self.assertEqual(self.drive.calls, [])

    def test_selection_enters_active_and_forwards_drive_command(self):
        self.robot.set_selected(True)

        handled = self.robot.handle_drive_command({
            "action": "forward",
            "state": "start",
            "speed_level": 4,
        })

        self.assertTrue(handled)
        self.assertEqual(self.drive.calls, [("yMove", "forward", 80)])

    def test_drive_stop_and_stop_all_are_safe(self):
        self.robot.set_selected(True)

        self.robot.handle_drive_command({
            "action": "left",
            "state": "start",
        })
        self.robot.handle_drive_command({
            "action": "forward",
            "state": "stop",
        })
        self.robot.handle_drive_command({
            "action": "stop_all",
            "state": "stop",
        })

        self.assertEqual(
            self.drive.calls,
            [("xMove", "left", 60), ("stop",), ("stop",)],
        )

    def test_arm_commands_are_forwarded_when_active(self):
        self.robot.set_selected(True)

        self.robot.handle_claw_command({
            "action": "up",
            "state": "start",
        })
        self.robot.handle_claw_command({
            "action": "claw_toggle",
            "state": "set",
        })

        self.assertEqual(
            self.arm.calls,
            [("move_up",), ("toggle_claw",)],
        )

    def test_deselection_stops_drive_and_arm(self):
        self.robot.set_selected(True)
        self.robot.set_selected(False)

        self.assertEqual(self.robot.state, self.robot.IDLE)
        self.assertEqual(self.drive.calls, [("stop",)])
        self.assertEqual(self.arm.calls, [("stop_all",)])


if __name__ == "__main__":
    unittest.main()
