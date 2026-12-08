import json
import threading
import time
import unittest
<<<<<<< HEAD
=======
import urllib.request
>>>>>>> fca5865530122cbaee35ee18dee3b902a191f87e
from unittest.mock import patch

import cv2
import numpy as np

from CORE.subsystems.camera.camera import CameraSubsystem

VIDEO_CAPTURE = "CORE.subsystems.camera.camera.cv2.VideoCapture"


class FakeCamera:
    """Stands in for cv2.VideoCapture."""

    def __init__(self, opened=True, frame=None):
        self.opened = opened
        self.frame = frame
        self.released = False
        self.reads = 0
        self._lock = threading.Lock()
        self.concurrent = 0
        self.max_concurrent = 0

    def isOpened(self):
        return self.opened

    def set(self, property_id, value):
        return True

    def read(self):
        with self._lock:
            self.concurrent += 1
            self.max_concurrent = max(self.max_concurrent, self.concurrent)
        time.sleep(0.005)
        with self._lock:
            self.concurrent -= 1
            self.reads += 1
        if self.frame is None:
            return False, None
        return True, self.frame.copy()

    def release(self):
        self.released = True


def blank_frame(width=320, height=240):
    return np.zeros((height, width, 3), dtype=np.uint8)


def frame_with_block(bgr, top=80, bottom=140, left=100, right=180):
    frame = blank_frame()
    frame[top:bottom, left:right] = bgr
    return frame


def read_mjpeg_frames(url, count, timeout=5.0):
    """Read `count` JPEG parts from an MJPEG stream and return them."""
    frames = []
    with urllib.request.urlopen(url, timeout=timeout) as response:
        assert "multipart/x-mixed-replace" in response.headers["Content-Type"]
        buffer = b""
        while len(frames) < count:
            chunk = response.read1(65536)
            if not chunk:
                break
            buffer += chunk
            while True:
                start = buffer.find(b"\xff\xd8")
                end = buffer.find(b"\xff\xd9", start + 2)
                if start < 0 or end < 0:
                    break
                frames.append(buffer[start:end + 2])
                buffer = buffer[end + 2:]
    return frames


class CameraSubsystemTests(unittest.TestCase):
    def setUp(self):
        self.camera = CameraSubsystem(
            robot_id=1, port=5000, resolution=(320, 240), jpeg_quality=50
        )

    def tearDown(self):
        self.camera.stop()

    def test_stream_url_format(self):
        self.camera.host_ip = "169.254.36.100"
        self.assertEqual(
            self.camera.get_stream_url(), "http://169.254.36.100:5000/video_feed"
        )

    def test_local_ip_falls_back_when_no_route(self):
        with patch("CORE.subsystems.camera.camera.socket.socket") as sock_cls, \
             patch("CORE.subsystems.camera.camera.socket.gethostbyname",
                   side_effect=OSError):
            sock_cls.return_value.connect.side_effect = OSError
            self.assertEqual(self.camera.get_local_ip(), "127.0.0.1")

    def test_start_opens_camera(self):
        fake = FakeCamera(opened=True, frame=blank_frame())
        with patch(VIDEO_CAPTURE, return_value=fake):
            self.camera.start(serve=False)
        self.assertTrue(self.camera.running)
        self.assertIs(self.camera.camera, fake)

    def test_start_raises_when_camera_is_unavailable(self):
        fake = FakeCamera(opened=False)
        with patch(VIDEO_CAPTURE, return_value=fake):
            with self.assertRaises(RuntimeError):
                self.camera.start()
        self.assertFalse(self.camera.running)
        self.assertTrue(fake.released)
        self.assertIsNone(self.camera.camera)

    def test_start_twice_is_harmless(self):
        fake = FakeCamera(frame=blank_frame())
        with patch(VIDEO_CAPTURE, return_value=fake) as capture:
            self.camera.start(serve=False)
            self.camera.start(serve=False)
        self.assertEqual(capture.call_count, 1)

    def test_stop_releases_camera(self):
        fake = FakeCamera(frame=blank_frame())
        with patch(VIDEO_CAPTURE, return_value=fake):
            self.camera.start(serve=False)
        self.camera.stop()
        self.assertFalse(self.camera.running)
        self.assertIsNone(self.camera.camera)
        self.assertTrue(fake.released)
        self.camera.stop()

    def test_restart_after_stop_with_server(self):
        self.camera.port = 0
        with patch(VIDEO_CAPTURE, side_effect=lambda i: FakeCamera(frame=blank_frame())):
            self.camera.start()
            self.camera.stop()
            self.camera.start()
        self.assertTrue(self.camera.running)

    def test_port_in_use_raises_and_cleans_up(self):
        self.camera.port = 0
        with patch(VIDEO_CAPTURE, side_effect=lambda i: FakeCamera(frame=blank_frame())):
            self.camera.start()
            other = CameraSubsystem(robot_id=2, port=self.camera.port)
            with self.assertRaises(RuntimeError):
                other.start()
        self.assertFalse(other.running)
        self.assertIsNone(other.camera)

    def test_read_failures_do_not_spin(self):
        fake = FakeCamera(frame=None)
        with patch(VIDEO_CAPTURE, return_value=fake):
            self.camera.start(serve=False)
            time.sleep(0.5)
        self.assertLess(fake.reads, 30)
        self.assertIsNone(self.camera.get_jpeg())

<<<<<<< HEAD
=======
    def test_detection_finds_red_block(self):
        frame = frame_with_block((0, 0, 255))
        result, blocks = self.camera.detect_color_blocks(frame)
        red = [b for b in blocks if b["color"] == "red"]
        self.assertEqual(len(red), 1)
        self.assertGreater(red[0]["area"], 500)
        self.assertEqual(result.shape, frame.shape)

    def test_detection_finds_green_and_blue_blocks(self):
        frame = blank_frame()
        frame[20:80, 20:100] = (0, 255, 0)
        frame[150:220, 200:300] = (255, 0, 0)
        _, blocks = self.camera.detect_color_blocks(frame)
        self.assertEqual(sorted(b["color"] for b in blocks), ["blue", "green"])

    def test_detection_reports_position(self):
        frame = frame_with_block((0, 0, 255), top=80, bottom=140, left=100, right=180)
        _, blocks = self.camera.detect_color_blocks(frame)
        block = blocks[0]
        self.assertAlmostEqual(block["center_x"], 140, delta=2)
        self.assertAlmostEqual(block["center_y"], 110, delta=2)
        self.assertLess(block["offset_x"], 0)
        self.assertGreaterEqual(block["offset_x"], -1)

    def test_detection_ignores_small_blobs(self):
        frame = frame_with_block((0, 0, 255), top=100, bottom=110, left=100, right=110)
        _, blocks = self.camera.detect_color_blocks(frame)
        self.assertEqual(blocks, [])

    def test_detection_ignores_gray_and_white(self):
        frame = blank_frame()
        frame[:, :160] = (128, 128, 128)
        frame[:, 160:] = (255, 255, 255)
        _, blocks = self.camera.detect_color_blocks(frame)
        self.assertEqual(blocks, [])

    def test_detection_does_not_modify_input(self):
        frame = frame_with_block((0, 0, 255))
        original = frame.copy()
        self.camera.detect_color_blocks(frame)
        np.testing.assert_array_equal(frame, original)

    def test_detection_handles_none(self):
        self.assertEqual(self.camera.detect_color_blocks(None), (None, []))

    def test_blocks_sorted_largest_first_and_find_block(self):
        frame = blank_frame()
        frame[10:40, 10:50] = (0, 0, 255)
        frame[100:200, 150:300] = (0, 0, 255)
        self.camera.process_frame(frame)
        blocks = self.camera.get_blocks()
        self.assertGreater(blocks[0]["area"], blocks[1]["area"])
        self.assertEqual(self.camera.find_block("red")["area"], blocks[0]["area"])
        self.assertIsNone(self.camera.find_block("green"))

    def test_detection_can_be_disabled(self):
        self.camera.process_frame(frame_with_block((0, 0, 255)))
        self.assertEqual(len(self.camera.get_blocks()), 1)
        self.camera.set_detection(False)
        self.assertFalse(self.camera.detect_blocks)
        self.assertEqual(self.camera.get_blocks(), [])
        self.camera.process_frame(frame_with_block((0, 0, 255)))
        self.assertEqual(self.camera.get_blocks(), [])

    def test_detection_callback_receives_blocks(self):
        received = []
        self.camera.detection_callback = received.append
        self.camera.process_frame(frame_with_block((0, 0, 255)))
        self.assertEqual(received[0][0]["color"], "red")

    def test_bad_callback_does_not_break_processing(self):
        def boom(blocks):
            raise ValueError("bad callback")
        self.camera.detection_callback = boom
        with self.assertLogs("CORE.subsystems.camera.camera", level="ERROR"):
            self.camera.process_frame(blank_frame())
        self.assertIsNotNone(self.camera.get_jpeg())

    def test_frames_resized_to_configured_resolution(self):
        self.camera.process_frame(blank_frame(640, 480))
        self.assertEqual(self.camera.get_frame().shape, (240, 320, 3))
        decoded = cv2.imdecode(np.frombuffer(self.camera.get_jpeg(), np.uint8),
                               cv2.IMREAD_COLOR)
        self.assertEqual(decoded.shape, (240, 320, 3))

>>>>>>> fca5865530122cbaee35ee18dee3b902a191f87e
    def test_flask_app_has_stream_route(self):
        response = self.camera.app.test_client().get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"/video_feed", response.data)

<<<<<<< HEAD
    def test_block_detection_is_disabled_by_default(self):
        self.assertFalse(self.camera.detect_blocks)
=======
    def test_snapshot_unavailable_before_first_frame(self):
        response = self.camera.app.test_client().get("/snapshot.jpg")
        self.assertEqual(response.status_code, 503)

    def test_snapshot_and_status_routes(self):
        self.camera.process_frame(frame_with_block((255, 0, 0)))
        client = self.camera.app.test_client()

        snap = client.get("/snapshot.jpg")
        self.assertEqual(snap.status_code, 200)
        self.assertEqual(snap.mimetype, "image/jpeg")
        self.assertTrue(snap.data.startswith(b"\xff\xd8"))

        status = json.loads(client.get("/status").data)
        self.assertEqual(status["robot_id"], 1)
        self.assertEqual(status["blocks"][0]["color"], "blue")
        self.assertTrue(status["stream_url"].endswith(":5000/video_feed"))

    def test_live_mjpeg_stream_to_two_viewers(self):
        """End to end: real HTTP server, two simultaneous viewers."""
        self.camera.port = 0
        self.camera.host_ip = "127.0.0.1"
        fake = FakeCamera(frame=frame_with_block((0, 0, 255)))
        with patch(VIDEO_CAPTURE, return_value=fake):
            self.camera.start()

        url = self.camera.get_stream_url()
        results = {}

        def viewer(name):
            results[name] = read_mjpeg_frames(url, 3)

        threads = [threading.Thread(target=viewer, args=(n,)) for n in ("a", "b")]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        for name in ("a", "b"):
            self.assertEqual(len(results[name]), 3, name)
            img = cv2.imdecode(np.frombuffer(results[name][0], np.uint8), cv2.IMREAD_COLOR)
            self.assertEqual(img.shape, (240, 320, 3))
        self.assertEqual(fake.max_concurrent, 1)

    def test_stream_ends_when_stopped(self):
        self.camera.port = 0
        self.camera.host_ip = "127.0.0.1"
        with patch(VIDEO_CAPTURE, return_value=FakeCamera(frame=blank_frame())):
            self.camera.start()
        generator = self.camera._generate_frames()
        self.assertTrue(next(generator).startswith(b"--frame"))
        self.camera.stop()
        with self.assertRaises(StopIteration):
            next(generator)
>>>>>>> fca5865530122cbaee35ee18dee3b902a191f87e


if __name__ == "__main__":
    unittest.main()
