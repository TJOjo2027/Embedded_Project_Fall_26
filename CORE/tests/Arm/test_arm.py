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
        self.arm.move_up(500)

        packets = [message.packet for message in self.bus.messages]
        self.assertFalse(self.arm.arm_is_down)
        self.assertEqual(packets[-3][4], 3)
        self.assertEqual(packets[-2][4], 4)
        self.assertEqual(packets[-1][4], 5)
        self.assertEqual(packets[-1][5:], [220, 5])

    def test_move_down_changes_position(self):
        self.arm.move_down(500)

        packets = [message.packet for message in self.bus.messages]
        self.assertTrue(self.arm.arm_is_down)
        self.assertEqual(packets[-3][4], 3)
        self.assertEqual(packets[-2][4], 4)
        self.assertEqual(packets[-1][4], 5)
        self.assertEqual(packets[-3][5:], [132, 3])
        self.assertEqual(packets[-2][5:], [252, 8])
        self.assertEqual(packets[-1][5:], [107, 8])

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
        self.assertFalse(self.arm.arm_is_down)


if __name__ == "__main__":
    unittest.main()
