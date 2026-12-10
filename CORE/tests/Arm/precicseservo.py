

from smbus2 import SMBus, i2c_msg
import time
__i2c_addr = 0x7A
__i2c = 1
bus = SMBus(__i2c)

reg=0x28
speed = 50
servo_count = 1
use_time = 1000

''' SERVO IDS
-- 1: Claw
-- 3: first servo
-- 4: second servo
-- 5: third servo
-- 6: rotation servo 
'''

'''
# Moves arm down to grab a block
servo_id = 3
pulse_width = 900
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

servo_id = 4
pulse_width = 2150
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

servo_id = 5
pulse_width = 2300
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

'''
#claw opens and closes to grab the block
servo_id = 1
pulse_width = 2500
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)
pulse_width = 1500
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

'''
# resets arm to original position 
servo_id = 3
pulse_width = 1500 # straight up
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)

servo_id = 4
pulse_width = 2500 # bent at 90 degrees
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)


servo_id = 5
pulse_width = 1500 # straight up
msg = i2c_msg.write(__i2c_addr, [reg, servo_count.to_bytes(1, 'little', signed=True)[0], list(use_time.to_bytes(2, 'little', signed=True))[0], list(use_time.to_bytes(2, 'little', signed=True))[1], servo_id.to_bytes(1, 'little', signed=True)[0], list(pulse_width.to_bytes(2, 'little', signed=True))[0], list(pulse_width.to_bytes(2, 'little', signed=True))[1]])
bus.i2c_rdwr(msg)
time.sleep(2)
'''

bus.close()