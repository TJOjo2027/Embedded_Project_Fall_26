import sys
import time
import unittest

from CORE.subsystems.arm.servo import Servo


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
    def test_joint_servo_uses_its_own_position_range(self):
        bus = FakeBus()
        first_servo = Servo(3, bus, min_pulse_width=900, max_pulse_width=1500)

        first_servo.set_position(500, 100)
        first_servo.set_position(2500, 100)

        self.assertEqual(bus.messages[0].packet[5:], [132, 3])
        self.assertEqual(bus.messages[1].packet[5:], [220, 5])

    def test_example_precise_servo_positions_are_sent(self):
        bus = FakeBus()
        positions = [
            (3, 900),
            (4, 2300),
            (5, 2155),
            (1, 2500),
            (1, 500),
        ]

        for servo_id, pulse_width in positions:
            servo = Servo(
                servo_id,
                bus,
                min_pulse_width=500,
                max_pulse_width=2500,
            )
            servo.set_position(pulse_width, 1000)

        sent_ids = [message.packet[4] for message in bus.messages]
        sent_pulses = [message.packet[5] + (message.packet[6] * 256) for message in bus.messages]
        self.assertEqual(sent_ids, [3, 4, 5, 1, 1])
        self.assertEqual(sent_pulses, [900, 2300, 2155, 2500, 500])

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


def run_robot_hardware_test():
    """Open and close the physical claw connected as servo 1."""
    from smbus2 import SMBus

    with SMBus(1) as bus:
        claw = Servo(1, bus)

        print("Opening claw (2500 microseconds)...")
        claw.set_position(2500)
        time.sleep(2)

        print("Closing claw (500 microseconds)...")
        claw.set_position(500)
        time.sleep(2)

    print("Claw test complete.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--hardware":
        run_robot_hardware_test()
    else:
        unittest.main()
