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
        )
        self.first_servo = Servo(
            servo_ids["first"],
            bus,
            deviation=deviations.get("first", 0),
        )
        self.second_servo = Servo(
            servo_ids["second"],
            bus,
            deviation=deviations.get("second", 0),
        )
        self.third_servo = Servo(
            servo_ids["third"],
            bus,
            deviation=deviations.get("third", 0),
        )
        self.rotate_servo = Servo(
            servo_ids["rotate"],
            bus,
            deviation=deviations.get("rotate", 0),
        )

        # Track the arm's known positions and claw state.
        self.arm_is_down = False
        self.rotate_position = 1500
        self.claw_open = False
        self.claw_open_pulse = 2500
        self.claw_closed_pulse = 500

    def move_up(self, use_time=1000):
        """Reset the arm joints to the straight/rest orientation."""
        # Servo 3 is straight up, servo 4 is at a 90-degree bend,
        # and servo 5 is straight up in the precise servo script.
        self.first_servo.set_position(1500, use_time)
        self.second_servo.set_position(2500, use_time)
        self.third_servo.set_position(1500, use_time)
        self.arm_is_down = False

    def move_down(self, use_time=1000):
        """Move the three arm joints down to the block-grabbing orientation."""
        # These exact pulses match the down-position sequence in precicseservo.py.
        self.first_servo.set_position(900, use_time)
        self.second_servo.set_position(2300, use_time)
        self.third_servo.set_position(2155, use_time)
        self.arm_is_down = True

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
        """Reset the arm joints and center the rotation servo."""
        # Resetting to the rest orientation is safer than stopping mid-motion.
        self.first_servo.set_position(1500, 0)
        self.second_servo.set_position(2500, 0)
        self.third_servo.set_position(1500, 0)
        self.rotate_position = self.rotate_servo.set_position(1500, 0)
        self.arm_is_down = False
