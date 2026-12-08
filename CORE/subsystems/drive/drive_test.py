import time

import drive

robot = drive.car("test_car")

robot.yMove("forward", 50)
time.sleep(1)
robot.stop()

robot.yMove("backward", 50)
time.sleep(1)
robot.stop()

robot.xMove("left", 50)
time.sleep(1)
robot.stop()

robot.xMove("right", 50)
time.sleep(1)
robot.stop()

robot.rotate("cw", 50)
time.sleep(1)
robot.stop()

robot.rotate("ccw", 50)
time.sleep(1)
robot.stop()

robot.diagonalMove("forward_left", 50)
time.sleep(1)
robot.stop()

robot.diagonalMove("forward_right", 50)
time.sleep(1)
robot.stop()

robot.diagonalMove("backward_left", 50)
time.sleep(1)
robot.stop()

robot.diagonalMove("backward_right", 50)
time.sleep(1)
robot.stop()