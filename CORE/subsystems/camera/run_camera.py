"""Run the camera subsystem by itself for an HTTP streaming test."""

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
    )

    print("Starting robot 1 camera...")
    camera.start()
    print("Open: http://169.254.36.100:5000")
