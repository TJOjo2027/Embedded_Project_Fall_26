from .servo import Servo


class Arm:
    """High-level control for the robot arm and claw."""

    def __init__(self, bus=None, servo_ids=None, deviations=None):
        # Open the Raspberry Pi I2C bus when no fake bus is supplied for testing.
        if bus is None:
            try:
                from smbus2 import SMBus
            except ImportError as error:
                raise RuntimeError("smbus2 is required to control the arm") from error
            bus = SMBus(1)

        # Match the physical servo IDs used in the precise servo orientation test.
        if servo_ids is None:
            servo_ids = {
                "claw": 1,
                "first": 3,
                "second": 4,
                "third": 5,
                "rotate": 6,
            }

        if deviations is None:
            deviations = {}

        # Keep the bus and each servo object separate for simple unit testing.
        self.bus = bus
        self.servo_ids = servo_ids
        self.claw_servo = Servo(
            servo_ids["claw"],
            bus,
            deviation=deviations.get("claw", 0),
            min_pulse_width=500,
            max_pulse_width=2500,
        )
        self.first_servo = Servo(
            servo_ids["first"],
            bus,
            deviation=deviations.get("first", 0),
            # First joint range demonstrated by the precise servo test.
            min_pulse_width=900,
            max_pulse_width=1500,
        )
        self.second_servo = Servo(
            servo_ids["second"],
            bus,
            deviation=deviations.get("second", 0),
            # Second joint range demonstrated by the precise servo test.
            min_pulse_width=2300,
            max_pulse_width=2500,
        )
        self.third_servo = Servo(
            servo_ids["third"],
            bus,
            deviation=deviations.get("third", 0),
            # Third joint range demonstrated by the precise servo test.
            min_pulse_width=1500,
            max_pulse_width=2155,
        )
        self.rotate_servo = Servo(
            servo_ids["rotate"],
            bus,
            deviation=deviations.get("rotate", 0),
            min_pulse_width=500,
            max_pulse_width=2500,
        )

        # Track the current position of each moving arm part.
        self.first_position = 1500
        self.second_position = 2500
        self.third_position = 1500
        self.rotate_position = 1500
        self.claw_open = False
        self.claw_open_pulse = 2500
        self.claw_closed_pulse = 500

    def move_up(self, use_time=1000):
        """Move all arm joints toward the raised position."""
        # The three joints move in opposite pulse directions to raise the arm.
        self.first_position = self.first_servo.set_position(
            self.first_position + 100,
            use_time,
        )
        self.second_position = self.second_servo.set_position(
            self.second_position + 100,
            use_time,
        )
        self.third_position = self.third_servo.set_position(
            self.third_position - 100,
            use_time,
        )

    def move_down(self, use_time=1000):
        """Move all arm joints toward the lowered position."""
        # Reverse the up movement to lower the arm while staying in each range.
        self.first_position = self.first_servo.set_position(
            self.first_position - 100,
            use_time,
        )
        self.second_position = self.second_servo.set_position(
            self.second_position - 100,
            use_time,
        )
        self.third_position = self.third_servo.set_position(
            self.third_position + 100,
            use_time,
        )

    def rotate_left(self, use_time=1000):
        # Servo 6 handles rotation; decrease its pulse to rotate left.
        self.rotate_position = self.rotate_servo.set_position(
            self.rotate_position - 100,
            use_time,
        )
        return self.rotate_position

    def rotate_right(self, use_time=1000):
        # Servo 6 handles rotation; increase its pulse to rotate right.
        self.rotate_position = self.rotate_servo.set_position(
            self.rotate_position + 100,
            use_time,
        )
        return self.rotate_position

    def open_claw(self, use_time=1000):
        # A 2500 microsecond pulse opens the claw.
        self.claw_servo.set_position(self.claw_open_pulse, use_time)
        self.claw_open = True

    def close_claw(self, use_time=1000):
        # A 500 microsecond pulse closes the claw.
        self.claw_servo.set_position(self.claw_closed_pulse, use_time)
        self.claw_open = False

    def toggle_claw(self, use_time=1000):
        # Switch between open and closed instead of repeating one position.
        if self.claw_open:
            self.close_claw(use_time)
        else:
            self.open_claw(use_time)

    def stop_all(self):
        """Hold the arm joints and center the rotation servo."""
        # Re-send current positions to stop ongoing coordinated arm movement.
        self.first_servo.set_position(self.first_position, 0)
        self.second_servo.set_position(self.second_position, 0)
        self.third_servo.set_position(self.third_position, 0)
        self.rotate_position = self.rotate_servo.set_position(1500, 0)
