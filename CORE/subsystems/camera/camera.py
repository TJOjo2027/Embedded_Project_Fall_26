import html
import json
import logging
import socket
import threading
import time

import cv2
import numpy as np
from flask import Flask, Response
from werkzeug.serving import make_server

log = logging.getLogger(__name__)


DEFAULT_HSV_RANGES = {
    "red": (
        (np.array([0, 100, 100]), np.array([10, 255, 255])),
        (np.array([170, 100, 100]), np.array([179, 255, 255])),
    ),
    "green": ((np.array([35, 100, 100]), np.array([85, 255, 255])),),
    "blue": ((np.array([90, 100, 100]), np.array([130, 255, 255])),),
}

OVERLAY_COLORS = {
    "red": (0, 0, 255),
    "green": (0, 255, 0),
    "blue": (255, 0, 0),
}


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
        camera_index=0,
        fps=15,
        min_block_area=500,
        detection_callback=None,
        route_probe_ip="8.8.8.8",
    ):
        self.robot_id = robot_id
        self.port = port
        self.resolution = tuple(resolution)
        self.jpeg_quality = int(jpeg_quality)
        self.host_ip = host_ip
        self.stream_endpoint = stream_endpoint
<<<<<<< HEAD
        self.detect_blocks = False
=======
        self.camera_index = camera_index
        self.fps = fps
        self.min_block_area = min_block_area
        self.detection_callback = detection_callback
        self.route_probe_ip = route_probe_ip
        self.detect_blocks = True
        self.hsv_ranges = dict(DEFAULT_HSV_RANGES)
>>>>>>> fca5865530122cbaee35ee18dee3b902a191f87e

        self.camera = None
        self.running = False

        self._frame_cond = threading.Condition()
        self._latest_jpeg = None
        self._latest_frame = None
        self._latest_blocks = []
        self._frame_id = 0
        self._last_frame_time = None

        self._stop_event = threading.Event()
        self._capture_thread = None
        self._server = None
        self._server_thread = None

        self.app = Flask("camera-" + str(robot_id))
        self._register_routes()

    def _register_routes(self):
        app = self.app
        title = html.escape("Robot {} Camera".format(self.robot_id))
        endpoint = html.escape(self.stream_endpoint, quote=True)

        @app.route("/")
        def index():
            return (
                "<html><head><title>{t}</title></head>"
                "<body><h1>{t}</h1><img src=\"{e}\"></body></html>"
            ).format(t=title, e=endpoint)

        @app.route(self.stream_endpoint)
        def video_feed():
            return Response(
                self._generate_frames(),
                mimetype="multipart/x-mixed-replace; boundary=frame",
                headers={"Cache-Control": "no-cache, no-store"},
            )

        @app.route("/snapshot.jpg")
        def snapshot():
            jpeg = self.get_jpeg()
            if jpeg is None:
                return Response("No frame available", status=503)
            return Response(jpeg, mimetype="image/jpeg")

        @app.route("/status")
        def status():
            return Response(json.dumps(self.get_status()), mimetype="application/json")

    def get_local_ip(self):
        """Return the IP address other machines should use to reach us.

        If host_ip is a specific address, that is returned. If it is
        0.0.0.0 (listen on all interfaces), the outbound interface address
        is found by "connecting" a UDP socket (no packet is sent).
        """
        if self.host_ip != "0.0.0.0":
            return self.host_ip

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect((self.route_probe_ip, 80))
            return sock.getsockname()[0]
        except OSError:
            pass
        finally:
            sock.close()

        try:
            ip = socket.gethostbyname(socket.gethostname())
            if not ip.startswith("127."):
                return ip
        except OSError:
            pass
        return "127.0.0.1"

    def get_stream_url(self):
        """Return the HTTP MJPEG stream URL (what the operator site embeds)."""
        return "http://{}:{}{}".format(self.get_local_ip(), self.port, self.stream_endpoint)

    def start(self, serve=True):
        """Open the camera, start the capture thread and (optionally) the server.

        Raises RuntimeError if the camera cannot be opened or the port is
        already in use. On failure nothing is left running.
        """
        if self.running:
            return

        camera = cv2.VideoCapture(self.camera_index)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        if not camera.isOpened():
            camera.release()
            raise RuntimeError(
                "Could not open camera index {}".format(self.camera_index)
            )
        self.camera = camera

        self._stop_event.clear()
        self.running = True
        self._capture_thread = threading.Thread(
            target=self._capture_loop, name="camera-capture", daemon=True
        )
        self._capture_thread.start()

        if serve:
            try:
                self._start_server()
            except Exception:
                self.stop()
                raise

        log.info("Camera started; stream at %s", self.get_stream_url())

    def stop(self):
        """Stop the server and capture thread, then release the camera.

        Safe to call more than once. start() may be called again afterwards.
        """
        self.running = False
        self._stop_event.set()
        with self._frame_cond:
            self._frame_cond.notify_all()

        self._stop_server()

        if self._capture_thread is not None:
            if self._capture_thread is not threading.current_thread():
                self._capture_thread.join(timeout=2.0)
            self._capture_thread = None

        if self.camera is not None:
            self.camera.release()
            self.camera = None

    def _start_server(self):
        """Bind the HTTP server and serve it in a background thread."""
        try:
            self._server = make_server(
                self.host_ip, self.port, self.app, threaded=True
            )
        except (OSError, SystemExit) as exc:
            self._server = None
            raise RuntimeError(
                "Could not start camera server on port {}: {}".format(self.port, exc)
            ) from exc

        self.port = self._server.server_port
        self._server_thread = threading.Thread(
            target=self._server.serve_forever, name="camera-http", daemon=True
        )
        self._server_thread.start()

    def _stop_server(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._server_thread is not None:
            self._server_thread.join(timeout=2.0)
            self._server_thread = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.stop()

    def _capture_loop(self):
        period = 1.0 / self.fps if self.fps else 0.0
        failures = 0

        while not self._stop_event.is_set():
            started = time.monotonic()
            camera = self.camera
            if camera is None:
                break

            success, frame = camera.read()
            if not success or frame is None:
                failures += 1
                if failures == 30:
                    log.warning("Camera read keeps failing")
                self._stop_event.wait(0.05)
                continue
            failures = 0

            self.process_frame(frame)

            if period:
                remaining = period - (time.monotonic() - started)
                if remaining > 0:
                    self._stop_event.wait(remaining)

    def process_frame(self, frame):
        """Resize, detect, encode, and publish one frame. Returns the block list.

        Called by the capture thread; exposed so it can be tested directly.
        """
        width, height = self.resolution
        if frame.shape[1] != width or frame.shape[0] != height:
            frame = cv2.resize(frame, (width, height))

        blocks = []
        output = frame
        if self.detect_blocks:
            output, blocks = self.detect_color_blocks(frame)

        ok, encoded = cv2.imencode(
            ".jpg", output, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality]
        )
        if not ok:
            return blocks

        with self._frame_cond:
            self._latest_frame = frame
            self._latest_jpeg = encoded.tobytes()
            self._latest_blocks = blocks
            self._frame_id += 1
            self._last_frame_time = time.time()
            self._frame_cond.notify_all()

        if self.detection_callback is not None and self.detect_blocks:
            try:
                self.detection_callback(blocks)
            except Exception:
                log.exception("Detection callback failed")

        return blocks

    def _generate_frames(self):
        """Yield multipart JPEG chunks, one per new frame, until stopped."""
        last_id = -1
        while self.running:
            with self._frame_cond:
                if self._frame_id == last_id:
                    self._frame_cond.wait(timeout=1.0)
                if not self.running:
                    break
                if self._frame_id == last_id or self._latest_jpeg is None:
                    continue
                last_id = self._frame_id
                jpeg = self._latest_jpeg

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n"
                b"Content-Length: " + str(len(jpeg)).encode() + b"\r\n\r\n"
                + jpeg
                + b"\r\n"
            )

    def get_jpeg(self):
        """Return the latest encoded JPEG (with overlay), or None."""
        with self._frame_cond:
            return self._latest_jpeg

    def get_frame(self):
        """Return a copy of the latest raw BGR frame (no overlay), or None."""
        with self._frame_cond:
            return None if self._latest_frame is None else self._latest_frame.copy()

    def get_blocks(self):
        """Return the blocks found in the latest frame (list of dicts)."""
        with self._frame_cond:
            return list(self._latest_blocks)

    def find_block(self, color):
        """Return the largest block of the given color, or None."""
        matches = [b for b in self.get_blocks() if b["color"] == color]
        if not matches:
            return None
        return max(matches, key=lambda b: b["area"])

    def get_status(self):
        """Return a JSON-friendly status dict (suitable for an MQTT payload)."""
        with self._frame_cond:
            blocks = list(self._latest_blocks)
            last = self._last_frame_time
        return {
            "robot_id": self.robot_id,
            "running": self.running,
            "stream_url": self.get_stream_url(),
            "detection_enabled": self.detect_blocks,
            "resolution": list(self.resolution),
            "last_frame_time": last,
            "blocks": blocks,
        }

    def set_detection(self, enabled):
        """Enable or disable colored block detection."""
        self.detect_blocks = bool(enabled)
        if not self.detect_blocks:
            with self._frame_cond:
                self._latest_blocks = []

    def detect_color_blocks(self, frame):
        """Find red, green, and blue blocks.

        Returns (annotated_copy_of_frame, blocks). Each block is a dict:
            color       "red" | "green" | "blue"
            x, y        top-left corner of the bounding box (pixels)
            width, height
            center_x, center_y   (pixels)
            area        contour area (pixels^2)
            offset_x    -1.0 (left edge) .. 0.0 (centered) .. +1.0 (right edge)
            offset_y    -1.0 (top) .. +1.0 (bottom)
        Blocks are sorted largest first (largest is usually closest).
        """
        if frame is None:
            return frame, []

        result = frame.copy()
        frame_h, frame_w = frame.shape[:2]
        hsv = cv2.cvtColor(cv2.GaussianBlur(frame, (5, 5), 0), cv2.COLOR_BGR2HSV)
        kernel = np.ones((5, 5), np.uint8)
        blocks = []

        for color_name, ranges in self.hsv_ranges.items():
            mask = None
            for lower, upper in ranges:
                part = cv2.inRange(hsv, lower, upper)
                mask = part if mask is None else cv2.bitwise_or(mask, part)

            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            contours, _ = cv2.findContours(
                mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )

            for contour in contours:
                area = cv2.contourArea(contour)
                if area < self.min_block_area:
                    continue

                x, y, width, height = cv2.boundingRect(contour)
                center_x = x + width // 2
                center_y = y + height // 2
                blocks.append(
                    {
                        "color": color_name,
                        "x": int(x),
                        "y": int(y),
                        "width": int(width),
                        "height": int(height),
                        "center_x": int(center_x),
                        "center_y": int(center_y),
                        "area": int(area),
                        "offset_x": round((center_x - frame_w / 2) / (frame_w / 2), 3),
                        "offset_y": round((center_y - frame_h / 2) / (frame_h / 2), 3),
                    }
                )

                label_color = OVERLAY_COLORS.get(color_name, (0, 255, 255))
                cv2.rectangle(result, (x, y), (x + width, y + height), (0, 255, 255), 2)
                cv2.drawMarker(result, (center_x, center_y), (0, 255, 255),
                               cv2.MARKER_CROSS, 10, 2)
                label_pos = (x, max(y - 5, 15))
                cv2.putText(result, color_name, label_pos,
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 4)
                cv2.putText(result, color_name, label_pos,
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, label_color, 2)

        blocks.sort(key=lambda b: b["area"], reverse=True)

        cx, cy = frame_w // 2, frame_h // 2
        cv2.line(result, (cx - 8, cy), (cx + 8, cy), (255, 255, 255), 1)
        cv2.line(result, (cx, cy - 8), (cx, cy + 8), (255, 255, 255), 1)

        return result, blocks
