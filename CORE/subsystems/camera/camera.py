"""Camera capture, block detection, and MJPEG streaming."""

import threading

import cv2
from flask import Flask, Response
import numpy as np


class CameraSubsystem:
    """Captures frames, finds colored blocks, and streams MJPEG video."""

    def __init__(
        self,
        robot_id,
        port=5000,
        resolution=(640, 480),
        jpeg_quality=70,
        host_ip="0.0.0.0",
        stream_endpoint="/video_feed",
    ):
        self.robot_id = robot_id
        self.camera_index = 0
        self.resolution = resolution
        self.jpeg_quality = jpeg_quality
        self.host_ip = host_ip
        self.port = port
        self.stream_endpoint = stream_endpoint
        self.detect_blocks = False

        self.hsv_ranges = {
            "red": (
                (np.array([0, 100, 100]), np.array([10, 255, 255])),
                (np.array([170, 100, 100]), np.array([179, 255, 255])),
            ),
            "green": (
                (np.array([35, 100, 100]), np.array([85, 255, 255])),
            ),
            "blue": (
                (np.array([90, 100, 100]), np.array([130, 255, 255])),
            ),
        }

        self.app = Flask("camera-" + str(robot_id))
        self.camera = None
        self.running = False
        self._server_thread = None

        app = self.app

        @app.route("/")
        def index():
            return (
                '<html><body><h1>Robot ' + str(robot_id)
                + ' Camera</h1><img src="' + stream_endpoint
                + '"></body></html>'
            )

        @app.route(stream_endpoint)
        def video_feed_route():
            return Response(
                self._generate_frames(),
                mimetype="multipart/x-mixed-replace; boundary=frame",
            )

    def get_local_ip(self):
        """Return the configured host IP used in the camera URL."""
        if self.host_ip == "0.0.0.0":
            import socket

            connection = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                connection.connect(("169.254.36.100", 80))
                return connection.getsockname()[0]
            except OSError:
                return "127.0.0.1"
            finally:
                connection.close()
        return self.host_ip

    def get_stream_url(self):
        """Return the HTTP MJPEG stream URL."""
        ip = self.get_local_ip()
        return "http://{}:{}{}".format(ip, self.port, self.stream_endpoint)

    def start(self):
        """Start the camera capture and HTTP server."""
        if self.running:
            return

        self.camera = cv2.VideoCapture(self.camera_index)
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])

        if not self.camera.isOpened():
            self.camera.release()
            self.camera = None
            raise RuntimeError("Could not open camera")

        self.running = True
        self._server_thread = threading.Thread(
            target=self._run_server,
            daemon=True,
        )
        self._server_thread.start()

    def stop(self):
        """Stop camera capture."""
        self.running = False
        if self.camera is not None:
            self.camera.release()
            self.camera = None

    def set_detection(self, enabled):
        """Enable or disable colored block detection."""
        self.detect_blocks = bool(enabled)

    def detect_color_blocks(self, frame):
        """Find red, green, and blue blocks and return frame and block list."""
        if frame is None:
            return frame, []

        result = frame.copy()
        hsv = cv2.cvtColor(result, cv2.COLOR_BGR2HSV)
        blocks = []

        for color_name, ranges in self.hsv_ranges.items():
            mask = None

            for lower, upper in ranges:
                color_mask = cv2.inRange(hsv, lower, upper)
                if mask is None:
                    mask = color_mask
                else:
                    mask = cv2.bitwise_or(mask, color_mask)

            mask = cv2.morphologyEx(
                mask,
                cv2.MORPH_OPEN,
                np.ones((5, 5), np.uint8),
            )
            contours, _ = cv2.findContours(
                mask,
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE,
            )

            for contour in contours:
                area = cv2.contourArea(contour)
                if area < 500:
                    continue

                x, y, width, height = cv2.boundingRect(contour)
                center_x = x + width // 2
                center_y = y + height // 2

                cv2.rectangle(
                    result,
                    (x, y),
                    (x + width, y + height),
                    (0, 255, 255),
                    2,
                )
                cv2.putText(
                    result,
                    color_name,
                    (x, max(y - 5, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 255),
                    2,
                )

                blocks.append(
                    {
                        "color": color_name,
                        "center_x": center_x,
                        "center_y": center_y,
                        "area": int(area),
                    }
                )

        return result, blocks

    def _generate_frames(self):
        """Yield JPEG frames for the Flask MJPEG response."""
        while self.running:
            if self.camera is None:
                break

            success, frame = self.camera.read()
            if not success:
                continue

            frame = cv2.resize(frame, self.resolution)
            if self.detect_blocks:
                frame, _ = self.detect_color_blocks(frame)

            success, encoded = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality],
            )
            if not success:
                continue

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + encoded.tobytes()
                + b"\r\n"
            )

    def _video_feed_route(self):
        """Create the MJPEG route response."""
        return Response(
            self._generate_frames(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    def _run_server(self):
        """Run the Flask server."""
        self.app.run(
            host="0.0.0.0",
            port=self.port,
            threaded=True,
            debug=False,
            use_reloader=False,
        )
