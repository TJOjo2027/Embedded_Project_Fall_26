"""Shared Raspberry Pi I2C bus discovery for robot subsystems."""

import os


def open_i2c_bus():
    """Open the available I2C bus for the robot expansion board."""
    from smbus2 import SMBus

    candidates = []

    configured = os.environ.get("I2C_BUS")
    if configured:
        candidates.append(int(configured))

    # This robot's expansion board is confirmed working on bus 1.
    # Retain Pi 5 bus support as fallbacks for future hardware layouts.
    candidates.extend((1, 21, 20))

    attempted = []
    for bus_number in dict.fromkeys(candidates):
        attempted.append(str(bus_number))
        try:
            return SMBus(bus_number)
        except (FileNotFoundError, OSError):
            pass

    raise RuntimeError(
        "No available I2C bus found (tried: {}). "
        "Run 'i2cdetect -y 1' or 'i2cdetect -y 21'.".format(
            ", ".join(attempted)
        )
    )
