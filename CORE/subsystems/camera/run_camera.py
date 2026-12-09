"""Run the camera subsystem by itself for an HTTP streaming test."""

import threading

try:
    from .camera import CameraSubsystem
except ImportError:
    from camera import CameraSubsystem


if __name__ == "__main__":
    camera = CameraSubsystem(
        robot_id=1,
        port=5000,
        resolution=(640, 480),
        jpeg_quality=70,
        host_ip="192.168.6.157",
    )

    print("Starting robot 1 camera...")
    camera.start()
    print("Open:", "http://192.168.6.157:5000")
    print("Direct stream:", "http://192.168.6.157:5000/video_feed")

    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        camera.stop()
        print("Camera stopped.")
