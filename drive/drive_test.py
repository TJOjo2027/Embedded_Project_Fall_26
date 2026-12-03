import time

import drive


if __name__ == "__main__":
    robot = drive.car("test_car")

    try:
        robot.yMove("forward", 50)
        time.sleep(2)
        robot.stop()

        robot.yMove("backward", 50)
        time.sleep(2)
        robot.stop()

        robot.xMove("left", 50)
        time.sleep(2)
        robot.stop()

        robot.xMove("right", 50)
        time.sleep(2)
        robot.stop()
    finally:
        robot.stop()
