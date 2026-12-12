import signal

import config
from mqtt_client import MqttClient
from remote_observer import RemoteObserver


robot_names = {1: "BRONNY", 2: "LEBRON"}


def run_terminal():
    """Run the supplied RemoteObserver without requiring Flask."""
    mqtt = MqttClient(
        config.BROKER,
        config.PORT,
        config.KEEPALIVE,
        client_id="remote-operator-terminal",
    )
    observer = RemoteObserver(mqtt)
    mqtt.set_last_will(config.topic("status"), config.LAST_WILL, config.QOS_COMMAND)
    mqtt.connect()
    observer.start()

    print("Remote Operator terminal mode connected")
    print(f"Subscribed to: {config.topic('observer')}")
    print("Waiting for Field Observer messages. Press Ctrl+C to stop.")

    try:
        signal.pause()
    except KeyboardInterrupt:
        pass
    finally:
        observer.shutdown()
        mqtt.disconnect()


def run_web():
    """Run the existing Flask Remote Operator station."""
    import urllib.error
    import urllib.request

    from flask import Flask, Response, jsonify, render_template, request

    mqtt = MqttClient(config.BROKER, config.PORT, config.KEEPALIVE)
    observer = RemoteObserver(mqtt)
    mqtt.set_last_will(config.topic("status"), config.LAST_WILL, config.QOS_COMMAND)
    mqtt.connect()
    observer.start()

    app = Flask(__name__)

    def get_camera_base(robot_id):
        camera_url = config.CAMERA_URLS.get(robot_id)
        if not camera_url:
            return None
        return camera_url.rsplit("/video_feed", 1)[0]

    def open_camera(robot_id, path):
        base = get_camera_base(robot_id)
        if base is None:
            return None
        try:
            return urllib.request.urlopen(base + path, timeout=5)
        except (urllib.error.URLError, urllib.error.HTTPError, OSError):
            return None

    @app.get("/")
    def index():
        return render_template("index.html", camera_urls=config.CAMERA_URLS)

    @app.post("/api/key")
    def api_key():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify(observer.get_state()), 400

        code = body.get("code")
        event = body.get("type")
        if isinstance(code, str) and event in ("keydown", "keyup"):
            observer.handle_key(code, event)
        return jsonify(observer.get_state())

    @app.get("/api/state")
    def api_state():
        return jsonify(observer.get_state())

    @app.get("/camera/<int:robot_id>/video_feed")
    def camera_video_feed(robot_id):
        upstream = open_camera(robot_id, "/video_feed")
        if upstream is None:
            return Response(
                "{} camera unreachable".format(
                    robot_names.get(robot_id, "Robot {}".format(robot_id))
                ),
                status=502,
            )
        content_type = upstream.headers.get(
            "Content-Type", "multipart/x-mixed-replace; boundary=frame"
        )

        def forward_frames():
            try:
                while True:
                    chunk = upstream.read1(16384)
                    if not chunk:
                        break
                    yield chunk
            finally:
                upstream.close()

        return Response(
            forward_frames(),
            content_type=content_type,
            headers={"Cache-Control": "no-cache, no-store"},
        )

    @app.get("/camera/<int:robot_id>/snapshot.jpg")
    def camera_snapshot(robot_id):
        upstream = open_camera(robot_id, "/snapshot.jpg")
        if upstream is None:
            return Response(
                "{} camera unreachable".format(
                    robot_names.get(robot_id, "Robot {}".format(robot_id))
                ),
                status=502,
            )
        with upstream:
            return Response(
                upstream.read(),
                mimetype=upstream.headers.get("Content-Type", "image/jpeg"),
            )

    @app.get("/camera/<int:robot_id>/status")
    def camera_status(robot_id):
        upstream = open_camera(robot_id, "/status")
        if upstream is None:
            return Response(
                "{} camera unreachable".format(
                    robot_names.get(robot_id, "Robot {}".format(robot_id))
                ),
                status=502,
            )
        with upstream:
            return Response(
                upstream.read(),
                mimetype=upstream.headers.get("Content-Type", "application/json"),
            )

    try:
        app.run(host=config.WEB_HOST, port=config.WEB_PORT, threaded=True)
    finally:
        observer.shutdown()
        mqtt.disconnect()


if __name__ == "__main__":
    try:
        import flask  # noqa: F401
    except ModuleNotFoundError:
        print("Flask not installed; starting terminal MQTT mode.")
        run_terminal()
    else:
        run_web()