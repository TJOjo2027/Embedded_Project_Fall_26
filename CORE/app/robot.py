"""Robot application integration for the drive and arm subsystems."""

try:
    from . import config
except ImportError:
    import config


class RobotApplication:
    """Coordinate arm and drive state before MQTT command routing is added."""

    IDLE = "IDLE"
    ACTIVE = "ACTIVE"

    def __init__(self, robot_id=None, drive=None, arm=None, speed_level=None):
        self.robot_id = robot_id
        self.state = self.IDLE
        self.speed_level = (
            config.SPEED_DEFAULT if speed_level is None else speed_level
        )
        self.drive = drive
        self.arm = arm

    def initialize_hardware(self):
        """Create the real drive and arm objects only when hardware is needed."""
        if self.drive is None:
            from CORE.subsystems.drive.drive import car

            name = f"robot{self.robot_id}" if self.robot_id is not None else "robot"
            self.drive = car(name=name)

        if self.arm is None:
            from CORE.subsystems.arm.arm import Arm

            self.arm = Arm()

    def enter_idle(self):
        """Stop all motion and leave this robot waiting for selection."""
        self.state = self.IDLE
        self.stop_all()

    def enter_active(self):
        """Accept drive and arm commands while this robot is selected."""
        self.state = self.ACTIVE

    def set_selected(self, selected):
        if selected:
            self.enter_active()
        else:
            self.enter_idle()

    def set_speed_level(self, speed_level):
        self.speed_level = max(
            config.SPEED_MIN,
            min(config.SPEED_MAX, int(speed_level)),
        )

    def speed_percent(self):
        """Map the ICD speed level 1-5 to the drive subsystem's 0-100 scale."""
        level = max(config.SPEED_MIN, min(config.SPEED_MAX, self.speed_level))
        return int(level * 20)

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
            self.arm.stop_all()
            return True

        if command_state == "stop":
            self.arm.stop_all()
            return True
        if command_state not in ("start", "set"):
            return False

        if action == "up":
            self.arm.move_up()
        elif action == "down":
            self.arm.move_down()
        elif action == "rotate_ccw":
            self.arm.rotate_left()
        elif action == "rotate_cw":
            self.arm.rotate_right()
        elif action == "claw_toggle":
            self.arm.toggle_claw()
        else:
            return False

        return True

    def stop_all(self):
        """Use the same safety action for idle, shutdown, and timeout cases."""
        if self.drive is not None:
            self.drive.stop()
        if self.arm is not None:
            self.arm.stop_all()

    def shutdown(self):
        """Stop the robot and leave it idle."""
        self.enter_idle()


# MQTT integration point: later subscribe to:
# - Italian_Sando/robot<N>/cmd/drive
# - Italian_Sando/robot<N>/cmd/claw
# Decode JSON and call handle_drive_command() or handle_claw_command().
# A retained/status heartbeat callback should call set_selected().


if __name__ == "__main__":
    # Hardware startup and MQTT callbacks intentionally remain TODO.
    # This file should not connect to the broker or move hardware until a
    # separate robot startup method is added.
    print("[ROBOT] Arm and drive integration stubs are ready; MQTT is disabled")
