import sys
import time
import unittest

from CORE.app.arm.arm import Arm


class FakeBus:
    def __init__(self):
        self.messages = []

    def i2c_rdwr(self, message):
        self.messages.append(message)


class ArmTests(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus()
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

        self.assertEqual(position, 1600)
        self.assertEqual(self.bus.messages[-1].packet[4], 6)

    def test_claw_toggle_opens_then_closes(self):
        self.arm.toggle_claw(500)
        self.assertTrue(self.arm.claw_open)

        self.arm.toggle_claw(500)
        self.assertFalse(self.arm.claw_open)

    def test_stop_all_centers_movement_servos(self):
        self.arm.stop_all()

        packets = [message.packet for message in self.bus.messages]
        self.assertEqual(packets[-4][4], 3)
        self.assertEqual(packets[-3][4], 4)
        self.assertEqual(packets[-2][4], 5)
        self.assertEqual(packets[-1][4], 6)


def run_robot_hardware_test():
    """Exercise coordinated arm, rotation, and claw movements on the robot."""
    from smbus2 import SMBus

    # Keep the bus open for the test sequence, then close it even on failure.
    with SMBus(1) as bus:
        arm = Arm(bus=bus)

        print("Moving arm down along the coordinated path...")
        for _ in range(arm.ARM_MOVEMENT_STEPS):
            arm.move_down(use_time=500)
            time.sleep(1)

        print("Moving arm up along the same path...")
        for _ in range(arm.ARM_MOVEMENT_STEPS):
            arm.move_up(use_time=500)
            time.sleep(1)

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
