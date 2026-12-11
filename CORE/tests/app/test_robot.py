import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))

import CORE.app.robot as robot
from CORE.app.robot import RobotApplication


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
        self.claw_open = False

    def move_up(self, use_time=1000, increment=1):
        self.calls.append(("move_up",))

    def move_down(self, use_time=1000, increment=1):
        self.calls.append(("move_down",))

    def rotate_left(self, use_time=1000):
        self.calls.append(("rotate_left",))

    def rotate_right(self, use_time=1000):
        self.calls.append(("rotate_right",))

    def toggle_claw(self):
        self.calls.append(("toggle_claw",))
        self.claw_open = not self.claw_open

    def open_claw(self):
        self.calls.append(("open_claw",))
        self.claw_open = True

    def close_claw(self):
        self.calls.append(("close_claw",))
        self.claw_open = False

    def stop_all(self):
        self.calls.append(("stop_all",))

    def set_buzzer(self, on):
        self.calls.append(("set_buzzer", on))

    def stop_arm(self):
        self.calls.append(("stop_arm",))

    def stop_rotation(self):
        self.calls.append(("stop_rotation",))

    def return_to_start(self, use_time=1000):
        self.calls.append(("return_to_start", use_time))

    def initialize_servo_4(self):
        self.calls.append(("initialize_servo_4",))

    def initialize_start_position(self, use_time=500):
        self.calls.append(("initialize_start_position", use_time))



class FakeMqtt:
    def __init__(self):
        self.subscriptions = {}
        self.published = []
        self.connected = False

    def subscribe(self, topic, callback):
        self.subscriptions[topic] = callback

    def connect(self, timeout=10):
        self.connected = True

    def publish(self, topic, payload, qos=1, retain=False):
        self.published.append((topic, payload, qos, retain))
        return True

    def disconnect(self):
        self.connected = False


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

    def test_hardware_initialization_homes_arm_once_at_startup(self):
        self.robot.initialize_hardware()

        self.assertEqual(
            self.arm.calls,
            [("initialize_start_position", 500)],
        )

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

    def test_claw_only_moves_on_set_toggle_and_duplicate_state_is_safe(self):
        self.robot.set_selected(True)
        self.arm.calls.clear()

        self.assertFalse(self.robot.handle_claw_command({
            "action": "claw_toggle",
            "state": "start",
            "claw_open": True,
        }))
        self.assertEqual(self.arm.calls, [])

        command = {
            "action": "claw_toggle",
            "state": "set",
            "claw_open": True,
        }
        self.assertTrue(self.robot.handle_claw_command(command))
        self.assertTrue(self.robot.handle_claw_command(command))

        self.assertEqual(self.arm.calls, [("open_claw",)])
        self.assertTrue(self.arm.claw_open)

        command["claw_open"] = False
        self.robot.handle_claw_command(command)
        self.assertEqual(self.arm.calls, [("open_claw",), ("close_claw",)])
        self.assertFalse(self.arm.claw_open)

    def test_arm_rotation_mapping_is_physical_direction(self):
        self.robot.set_selected(True)

        self.robot.handle_claw_command({
            "action": "rotate_ccw",
            "state": "start",
        })
        self.robot.handle_claw_command({
            "action": "rotate_cw",
            "state": "start",
        })

        self.assertEqual(
            self.arm.calls,
            [("rotate_right",), ("rotate_left",)],
        )

    def test_rotation_stop_does_not_hold_or_move_arm_joints(self):
        self.robot.set_selected(True)
        self.robot._mqtt_running = True

        self.robot.handle_claw_command({
            "action": "rotate_ccw",
            "state": "start",
        })
        self.robot.handle_claw_command({
            "action": "rotate_ccw",
            "state": "stop",
        })

        self.assertIn("stop_rotation", [call[0] for call in self.arm.calls])
        self.assertNotIn("stop_arm", [call[0] for call in self.arm.calls])
        self.assertNotIn("stop_all", [call[0] for call in self.arm.calls])

    def test_up_and_rotation_can_be_active_together(self):
        self.robot.set_selected(True)
        self.robot._mqtt_running = True

        self.robot.handle_claw_command({
            "action": "up",
            "state": "start",
        })
        self.robot.handle_claw_command({
            "action": "rotate_ccw",
            "state": "start",
        })

        self.assertIn("up", self.robot._arm_active_actions)
        self.assertIn("rotate_ccw", self.robot._arm_active_actions)

        self.robot.handle_claw_command({
            "action": "up",
            "state": "stop",
        })

        self.assertNotIn("up", self.robot._arm_active_actions)
        self.assertIn("rotate_ccw", self.robot._arm_active_actions)
        self.robot.handle_claw_command({
            "action": "rotate_ccw",
            "state": "stop",
        })

    def test_deselection_stops_drive_and_arm(self):
        self.robot.set_selected(True)
        self.robot.set_selected(False)

        self.assertEqual(self.robot.state, self.robot.IDLE)
        self.assertEqual(self.drive.calls, [("stop",)])
        self.assertEqual(self.arm.calls, [("stop_all",)])

    def test_repeated_deselection_does_not_repeat_stop(self):
        self.robot.set_selected(True)
        self.robot.set_selected(False)
        self.robot.set_selected(False)

        self.assertEqual(self.drive.calls, [("stop",)])
        self.assertEqual(self.arm.calls, [("stop_all",)])

    def test_buzzer_command_updates_state_and_hardware_when_active(self):
        handled = self.robot.handle_buzzer_command({
            "action": "buzzer",
            "state": "set",
            "buzzer_on": True,
        })
        self.assertFalse(handled)

        self.robot.set_selected(True)
        handled = self.robot.handle_buzzer_command({
            "action": "buzzer",
            "state": "set",
            "buzzer_on": True,
        })
        self.assertTrue(handled)
        self.assertTrue(self.robot.buzzer_on)
        self.assertEqual(self.arm.calls, [("set_buzzer", True)])

    def test_mqtt_subscribes_to_numeric_robot_topics_and_status(self):
        mqtt = FakeMqtt()
        robot_app = RobotApplication(robot_id="BRONNY", mqtt=mqtt)

        robot_app.initialize_mqtt()

        self.assertEqual(set(mqtt.subscriptions), {
            "Italian_Sando/robot1/cmd/drive",
            "Italian_Sando/robot1/cmd/claw",
            "Italian_Sando/robot1/cmd/buzzer",
            "Italian_Sando/operator/status",
        })

        robot_app.on_status_message(
            "Italian_Sando/operator/status",
            '{"online": true, "selected_robot": 1}',
        )
        self.assertEqual(robot_app.state, robot_app.ACTIVE)

        robot_app.on_status_message(
            "Italian_Sando/operator/status",
            '{"online": true, "selected_robot": 2}',
        )
        self.assertEqual(robot_app.state, robot_app.IDLE)

        robot_app.shutdown_mqtt()

    def test_main_initializes_idle_robot_and_shuts_down_on_interrupt(self):
        events = []

        class FakeApplication:
            def __init__(self, robot_id):
                events.append(("create", robot_id))

            def initialize_hardware(self):
                events.append(("initialize",))

            def enter_idle(self):
                events.append(("idle",))

            def shutdown(self):
                events.append(("shutdown",))

        with (
            patch.object(robot, "RobotApplication", FakeApplication),
            patch.object(robot.time, "sleep", side_effect=KeyboardInterrupt),
        ):
            result = robot.main(["LEBRON"])

        self.assertEqual(result, 0)
        self.assertEqual(events, [
            ("create", "LEBRON"),
            ("initialize",),
            ("idle",),
            ("shutdown",),
        ])

    def test_camera_starts_and_publishes_online_status(self):
        class FakeCamera:
            def __init__(self):
                self.started = False
                self.stopped = False

            def start(self):
                self.started = True

            def stop(self):
                self.stopped = True

            def get_stream_url(self):
                return "http://192.168.6.168:5000/video_feed"

        mqtt = FakeMqtt()
        camera = FakeCamera()
        robot_app = RobotApplication(robot_id="BRONNY", mqtt=mqtt, camera=camera)

        robot_app.initialize_camera()

        self.assertTrue(camera.started)
        topic, payload, qos, retain = mqtt.published[-1]
        self.assertEqual(topic, "Italian_Sando/robot1/camera/url")
        self.assertEqual(payload["robot_id"], 1)
        self.assertTrue(payload["online"])
        self.assertEqual(payload["url"], "http://192.168.6.168:5000/video_feed")

        robot_app.shutdown()

        self.assertTrue(camera.stopped)
        topic, payload, qos, retain = mqtt.published[-1]
        self.assertFalse(payload["online"])


if __name__ == "__main__":
    unittest.main()
