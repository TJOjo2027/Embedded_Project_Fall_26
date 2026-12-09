import signal

import config
from mqtt_client import MqttClient
from remote_observer import RemoteObserver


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
    from flask import Flask, jsonify, render_template, request

    mqtt = MqttClient(config.BROKER, config.PORT, config.KEEPALIVE)
    observer = RemoteObserver(mqtt)
    mqtt.set_last_will(config.topic("status"), config.LAST_WILL, config.QOS_COMMAND)
    mqtt.connect()
    observer.start()

    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template("index.html")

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
import signal

import config
from mqtt_client import MqttClient
from remote_observer import RemoteObserver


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
    from flask import Flask, jsonify, render_template, request

    mqtt = MqttClient(config.BROKER, config.PORT, config.KEEPALIVE)
    observer = RemoteObserver(mqtt)
    mqtt.set_last_will(config.topic("status"), config.LAST_WILL, config.QOS_COMMAND)
    mqtt.connect()
    observer.start()

    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template("index.html")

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