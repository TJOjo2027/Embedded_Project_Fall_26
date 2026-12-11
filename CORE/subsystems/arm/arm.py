import time

from .servo import Servo
from CORE.subsystems.i2c_bus import open_i2c_bus


class Buzzer:
    """Control the buzzer on Raspberry Pi GPIO board pin 31."""

    def __init__(self, pin=31):
        import RPi.GPIO as GPIO

        self.GPIO = GPIO
        self.pin = pin
        self.GPIO.setmode(self.GPIO.BOARD)
        self.GPIO.setup(self.pin, self.GPIO.OUT)
        self.set(False)

    def set(self, on):
        level = self.GPIO.HIGH if on else self.GPIO.LOW
        self.GPIO.output(self.pin, level)


class Arm:
    """High-level control for the robot arm and claw."""

    # The precise servo test provides the two ends of the arm's curved path.
    ARM_UP_POSITIONS = (1500, 2500, 1500)
    ARM_DOWN_POSITIONS = (900, 2150, 2300)
    ARM_MOVEMENT_STEPS = 6
    SERVO_4_TIME_MULTIPLIER = 2
    SERVO_4_MIN_POSITION_CHANGE = 25
    ROTATION_START_POSITION = 1500
    # Small set-position changes let the PWM controller interpolate smoothly.
    ROTATION_STEP = 50

    def __init__(self, bus=None, servo_ids=None, deviations=None):
        # Open the Raspberry Pi I2C bus when no fake bus is supplied for testing.
        if bus is None:
            bus = open_i2c_bus()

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
            min_pulse_width=2150,
            max_pulse_width=2500,
        )
        self.third_servo = Servo(
            servo_ids["third"],
            bus,
            deviation=deviations.get("third", 0),
            # Third joint range demonstrated by the precise servo test.
            min_pulse_width=1500,
            max_pulse_width=2300,
        )
        self.rotate_servo = Servo(
            servo_ids["rotate"],
            bus,
            deviation=deviations.get("rotate", 0),
            min_pulse_width=500,
            max_pulse_width=2500,
        )

        # Track progress along the coordinated path between the two arm poses.
        self.arm_step = 0
        self.first_position, self.second_position, self.third_position = (
            self.ARM_UP_POSITIONS
        )
        # Track the last pulse sent to servo 4; avoid sending unchanged or
        # accidental 1500-pulse commands when only rotation or stopping occurs.
        self._last_second_position = self.second_position
        self._second_position_commanded = False
        self.rotate_position = self.ROTATION_START_POSITION
        self.claw_open = False
        self.claw_open_pulse = 2500
        self.claw_closed_pulse = 500
        self.buzzer = None

    def set_buzzer(self, on):
        if self.buzzer is None:
            self.buzzer = Buzzer()
        self.buzzer.set(on)

    def initialize_servo_4(self, use_time=500):
        """Move only servo 4 to its defined raised-start target once."""
        if self._second_position_commanded:
            return
        self._last_second_position = self.second_servo.set_position(
            self.second_position,
            use_time,
        )
        self._second_position_commanded = True

    def initialize_start_position(self, use_time=500):
        """Command every arm actuator to its calibrated startup position."""
        self.first_position = self.first_servo.set_position(
            self.ARM_UP_POSITIONS[0],
            use_time,
        )
        self.second_position = self.second_servo.set_position(
            self.ARM_UP_POSITIONS[1],
            use_time,
        )
        self._last_second_position = self.second_position
        self._second_position_commanded = True
        self.third_position = self.third_servo.set_position(
            self.ARM_UP_POSITIONS[2],
            use_time,
        )
        self.rotate_position = self.rotate_servo.set_position(
            self.ROTATION_START_POSITION,
            use_time,
        )
        self.close_claw(use_time)

    def move_up(self, use_time=1000, increment=1):
        """Move one step toward the raised end of the coordinated arm path."""
        next_step = max(0, round(self.arm_step - increment, 6))
        if next_step != self.arm_step:
            self.arm_step = next_step
            self._move_joints_along_path(use_time)

    def move_down(self, use_time=1000, increment=1):
        """Move one step toward the lowered end of the coordinated arm path."""
        next_step = min(
            self.ARM_MOVEMENT_STEPS,
            round(self.arm_step + increment, 6),
        )
        if next_step != self.arm_step:
            self.arm_step = next_step
            self._move_joints_along_path(use_time)

    def _move_joints_along_path(self, use_time):
        # Interpolate all joints together so each command follows the same arc.
        progress = self.arm_step / self.ARM_MOVEMENT_STEPS
        positions = tuple(
            round(up + (down - up) * progress)
            for up, down in zip(self.ARM_UP_POSITIONS, self.ARM_DOWN_POSITIONS)
        )
        self.first_position, self.second_position, self.third_position = positions

        self.first_servo.set_position(self.first_position, use_time)
        # Servo 4 is stable only when its interpolated arm position changes.
        # Do not reissue servo 4 for rotation, stop, or repeated boundary steps.
        if (
            not self._second_position_commanded
            or abs(self.second_position - self._last_second_position)
            >= self.SERVO_4_MIN_POSITION_CHANGE
        ):
            self.second_servo.set_position(
                self.second_position,
                use_time * self.SERVO_4_TIME_MULTIPLIER,
            )
            self._last_second_position = self.second_position
            self._second_position_commanded = True
        self.third_servo.set_position(self.third_position, use_time)

    def rotate_left(self, use_time=1000):
        # Servo 6 moves in small target increments for smoother rotation.
        self.rotate_position = self.rotate_servo.set_position(
            self.rotate_position - self.ROTATION_STEP,
            use_time,
        )
        return self.rotate_position

    def rotate_right(self, use_time=1000):
        # The Servo class clamps the target to its configured 500-2500 range.
        self.rotate_position = self.rotate_servo.set_position(
            self.rotate_position + self.ROTATION_STEP,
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
        """Stop the arm and rotation servos at their current positions."""
        # I/O may already have failed during startup or disconnection. Best-effort
        # cleanup must never replace the original application error.
        for servo, position in (
            (self.first_servo, self.first_position),
            (self.third_servo, self.third_position),
            (self.rotate_servo, self.rotate_position),
        ):
            try:
                servo.set_position(position, 0)
            except RuntimeError:
                pass

    def stop_arm(self):
        """Hold only the three coordinated arm joints."""
        self.first_servo.set_position(self.first_position, 0)
        self.third_servo.set_position(self.third_position, 0)

    def stop_rotation(self):
        """Hold only the base rotation servo."""
        self.rotate_servo.set_position(self.rotate_position, 0)

    def return_to_start(self, use_time=1000):
        """Move the arm joints and rotation back to their starting positions."""
        # Retrace the coordinated joint path, waiting for each step to finish.
        if self.arm_step == 0:
            # At startup the software assumes the start pose, so command it explicitly.
            self._move_joints_along_path(use_time)
            time.sleep(
                use_time * self.SERVO_4_TIME_MULTIPLIER / 1000
            )

        while self.arm_step > 0:
            self.move_up(use_time)
            time.sleep(
                use_time * self.SERVO_4_TIME_MULTIPLIER / 1000
            )

        # Return rotation to its start independently; leave the claw unchanged.
        self.rotate_position = self.rotate_servo.set_position(
            self.ROTATION_START_POSITION,
            use_time,
        )
        time.sleep(use_time / 1000)
