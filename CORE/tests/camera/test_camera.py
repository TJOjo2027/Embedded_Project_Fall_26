import unittest
from unittest.mock import Mock, patch

import numpy as np

from CORE.subsystems.camera.camera import CameraSubsystem


class FakeCamera:
    def __init__(self, opened=True, frame=None):
        self.opened = opened
        self.frame = frame
        self.released = False

    def isOpened(self):
        return self.opened

    def set(self, property_id, value):
        pass

    def read(self):
        if self.frame is None:
            return False, None
        return True, self.frame.copy()

    def release(self):
        self.released = True


class CameraSubsystemTests(unittest.TestCase):
    def setUp(self):
        self.camera = CameraSubsystem(
            robot_id=1,
            port=5000,
            resolution=(320, 240),
            jpeg_quality=50,
        )

    def test_stream_url_format(self):
        self.camera.host_ip = "169.254.36.100"

        self.assertEqual(
            self.camera.get_stream_url(),
            "http://169.254.36.100:5000/video_feed",
        )

    def test_start_opens_camera(self):
        fake = FakeCamera(opened=True, frame=np.zeros((240, 320, 3), dtype=np.uint8))

        with patch("CORE.subsystems.camera.camera.cv2.VideoCapture", return_value=fake):
            with patch.object(self.camera, "_run_server"):
                self.camera.start()

        self.assertTrue(self.camera.running)
        self.assertIs(self.camera.camera, fake)
        self.camera.stop()

    def test_start_raises_when_camera_is_unavailable(self):
        fake = FakeCamera(opened=False)

        with patch("CORE.subsystems.camera.camera.cv2.VideoCapture", return_value=fake):
            with self.assertRaises(RuntimeError):
                self.camera.start()

        self.assertFalse(self.camera.running)

    def test_stop_releases_camera(self):
        fake = FakeCamera(opened=True)
        self.camera.camera = fake
        self.camera.running = True

        self.camera.stop()

        self.assertFalse(self.camera.running)
        self.assertIsNone(self.camera.camera)
        self.assertTrue(fake.released)

    def test_detection_finds_red_block(self):
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        frame[80:140, 100:180] = (0, 0, 255)

        result, blocks = self.camera.detect_color_blocks(frame)

        red_blocks = [block for block in blocks if block["color"] == "red"]
        self.assertEqual(len(red_blocks), 1)
        self.assertGreater(red_blocks[0]["area"], 500)
        self.assertEqual(result.shape, frame.shape)

    def test_detection_can_be_disabled(self):
        self.camera.set_detection(False)

        self.assertFalse(self.camera.detect_blocks)

    def test_flask_app_has_stream_route(self):
        response = self.camera.app.test_client().get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"/video_feed", response.data)


if __name__ == "__main__":
    unittest.main()
