"""Run the camera subsystem by itself for an HTTP streaming test."""

import argparse
import socket
import threading

try:
    from .camera import CameraSubsystem
except ImportError:
    from camera import CameraSubsystem


ROBOT_IPS = {
    1: "192.168.6.168",
    2: "192.168.6.157",
}


def detect_robot_id():
    """Best-effort detection of the robot from this machine's local IP."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("192.168.6.1", 80))
        local_ip = sock.getsockname()[0]
    except OSError:
        local_ip = ""
    finally:
        sock.close()

    for robot_id, ip in ROBOT_IPS.items():
        if local_ip == ip:
            return robot_id
    return None


if __name__ == "__main__":
    detected_robot = detect_robot_id()
    parser = argparse.ArgumentParser(description="Run a robot camera HTTP stream")
    parser.add_argument(
        "--robot",
        type=int,
        choices=ROBOT_IPS,
        default=detected_robot or 1,
        help="Robot to run (default: automatically detected)",
    )
    args = parser.parse_args()

    robot_ip = ROBOT_IPS[args.robot]
    camera = CameraSubsystem(
        robot_id=args.robot,
        port=5000,
        resolution=(640, 480),
        jpeg_quality=70,
        host_ip="0.0.0.0",
    )

    print("Starting robot {} camera...".format(args.robot))
    camera.start()
    print("Configured robot IP:", robot_ip)
    print("Open:", camera.get_stream_url().replace("/video_feed", ""))
    print("Direct stream:", camera.get_stream_url())

    print(1)
    servo_id = 1

    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        camera.stop()
        print("Camera stopped.")
