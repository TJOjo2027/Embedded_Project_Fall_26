import json
import socket
import time
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

import cv2
import numpy as np

from CORE.subsystems.camera.camera import CameraSubsystem
from CORE.subsystems.camera.relay import StreamRelay
from CORE.subsystems.camera.run_relay import parse_robot
from CORE.tests.camera.test_camera import FakeCamera, frame_with_block, read_mjpeg_frames

VIDEO_CAPTURE = "CORE.subsystems.camera.camera.cv2.VideoCapture"


def unused_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class StreamRelayTests(unittest.TestCase):
    def setUp(self):
        self.robot = CameraSubsystem(
            robot_id=1,
            port=0,
            resolution=(320, 240),
            host_ip="127.0.0.1",
        )
        with patch(VIDEO_CAPTURE, return_value=FakeCamera(frame=frame_with_block((0, 0, 255)))):
            self.robot.start()
        deadline = time.monotonic() + 5
        while self.robot.get_jpeg() is None and time.monotonic() < deadline:
            time.sleep(0.01)
        self.dead_robot_url = "http://127.0.0.1:{}".format(unused_port())
        self.relay = StreamRelay(
            {1: "http://127.0.0.1:{}".format(self.robot.port), 2: self.dead_robot_url},
            host_ip="127.0.0.1", port=0, timeout=2.0)
        self.relay.start()
        self.base = "http://127.0.0.1:{}".format(self.relay.port)

    def tearDown(self):
        self.relay.stop()
        self.robot.stop()

    def test_relayed_stream_delivers_frames(self):
        frames = read_mjpeg_frames(self.base + "/robot/1/video_feed", 3)
        self.assertEqual(len(frames), 3)
        img = cv2.imdecode(np.frombuffer(frames[0], np.uint8), cv2.IMREAD_COLOR)
        self.assertEqual(img.shape, (240, 320, 3))

    def test_status_is_passed_through(self):
        with urllib.request.urlopen(self.base + "/robot/1/status", timeout=5) as response:
            status = json.loads(response.read())
        self.assertEqual(status["robot_id"], 1)
        self.assertEqual(status["blocks"][0]["color"], "red")

    def test_snapshot_is_passed_through(self):
        with urllib.request.urlopen(self.base + "/robot/1/snapshot.jpg", timeout=5) as response:
            self.assertEqual(response.headers["Content-Type"], "image/jpeg")
            self.assertTrue(response.read().startswith(b"\xff\xd8"))

    def test_robot_error_status_is_passed_through(self):
        idle_robot = CameraSubsystem(robot_id=3, port=0, host_ip="127.0.0.1")
        idle_robot._start_server()
        try:
            self.relay.robots["3"] = "http://127.0.0.1:{}".format(idle_robot.port)
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(self.base + "/robot/3/snapshot.jpg", timeout=5)
            self.assertEqual(ctx.exception.code, 503)
        finally:
            idle_robot._stop_server()

    def test_unreachable_robot_returns_502(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(self.base + "/robot/2/video_feed", timeout=5)
        self.assertEqual(ctx.exception.code, 502)

    def test_unknown_robot_returns_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(self.base + "/robot/9/video_feed", timeout=5)
        self.assertEqual(ctx.exception.code, 404)

    def test_index_shows_every_robot(self):
        with urllib.request.urlopen(self.base + "/", timeout=5) as response:
            page = response.read().decode()
        self.assertIn("/robot/1/video_feed", page)
        self.assertIn("/robot/2/video_feed", page)

    def test_relay_can_restart(self):
        self.relay.stop()
        self.relay.port = 0
        self.relay.start()
        self.assertTrue(self.relay.running)

    def test_health_shows_configured_robots(self):
        with urllib.request.urlopen(self.base + "/health", timeout=5) as response:
            health = json.loads(response.read())
        self.assertTrue(health["running"])
        self.assertIn("1", health["robot_ids"])
        self.assertIn("2", health["robot_ids"])


class ParseRobotTests(unittest.TestCase):
    def test_ip_only_gets_default_port(self):
        self.assertEqual(parse_robot("1=192.168.6.157"), ("1", "http://192.168.6.157:5000"))

    def test_ip_with_port(self):
        self.assertEqual(parse_robot("2=10.0.0.5:5001"), ("2", "http://10.0.0.5:5001"))

    def test_bad_value_rejected(self):
        with self.assertRaises(Exception):
            parse_robot("192.168.6.157")


if __name__ == "__main__":
    unittest.main()