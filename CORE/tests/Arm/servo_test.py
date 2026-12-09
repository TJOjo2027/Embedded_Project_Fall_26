from smbus2 import SMBus, i2c_msg
import time
__i2c_addr = 0x7A
__i2c = 1
bus = SMBus(__i2c)

reg=0x28
speed = 50
servo_count = 1
use_time = 1000

print(2)
servo_id = 2
pulse_width = 1000
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

print(3)
servo_id = 3
pulse_width = 1500
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

print(4)
servo_id = 4
pulse_width = 1000
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

print(5)
servo_id = 5
pulse_width = 1500
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

print(6)
servo_id = 6
pulse_width = 1500
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

print(1)
# pinchers
pulse_width = 2500
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)
pulse_width = 500
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)

bus.close()



