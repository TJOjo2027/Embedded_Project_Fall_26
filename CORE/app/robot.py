"""Robot application integration for the drive and arm subsystems."""

import argparse
import json
import sys
import threading
import time
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    from . import config
except ImportError:
    import config

try:
    if __package__:
        from .mqtt_client import MqttClient
    else:
        from mqtt_client import MqttClient
except ModuleNotFoundError:
    MqttClient = None


class RobotApplication:
    """Coordinate arm and drive state before MQTT command routing is added."""

    IDLE = "IDLE"
    ACTIVE = "ACTIVE"
    ARM_MOTION_INTERVAL = 0.1
    ARM_MOTION_INCREMENT = 0.3
    ARM_SERVO_MOVE_TIME_MS = 50
    ROTATION_SERVO_MOVE_TIME_MS = 75

    def __init__(
        self,
        robot_id=None,
        drive=None,
        arm=None,
        camera=None,
        speed_level=None,
        mqtt=None,
    ):
        if robot_id is not None:
            robot_id = config.RobotId(robot_id).value
        self.robot_id = robot_id
        self.robot_number = self._robot_number(robot_id)
        self.state = self.IDLE
        self.speed_level = (
            config.SPEED_DEFAULT if speed_level is None else speed_level
        )
        self.drive = drive
        self.arm = arm
        self.camera = camera
        self.mqtt = mqtt
        self._mqtt = mqtt
        self._mqtt_running = False
        self._watchdog_thread = None
        self._last_status_time = time.monotonic()
        self.buzzer_on = False
        self._arm_motion_thread = None
        self._arm_motion_stop = None
        self._arm_active_actions = set()
        self._arm_motion_lock = threading.Lock()
        self._selection_lock = threading.Lock()

    @staticmethod
    def _robot_number(robot_id):
        if robot_id is None:
            return None
        if config.RobotId(robot_id) == config.RobotId.BRONNY:
            return 1
        if config.RobotId(robot_id) == config.RobotId.LEBRON:
            return 2
        return None

    def initialize_hardware(self):
        """Create the real drive and arm objects only when hardware is needed."""
        if self.drive is None:
            from CORE.subsystems.drive.drive import car

            name = self.robot_id if self.robot_id is not None else "robot"
            self.drive = car(name=name)

        if self.arm is None:
            from CORE.subsystems.arm.arm import Arm

            self.arm = Arm()
        if hasattr(self.arm, "initialize_start_position"):
            self.arm.initialize_start_position(use_time=500)

    def initialize_camera(self, camera=None):
        """Start the CameraSubsystem and register its HTTP stream URL."""
        if camera is not None:
            self.camera = camera

        if self.camera is None:
            try:
                from CORE.subsystems.camera.camera import CameraSubsystem
            except ModuleNotFoundError as error:
                raise RuntimeError("Camera subsystem dependencies are missing") from error

            self.camera = CameraSubsystem(
                robot_id=self.robot_number,
                port=5000,
                resolution=(640, 480),
                jpeg_quality=70,
                host_ip="0.0.0.0",
            )

        self.camera.start()
        self.publish_camera_status(online=True)

    def publish_camera_status(self, online):
        """Publish the ICD camera URL payload when MQTT is connected."""
        if self.camera is None or self.robot_number is None:
            return

        topic = config.topic("camera", robot=self.robot_number)
        payload = {
            "robot_id": self.robot_number,
            "url": self.camera.get_stream_url(),
            "online": bool(online),
        }

        if self.mqtt is not None and hasattr(self.mqtt, "publish"):
            self.mqtt.publish(topic, payload, qos=1, retain=True)

    def enter_idle(self):
        """Stop all motion and leave this robot waiting for selection."""
        self.state = self.IDLE
        self.stop_all()

    def enter_active(self):
        """Accept drive and arm commands while this robot is selected."""
        if self.state == self.ACTIVE:
            return
        self.state = self.ACTIVE

    def set_selected(self, selected):
        with self._selection_lock:
            if selected:
                if self.state == self.ACTIVE:
                    return
                self.enter_active()
            else:
                if self.state == self.IDLE:
                    return
                self.enter_idle()

    def set_speed_level(self, speed_level):
        self.speed_level = max(
            config.SPEED_MIN,
            min(config.SPEED_MAX, int(speed_level)),
        )

    def speed_percent(self):
        """Return the configured station speed as a direct 10-100 percent value."""
        return max(
            config.SPEED_MIN,
            min(config.SPEED_MAX, int(self.speed_level)),
        )

    def handle_drive_command(self, payload):
        """Apply one drive command payload to the drive subsystem."""
        if self.state != self.ACTIVE or not isinstance(payload, dict):
            return False
        if self.drive is None:
            return False

        action = payload.get(config.KEY_ACTION)
        command_state = payload.get(config.KEY_STATE)

        if action == "set_speed" and command_state == "set":
            self.set_speed_level(payload.get(config.KEY_SPEED, self.speed_level))
            return True

        if action == "stop_all":
            self.drive.stop()
            return True

        if command_state == "stop":
            self.drive.stop()
            return True
        if command_state != "start":
            return False

        if config.KEY_SPEED in payload:
            self.set_speed_level(payload[config.KEY_SPEED])

        speed = self.speed_percent()
        if action == "forward":
            self.drive.yMove("forward", speed)
        elif action == "backward":
            self.drive.yMove("backward", speed)
        elif action == "left":
            self.drive.xMove("left", speed)
        elif action == "right":
            self.drive.xMove("right", speed)
        elif action == "rotate_ccw":
            self.drive.rotate("ccw", speed)
        elif action == "rotate_cw":
            self.drive.rotate("cw", speed)
        else:
            return False

        return True

    def handle_claw_command(self, payload):
        """Apply one claw/arm command payload to the Arm subsystem."""
        if self.state != self.ACTIVE or not isinstance(payload, dict):
            return False
        if self.arm is None:
            return False

        action = payload.get(config.KEY_ACTION)
        command_state = payload.get(config.KEY_STATE)

        if action == "stop_all":
            self._stop_arm_motion(stop_everything=True)
            return True

        if command_state == "stop":
            self._stop_arm_motion(action)
            return True

        if action == "claw_toggle":
            if command_state != "set":
                return False
            claw_open = payload.get(config.KEY_CLAW_OPEN)
            if isinstance(claw_open, bool):
                if claw_open != self.arm.claw_open:
                    if claw_open:
                        self.arm.open_claw()
                    else:
                        self.arm.close_claw()
            else:
                self.arm.toggle_claw()
            return True

        if action not in ("up", "down", "rotate_ccw", "rotate_cw"):
            return False
        if command_state != "start":
            return False

        if command_state == "start" and self._mqtt_running:
            self._start_arm_motion(action)
        else:
            with self._arm_motion_lock:
                if action == "up":
                    self.arm.move_up()
                elif action == "down":
                    self.arm.move_down()
                elif action == "rotate_ccw":
                    # The physical mounting reverses the keyboard direction.
                    self.arm.rotate_right()
                elif action == "rotate_cw":
                    self.arm.rotate_left()

        return True

    def _start_arm_motion(self, action):
        """Add a held arm or rotation action to the concurrent motion set."""
        with self._arm_motion_lock:
            self._arm_active_actions.add(action)

        if self._arm_motion_thread is not None:
            return

        stop_event = threading.Event()
        self._arm_motion_stop = stop_event

        def move_repeatedly():
            while not stop_event.is_set():
                with self._arm_motion_lock:
                    active = set(self._arm_active_actions)

                    if "up" in active:
                        self.arm.move_up(
                            use_time=self.ARM_SERVO_MOVE_TIME_MS,
                            increment=self.ARM_MOTION_INCREMENT,
                        )
                    elif "down" in active:
                        self.arm.move_down(
                            use_time=self.ARM_SERVO_MOVE_TIME_MS,
                            increment=self.ARM_MOTION_INCREMENT,
                        )

                    if "rotate_ccw" in active:
                        self.arm.rotate_right(
                            use_time=self.ROTATION_SERVO_MOVE_TIME_MS,
                        )
                    elif "rotate_cw" in active:
                        self.arm.rotate_left(
                            use_time=self.ROTATION_SERVO_MOVE_TIME_MS,
                        )

                    if not active:
                        stop_event.set()

                if stop_event.wait(self.ARM_MOTION_INTERVAL):
                    break

        self._arm_motion_thread = threading.Thread(
            target=move_repeatedly,
            name=f"robot-{self.robot_id}-arm-motion",
            daemon=True,
        )
        self._arm_motion_thread.start()

    def _stop_arm_motion(self, action=None, stop_everything=False):
        """Stop one held arm action or all arm motion."""
        with self._arm_motion_lock:
            if stop_everything:
                self._arm_active_actions.clear()
            elif action is not None:
                self._arm_active_actions.discard(action)

            active_actions = set(self._arm_active_actions)

        if stop_everything:
            if self._arm_motion_stop is not None:
                self._arm_motion_stop.set()
            if self._arm_motion_thread is not None:
                self._arm_motion_thread.join(timeout=0.5)
            self._arm_motion_stop = None
            self._arm_motion_thread = None

            if self.arm is not None:
                with self._arm_motion_lock:
                    self.arm.stop_all()
            return

        if action in ("rotate_ccw", "rotate_cw"):
            if self.arm is not None:
                with self._arm_motion_lock:
                    if hasattr(self.arm, "stop_rotation"):
                        self.arm.stop_rotation()
                    else:
                        self.arm.stop_all()
        elif action in ("up", "down"):
            if self.arm is not None:
                with self._arm_motion_lock:
                    if hasattr(self.arm, "stop_arm"):
                        self.arm.stop_arm()
                    else:
                        self.arm.stop_all()

        if not active_actions:
            if self._arm_motion_stop is not None:
                self._arm_motion_stop.set()
            if self._arm_motion_thread is not None:
                self._arm_motion_thread.join(timeout=0.5)
            self._arm_motion_stop = None
            self._arm_motion_thread = None

    def handle_buzzer_command(self, payload):
        """Apply one buzzer command payload."""
        if self.state != self.ACTIVE or not isinstance(payload, dict):
            return False

        action = payload.get(config.KEY_ACTION)
        command_state = payload.get(config.KEY_STATE)
        if action != "buzzer" or command_state != "set":
            return False
        if config.KEY_BUZZER_ON not in payload:
            return False

        self.buzzer_on = bool(payload[config.KEY_BUZZER_ON])
        if self.arm is not None:
            self.arm.set_buzzer(self.buzzer_on)
        return True

    def initialize_mqtt(self, mqtt=None):
        """Connect MQTT and subscribe to this robot's command topics."""
        if mqtt is not None:
            self.mqtt = mqtt
            self._mqtt = mqtt

        if self.mqtt is None:
            if MqttClient is None:
                raise RuntimeError(
                    "paho-mqtt is required to run the robot MQTT integration"
                )
            self.mqtt = MqttClient(
                config.BROKER,
                config.PORT,
                config.KEEPALIVE,
                client_id=f"robot-{self.robot_id.lower()}",
            )
            self._mqtt = self.mqtt

        if self.robot_number is None:
            raise ValueError("MQTT requires a robot ID")

        drive_topic = config.topic(
            "command",
            robot=self.robot_number,
            subsystem="drive",
        )
        claw_topic = config.topic(
            "command",
            robot=self.robot_number,
            subsystem="claw",
        )
        buzzer_topic = config.topic(
            "command",
            robot=self.robot_number,
            subsystem="buzzer",
        )
        status_topic = config.topic("status")

        self.mqtt.subscribe(drive_topic, self.on_drive_command)
        self.mqtt.subscribe(claw_topic, self.on_claw_command)
        self.mqtt.subscribe(buzzer_topic, self.on_buzzer_command)
        self.mqtt.subscribe(status_topic, self.on_status_message)

        if hasattr(self.mqtt, "connect"):
            try:
                self.mqtt.connect(timeout=10)
            except TypeError:
                self.mqtt.connect()

        self._mqtt_running = True
        self._watchdog_thread = threading.Thread(
            target=self._heartbeat_watchdog,
            name=f"robot-{self.robot_id}-heartbeat-watchdog",
            daemon=True,
        )
        self._watchdog_thread.start()

    def _decode_payload(self, payload):
        if isinstance(payload, dict):
            return payload
        if isinstance(payload, bytes):
            payload = payload.decode("utf-8", errors="replace")
        if isinstance(payload, str):
            try:
                data = json.loads(payload)
                return data if isinstance(data, dict) else None
            except (json.JSONDecodeError, TypeError):
                return None
        return None

    def on_drive_command(self, topic, payload):
        data = self._decode_payload(payload)
        if data is not None:
            self.handle_drive_command(data)

    def on_claw_command(self, topic, payload):
        data = self._decode_payload(payload)
        if data is not None:
            self.handle_claw_command(data)

    def on_buzzer_command(self, topic, payload):
        data = self._decode_payload(payload)
        if data is not None:
            self.handle_buzzer_command(data)

    def on_status_message(self, topic, payload):
        data = self._decode_payload(payload)
        if data is None:
            return

        self._last_status_time = time.monotonic()
        if not data.get(config.KEY_ONLINE, False):
            self.set_selected(False)
            return

        selected = data.get(config.KEY_SELECTED)
        if selected is None:
            self.set_selected(False)
            return

        try:
            selected_name = config.RobotId(selected).value
        except (TypeError, ValueError):
            self.set_selected(False)
            return

        selected_number = self._robot_number(selected_name)
        self.set_selected(selected_number == self.robot_number)

    def _heartbeat_watchdog(self):
        while self._mqtt_running:
            elapsed = time.monotonic() - self._last_status_time
            if elapsed > 1.5:
                self.set_selected(False)
            time.sleep(0.1)

    def shutdown_mqtt(self):
        self._mqtt_running = False
        if self.mqtt is not None and hasattr(self.mqtt, "disconnect"):
            self.mqtt.disconnect()

    def stop_all(self):
        """Use the same safety action for idle, shutdown, and timeout states."""
        if self.drive is not None:
            try:
                self.drive.stop()
            except Exception:
                pass
        try:
            self._stop_arm_motion(stop_everything=True)
        except Exception:
            pass

    def shutdown(self):
        """Stop the robot and camera and leave it idle."""
        try:
            self.publish_camera_status(online=False)
        except Exception:
            pass

        if self.camera is not None:
            try:
                self.camera.stop()
            except Exception:
                pass

        self.stop_all()
        self.state = self.IDLE


def main(argv=None):
    """Start this robot in IDLE and wait for future MQTT integration.

    Run with ``python CORE/app/robot.py BRONNY`` (or ``LEBRON``)
    from the repository root.
    """
    parser = argparse.ArgumentParser(description="Run the robot control application")
    parser.add_argument(
        "robot_id",
        type=config.RobotId,
        choices=tuple(config.RobotId),
        metavar="BRONNY|LEBRON",
    )
    args = parser.parse_args(argv)

    application = RobotApplication(robot_id=args.robot_id.value)
    try:
        application.initialize_hardware()
        application.enter_idle()
        if hasattr(application, "initialize_mqtt"):
            application.initialize_mqtt()
        if hasattr(application, "initialize_camera"):
            application.initialize_camera()
        print(
            f"[ROBOT {args.robot_id}] IDLE; waiting for selection "
            "(MQTT connected)"
        )

        while True:
            # TODO: connect MQTT, subscribe to this robot's drive and claw
            # command topics, and update selection from the operator heartbeat.
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n[ROBOT {args.robot_id}] Shutdown requested")
    except (ConnectionError, OSError) as error:
        print(f"[ROBOT {args.robot_id}] MQTT connection failed: {error}")
        return 1
    except RuntimeError as error:
        print(f"[ROBOT {args.robot_id}] MQTT setup failed: {error}")
        return 1
    finally:
        try:
            application.shutdown()
        finally:
            if hasattr(application, "shutdown_mqtt"):
                application.shutdown_mqtt()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
