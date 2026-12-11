"""Shared Raspberry Pi I2C bus discovery for robot subsystems."""

import os


def open_i2c_bus():
    """Open the first available I2C bus, supporting Pi 4 and Pi 5 layouts."""
    from smbus2 import SMBus

    candidates = []

    configured = os.environ.get("I2C_BUS")
    if configured:
        candidates.append(int(configured))

    # Pi 5 exposes /dev/i2c-20 and /dev/i2c-21. The 40-pin header is bus 21
    # on the GPIO 2/3 pair used by the robot expansion board. Bus 1 is the
    # legacy Raspberry Pi layout.
    candidates.extend((21, 20, 1))

    attempted = []
    for bus_number in dict.fromkeys(candidates):
        attempted.append(str(bus_number))
        try:
            return SMBus(bus_number)
        except (FileNotFoundError, OSError):
            pass

    raise RuntimeError(
        "No available I2C bus found (tried: {}). "
        "Run 'i2cdetect -y 20' and 'i2cdetect -y 21'.".format(
            ", ".join(attempted)
        )
    )
