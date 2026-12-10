import sys
import time
import unittest

from CORE.subsystems.arm.arm import Arm


class FakeBus:
    def __init__(self):
        self.messages = []

    def i2c_rdwr(self, message):
        self.messages.append(message)


class ArmTests(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus()
        # Inject a fake bus so Arm commands can be checked without moving hardware.
        self.arm = Arm(bus=self.bus)

    def test_move_up_changes_position(self):
        for _ in range(self.arm.ARM_MOVEMENT_STEPS):
            self.arm.move_down(500)
        self.bus.messages.clear()

        self.arm.move_up(500)

        packets = [message.packet for message in self.bus.messages]
        self.assertEqual(self.arm.first_position, 1000)
        self.assertEqual(self.arm.second_position, 2333)
        self.assertEqual(self.arm.third_position, 2046)
        self.assertEqual(packets[-3][4], 3)
        self.assertEqual(packets[-2][4], 4)
        self.assertEqual(packets[-1][4], 5)
        self.assertEqual(packets[-3][5:], [232, 3])
        self.assertEqual(packets[-2][5:], [29, 9])
        self.assertEqual(packets[-1][5:], [254, 7])

    def test_move_down_changes_position(self):
        self.arm.move_down(500)

        packets = [message.packet for message in self.bus.messages]
        self.assertEqual(self.arm.first_position, 1400)
        self.assertEqual(self.arm.second_position, 2467)
        self.assertEqual(self.arm.third_position, 1609)
        self.assertEqual(packets[-3][4], 3)
        self.assertEqual(packets[-2][4], 4)
        self.assertEqual(packets[-1][4], 5)
        self.assertEqual(packets[-3][5:], [120, 5])
        self.assertEqual(packets[-2][5:], [163, 9])
        self.assertEqual(packets[-1][5:], [73, 6])
        self.assertEqual(packets[-3][2:4], [244, 1])
        self.assertEqual(packets[-2][2:4], [232, 3])
        self.assertEqual(packets[-1][2:4], [244, 1])

    def test_move_down_respects_each_servo_range(self):
        for _ in range(self.arm.ARM_MOVEMENT_STEPS):
            self.arm.move_down(500)

        self.assertEqual(self.arm.first_position, 900)
        self.assertEqual(self.arm.second_position, 2300)
        self.assertEqual(self.arm.third_position, 2155)
        self.assertEqual(self.arm.arm_step, self.arm.ARM_MOVEMENT_STEPS)

    def test_move_up_and_down_follow_same_path(self):
        for _ in range(self.arm.ARM_MOVEMENT_STEPS):
            self.arm.move_down(500)
        for _ in range(self.arm.ARM_MOVEMENT_STEPS):
            self.arm.move_up(500)

        self.assertEqual(self.arm.arm_step, 0)
        self.assertEqual(
            (
                self.arm.first_position,
                self.arm.second_position,
                self.arm.third_position,
            ),
            self.arm.ARM_UP_POSITIONS,
        )

    def test_rotation_moves_the_rotate_servo(self):
        position = self.arm.rotate_right(500)

        self.assertEqual(position, 2000)
        self.assertEqual(self.bus.messages[-1].packet[4], 6)
        self.assertEqual(self.bus.messages[-1].packet[5:], [208, 7])

    def test_rotation_stays_within_servo_range(self):
        for _ in range(10):
            self.arm.rotate_right(500)
        self.assertEqual(self.arm.rotate_position, 2500)

        for _ in range(10):
            self.arm.rotate_left(500)
        self.assertEqual(self.arm.rotate_position, 500)

    def test_claw_toggle_opens_then_closes(self):
        self.arm.toggle_claw(500)
        self.assertTrue(self.arm.claw_open)

        self.arm.toggle_claw(500)
        self.assertFalse(self.arm.claw_open)

    def test_stop_all_holds_current_positions(self):
        self.arm.move_down(500)
        self.arm.rotate_right(500)
        positions = (
            self.arm.first_position,
            self.arm.second_position,
            self.arm.third_position,
            self.arm.rotate_position,
        )
        self.bus.messages.clear()

        self.arm.stop_all()

        packets = [message.packet for message in self.bus.messages]
        self.assertEqual(packets[-4][4], 3)
        self.assertEqual(packets[-3][4], 4)
        self.assertEqual(packets[-2][4], 5)
        self.assertEqual(packets[-1][4], 6)
        self.assertEqual(
            (
                self.arm.first_position,
                self.arm.second_position,
                self.arm.third_position,
                self.arm.rotate_position,
            ),
            positions,
        )
        self.assertEqual(packets[-1][5:], [208, 7])
        self.assertEqual([packet[2:4] for packet in packets], [[0, 0]] * 4)

    def test_return_to_start_retraces_arm_and_centers_rotation(self):
        for _ in range(self.arm.ARM_MOVEMENT_STEPS):
            self.arm.move_down(500)
        self.arm.rotate_right(500)
        self.arm.open_claw(500)
        self.bus.messages.clear()

        self.arm.return_to_start(use_time=0)

        self.assertEqual(self.arm.arm_step, 0)
        self.assertEqual(
            (
                self.arm.first_position,
                self.arm.second_position,
                self.arm.third_position,
            ),
            self.arm.ARM_UP_POSITIONS,
        )
        self.assertEqual(self.arm.rotate_position, self.arm.ROTATION_START_POSITION)
        self.assertTrue(self.arm.claw_open)

    def test_return_to_start_commands_start_pose_at_initialization(self):
        self.arm.return_to_start(use_time=0)

        packets = [message.packet for message in self.bus.messages]
        self.assertEqual([packet[4] for packet in packets], [3, 4, 5, 6])
        self.assertEqual(
            [packet[5] + packet[6] * 256 for packet in packets],
            [1500, 2500, 1500, 1500],
        )


def run_robot_hardware_test():
    """Exercise coordinated arm, rotation, and claw movements on the robot."""
    from smbus2 import SMBus

    # Keep the bus open for the test sequence, then close it even on failure.
    with SMBus(1) as bus:
        # This constructs Arm with the robot's real I2C bus instead of FakeBus.
        arm = Arm(bus=bus)
        movement_time_ms = 500
        # Servo 4 takes twice this long; wait for its step before sending another.
        step_wait_seconds = (
            movement_time_ms * arm.SERVO_4_TIME_MULTIPLIER / 1000
        )

        print("Moving arm and rotation to their starting positions...")
        arm.return_to_start(use_time=movement_time_ms)

        print("Moving arm down along the coordinated path...")
        # All six steps reach ARM_DOWN_POSITIONS. Use half the steps to stop midway.
        for _ in range(arm.ARM_MOVEMENT_STEPS):
            arm.move_down(use_time=movement_time_ms)
            time.sleep(step_wait_seconds)

        # To change the final pose, adjust ARM_UP_POSITIONS / ARM_DOWN_POSITIONS
        # in CORE/app/arm/arm.py using calibrated pulse widths within each servo's range.
        # To open the claw before returning, put these calls here:
        # arm.open_claw()
        # time.sleep(2)
        # arm.close_claw()
        # stop_all holds the lowered pose; return_to_start then retraces it.
        print("Stopping at the lowered position...")
        arm.stop_all()
        print("Returning arm to its starting position...")
        arm.return_to_start(use_time=movement_time_ms)

        print("Rotating left...")
        arm.rotate_left()
        time.sleep(2)

        print("Rotating right...")
        arm.rotate_right()
        time.sleep(2)

        print("Opening and closing claw...")
        arm.open_claw()
        time.sleep(2)
        arm.close_claw()
        time.sleep(2)

        print("Stopping arm movement...")
        arm.stop_all()

    print("Arm hardware test complete.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--hardware":
        run_robot_hardware_test()
    else:
        unittest.main()
