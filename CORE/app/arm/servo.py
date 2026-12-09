

class Servo:
    """Controls one PWM servo through the MasterPi expansion board."""

    # Shared MasterPi hardware settings for every servo.
    I2C_ADDRESS = 0x7A
    SERVO_COMMAND_REGISTER = 0x28
    MIN_PULSE_WIDTH = 500
    MAX_PULSE_WIDTH = 2500

    def __init__(
        self,
        servo_id,
        bus,
        i2c_address=I2C_ADDRESS,
        deviation=0,
        min_pulse_width=MIN_PULSE_WIDTH,
        max_pulse_width=MAX_PULSE_WIDTH,
    ):
        if servo_id < 1 or servo_id > 6:
            raise ValueError("servo_id must be from 1 to 6")
        if min_pulse_width < self.MIN_PULSE_WIDTH:
            raise ValueError("min_pulse_width cannot be below 500")
        if max_pulse_width > self.MAX_PULSE_WIDTH:
            raise ValueError("max_pulse_width cannot be above 2500")
        if min_pulse_width > max_pulse_width:
            raise ValueError("min_pulse_width cannot be above max_pulse_width")

        # Store the physical servo number and I2C connection used by this servo.
        self.servo_id = servo_id
        self.bus = bus
        self.i2c_address = i2c_address
        self.deviation = deviation
        self.min_pulse_width = min_pulse_width
        self.max_pulse_width = max_pulse_width

    def set_position(self, pulse_width, use_time=1000):
        """Move this servo to a pulse width, applying its deviation first."""
        # Apply the trim for this servo before limiting the pulse to safe values.
        pulse_width = pulse_width + self.deviation
        pulse_width = max(
            self.min_pulse_width,
            min(self.max_pulse_width, pulse_width),
        )

        # Reject movement times outside the MasterPi control protocol.
        if use_time < 0 or use_time > 30000:
            raise ValueError("use_time must be from 0 to 30000 milliseconds")

        # Encode movement time and pulse width as two-byte little-endian values.
        use_time_bytes = use_time.to_bytes(2, "little", signed=False)
        pulse_bytes = pulse_width.to_bytes(2, "little", signed=False)

        # Build the timed servo packet: register, count, time, servo ID, pulse.
        packet = [
            self.SERVO_COMMAND_REGISTER,
            1,
            use_time_bytes[0],
            use_time_bytes[1],
            self.servo_id,
            pulse_bytes[0],
            pulse_bytes[1],
        ]

        # Send the packet once, then retry once if the I2C bus reports an error.
        try:
            try:
                import smbus2

                message = smbus2.i2c_msg.write(self.i2c_address, packet)
            except ImportError:
                message = _TestI2cMessage(self.i2c_address, packet)
            self.bus.i2c_rdwr(message)
        except Exception:
            # Retry the I2C transaction once as recommended in the MasterPi ICD.
            try:
                try:
                    import smbus2

                    message = smbus2.i2c_msg.write(self.i2c_address, packet)
                except ImportError:
                    message = _TestI2cMessage(self.i2c_address, packet)
                self.bus.i2c_rdwr(message)
            except Exception as error:
                raise RuntimeError("Could not send servo I2C command") from error

        return pulse_width


class _TestI2cMessage:
    """Small stand-in used on machines without the Raspberry Pi smbus2 package."""

    def __init__(self, address, packet):
        self.address = address
        self.packet = packet
