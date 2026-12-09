import html
import logging
import threading
import urllib.error
import urllib.request

from flask import Flask, Response, abort
from werkzeug.serving import make_server

log = logging.getLogger(__name__)


class StreamRelay:
    """Forwards robot camera streams to machines that cannot reach the robots."""

    def __init__(self, robots, host_ip="0.0.0.0", port=8000, timeout=5.0,
                 chunk_size=16384):
        self.robots = {str(robot_id): url.rstrip("/") for robot_id, url in robots.items()}
        self.host_ip = host_ip
        self.port = port
        self.timeout = timeout
        self.chunk_size = chunk_size
        self.running = False
        self._server = None
        self._server_thread = None

        self.app = Flask("camera-relay")
        self._register_routes()

    def _robot_url(self, robot_id, path):
        base = self.robots.get(str(robot_id))
        if base is None:
            abort(404, "Unknown robot {}".format(robot_id))
        return base + path

    def _open(self, url):
        try:
            return urllib.request.urlopen(url, timeout=self.timeout)
        except urllib.error.HTTPError as exc:
            return exc
        except (urllib.error.URLError, OSError) as exc:
            log.warning("Cannot reach %s: %s", url, exc)
            return None

    def _register_routes(self):
        app = self.app

        @app.route("/")
        def index():
            cells = "".join(
                "<div style=\"display:inline-block;margin:8px;text-align:center\">"
                "<h2>Robot {rid}</h2>"
                "<img src=\"/robot/{rid}/video_feed\" width=\"640\" "
                "alt=\"Robot {rid} stream unavailable\"></div>".format(rid=html.escape(rid))
                for rid in self.robots
            )
            return ("<html><head><title>Robot Cameras</title></head>"
                    "<body style=\"font-family:sans-serif\">{}</body></html>").format(cells)

        @app.route("/robot/<robot_id>/video_feed")
        def video_feed(robot_id):
            upstream = self._open(self._robot_url(robot_id, "/video_feed"))
            if upstream is None:
                return Response("Robot {} camera unreachable".format(robot_id), status=502)
            if upstream.status != 200:
                return self._copy_response(upstream)
            content_type = upstream.headers.get(
                "Content-Type", "multipart/x-mixed-replace; boundary=frame")

            def forward():
                try:
                    while True:
                        chunk = upstream.read1(self.chunk_size)
                        if not chunk:
                            break
                        yield chunk
                except OSError as exc:
                    log.warning("Robot %s stream ended: %s", robot_id, exc)
                finally:
                    upstream.close()

            return Response(forward(), content_type=content_type,
                            headers={"Cache-Control": "no-cache, no-store"})

        @app.route("/robot/<robot_id>/snapshot.jpg")
        def snapshot(robot_id):
            return self._pass_through(robot_id, "/snapshot.jpg")

        @app.route("/robot/<robot_id>/status")
        def status(robot_id):
            return self._pass_through(robot_id, "/status")

        @app.route("/health")
        def health():
            return {"running": self.running, "robot_ids": sorted(self.robots)}

    def _pass_through(self, robot_id, path):
        upstream = self._open(self._robot_url(robot_id, path))
        if upstream is None:
            return Response("Robot {} camera unreachable".format(robot_id), status=502)
        return self._copy_response(upstream)

    @staticmethod
    def _copy_response(upstream):
        with upstream:
            return Response(upstream.read(), status=upstream.status,
                            content_type=upstream.headers.get("Content-Type"))

    def start(self):
        if self.running:
            return
        try:
            self._server = make_server(self.host_ip, self.port, self.app, threaded=True)
        except (OSError, SystemExit) as exc:
            self._server = None
            raise RuntimeError(
                "Could not start relay on port {}: {}".format(self.port, exc)) from exc
        self.port = self._server.server_port
        self._server_thread = threading.Thread(
            target=self._server.serve_forever, name="camera-relay", daemon=True)
        self._server_thread.start()
        self.running = True

    def stop(self):
        self.running = False
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._server_thread is not None:
            self._server_thread.join(timeout=2.0)
            self._server_thread = None