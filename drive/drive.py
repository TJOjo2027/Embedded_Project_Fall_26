from smbus2 import SMBus, i2c_msg


I2C_ADDR = 0x7A
I2C_BUS = 20
bus = None


def get_bus():
    global bus
    if bus is None:
        bus = SMBus(I2C_BUS)
    return bus


class motor:
    ### Initialize the motor with a position, left/right designation, register, and speed
    # position - The position of the motor (fl_motor, fr_motor, bl_motor, br_motor)
    # lr - The left/right designation of the motor (left, right)
    # register - The register of the motor
    # speed - The speed of the motor (value between 0 and 100)
    ###

    ### Registers
    # 0x1F (31) - Front Left Motor
    # 0x20 (32) - Front Right Motor
    # 0x21 (33) - Back Left Motor
    # 0x22 (34) - Back Right Motor
    ###

    ###  Message format
    # byte 0: Register address (0x1F, 0x20, 0x21, 0x22)
    # byte 1: Speed value (-100 to 100)
    ### 

    ### Speed value encoding
    # speed.to_bytes(1, 'little', signed=True)[0]
    ###

    def __init__(self, position, lr, register, speed=0):
        self.position = position
        self.lr = lr
        self.register = register
        self.speed = 0

    ### Set the speed of the motor
    def setSpeed(self, speed):
        encoded_speed = speed.to_bytes(1, "little", signed=True)[0]
        msg = i2c_msg.write(I2C_ADDR, [self.register, encoded_speed])
        get_bus().i2c_rdwr(msg)
        self.speed = speed

    ### Set the speed of the motor to 0
    def stop(self):
        self.setSpeed(0)



# Car class for controlling the movement of the robot
class car:
    ### Polarity conversion
    ## Front Left Motor
    # forward: negative speed (-)
    # backward: positive speed (+)
    ##
    ## Front Right Motor
    # forward: positive speed (+)
    # backward: negative speed (-)
    ##
    ## Back Left Motor
    # forward: negative speed (-)
    # backward: positive speed (+)
    ##
    ## Back Right Motor
    # forward: positive speed (+)
    # backward: negative speed (-)
    ##
    ###

    ### Mecanum wheels movement
    ## Forward
    # FL: forward
    # FR: forward
    # BL: forward
    # BR: forward
    ##
    ## Backward
    # FL: backward
    # FR: backward
    # BL: backward
    # BR: backward
    ##
    ## Left
    # FL: backward
    # FR: forward
    # BL: forward
    # BR: backward
    ##
    ## Right
    # FL: forward
    # FR: backward
    # BL: backward
    # BR: forward
    ##
    ## Clockwise
    # FL: backward
    # FR: forward
    # BL: forward
    # BR: backward
    ##
    ## Counterclockwise
    # FL: forward
    # FR: backward
    # BL: backward
    # BR: forward
    ##

    ### Initialize the car with a name, direction, and speed
    # name - The name of the car
    # direction - The direction the car is moving (forward, backward, left, right, cw, ccw)
    # speed - The speed of the car (value between 0 and 100)
    def __init__(self, name, direction = "forward", speed = 0):
        self.name = name
        self.direction = direction
        self.speed = speed

        self.fl_motor = motor("fl_motor", "left", 0x1F)
        self.fr_motor = motor("fr_motor", "right", 0x20)
        self.bl_motor = motor("bl_motor", "left", 0x21)
        self.br_motor = motor("br_motor", "right", 0x22)

    def stop(self):
        self.fl_motor.stop()
        self.fr_motor.stop()
        self.bl_motor.stop()
        self.br_motor.stop()

    def yMove(self, direction, speed):
        self.direction = direction
        self.speed = speed

        if direction == "forward":
            self.fl_motor.setSpeed(-abs(speed))
            self.fr_motor.setSpeed(abs(speed))
            self.bl_motor.setSpeed(-abs(speed))
            self.br_motor.setSpeed(abs(speed))
        else:
            self.fl_motor.setSpeed(abs(speed))
            self.fr_motor.setSpeed(-abs(speed))
            self.bl_motor.setSpeed(abs(speed))
            self.br_motor.setSpeed(-abs(speed))

    def xMove(self, direction, speed):
        self.direction = direction
        self.speed = speed

        if direction == "left":
            self.fl_motor.setSpeed(abs(speed))
            self.fr_motor.setSpeed(abs(speed))
            self.bl_motor.setSpeed(-abs(speed))
            self.br_motor.setSpeed(-abs(speed))
        else:
            self.fl_motor.setSpeed(-abs(speed))
            self.fr_motor.setSpeed(-abs(speed))
            self.bl_motor.setSpeed(abs(speed))
            self.br_motor.setSpeed(abs(speed))

    def rotate(self, direction, speed):
        self.direction = direction
        self.speed = speed

        if direction == "cw":
            self.fl_motor.setSpeed(abs(speed))
            self.fr_motor.setSpeed(-abs(speed))
            self.bl_motor.setSpeed(abs(speed))
            self.br_motor.setSpeed(-abs(speed))
        else:
            self.fl_motor.setSpeed(-abs(speed))
            self.fr_motor.setSpeed(abs(speed))
            self.bl_motor.setSpeed(-abs(speed))
            self.br_motor.setSpeed(abs(speed))

    def diagonalMove(self, direction, speed):
        self.direction = direction
        self.speed = speed

        if direction == "forward_left":
            self.fl_motor.setSpeed(0)
            self.fr_motor.setSpeed(abs(speed))
            self.bl_motor.setSpeed(abs(speed))
            self.br_motor.setSpeed(0)
        elif direction == "forward_right":
            self.fl_motor.setSpeed(abs(speed))
            self.fr_motor.setSpeed(0)
            self.bl_motor.setSpeed(0)
            self.br_motor.setSpeed(abs(speed))
        elif direction == "backward_left":
            self.fl_motor.setSpeed(-abs(speed))
            self.fr_motor.setSpeed(0)
            self.bl_motor.setSpeed(0)
            self.br_motor.setSpeed(-abs(speed))
        else:
            self.fl_motor.setSpeed(0)
            self.fr_motor.setSpeed(-abs(speed))
            self.bl_motor.setSpeed(-abs(speed))
            self.br_motor.setSpeed(0)