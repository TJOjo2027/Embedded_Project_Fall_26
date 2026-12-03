from smbus2 import SMBus, i2c_msg
import time
__i2c_addr = 0x7A
__i2c = 1
bus = SMBus(__i2c)

reg=31
speed = 50

msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=32
speed = -50
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=33
speed = 50
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=34
speed = -50
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)


time.sleep(1)

reg=31
speed = 0
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=32
speed = 0
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=33
speed = 0
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=34
speed = 0
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

time.sleep(1)

reg=31
speed = -50
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=32
speed = 50
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=33
speed = -50
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=34
speed = 50
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

time.sleep(1)

reg=31
speed = 0
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=32
speed = 0
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=33
speed = 0
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

reg=34
speed = 0
msg = i2c_msg.write(__i2c_addr, [reg, speed.to_bytes(1, 'little', signed=True)[0]])
bus.i2c_rdwr(msg)

bus.close()