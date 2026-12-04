import unittest

from CORE.app.arm.servo import Servo


class FakeBus:
    def __init__(self, fail_first=False):
        self.messages = []
        self.fail_first = fail_first
        self.closed = False

    def i2c_rdwr(self, message):
        if self.fail_first:
            self.fail_first = False
            raise OSError("temporary I2C failure")
        self.messages.append(message)

    def close(self):
        self.closed = True


class ServoTests(unittest.TestCase):
    def test_set_position_builds_masterpi_packet(self):
        bus = FakeBus()
        servo = Servo(4, bus)

        result = servo.set_position(1500, 200)

        self.assertEqual(result, 1500)
        self.assertEqual(bus.messages[0].address, 0x7A)
        self.assertEqual(
            bus.messages[0].packet,
            [0x28, 1, 200, 0, 4, 220, 5],
        )

    def test_deviation_is_applied_then_clamped(self):
        bus = FakeBus()
        servo = Servo(1, bus, deviation=100)

        result = servo.set_position(2500, 100)

        self.assertEqual(result, 2500)
        self.assertEqual(bus.messages[0].packet[5:], [196, 9])

    def test_invalid_use_time_is_rejected(self):
        bus = FakeBus()
        servo = Servo(2, bus)

        with self.assertRaises(ValueError):
            servo.set_position(1500, 30001)

    def test_i2c_failure_is_retried_once(self):
        bus = FakeBus(fail_first=True)
        servo = Servo(2, bus)

        servo.set_position(1500, 100)

        self.assertEqual(len(bus.messages), 1)


if __name__ == "__main__":
    unittest.main()
