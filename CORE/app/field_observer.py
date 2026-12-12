"""Field Observer MQTT interface for the Remote Operator."""

import json
import threading
import time

try:
    import config
    from mqtt_client import MqttClient
except ModuleNotFoundError:
    from CORE.app import config
    from CORE.app.mqtt_client import MqttClient


class FieldObserver:
    """Send JSON text messages and receive Remote Operator read receipts."""

    def __init__(self, broker_host=None, broker_port=None, client_id="field-observer"):
        self.broker_host = broker_host or config.BROKER
        self.broker_port = broker_port or config.PORT
        self.last_acknowledge = None
        self.last_sent_msg_id = None
        self._next_msg_id = 1
        self._ack_lock = threading.Lock()

        self.mqtt = MqttClient(
            broker=self.broker_host,
            port=self.broker_port,
            keepalive=config.KEEPALIVE,
            client_id=client_id,
        )
        self.mqtt.subscribe(config.topic("ack"), self._on_acknowledge)

        # Internal event to signal when an acknowledgement is received
        self._ack_event = threading.Event()

    def _on_acknowledge(self, topic, payload):
        """Store the Remote Operator read receipt for terminal display."""
        try:
            acknowledgement = json.loads(payload)
        except (json.JSONDecodeError, TypeError):
            acknowledgement = payload

        with self._ack_lock:
            self.last_acknowledge = acknowledgement

        # Signal that an acknowledgement has been received
        self._ack_event.set()

    def connect(self, timeout=10):
        """Connect to the configured MQTT broker."""
        return self.mqtt.connect(timeout=timeout)

    def disconnect(self):
        """Disconnect from the configured MQTT broker."""
        self.mqtt.disconnect()

    def send_text(self, robot_number, text):
        """Send a JSON text message using the Remote Operator observer topic."""
        if robot_number not in (1, 2):
            raise ValueError("robot_number must be 1 or 2")
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if not text.strip():
            raise ValueError("text cannot be empty")

        msg_id = self._next_msg_id
        self.last_sent_msg_id = msg_id
        with self._ack_lock:
            self.last_acknowledge = None
        self._ack_event.clear()

        payload = {
            config.KEY_SENDER: "Field Observer",
            config.KEY_TEXT: f"ROBOT_{robot_number}:{text.strip()}",
            config.KEY_MSG_ID: msg_id,
        }
        self._next_msg_id += 1

        return self.mqtt.publish(
            config.topic("observer"),
            payload,
            qos=config.QOS_COMMAND,
        )

    def get_acknowledge(self):
        """Return the latest acknowledgement received from the Remote Operator."""
        with self._ack_lock:
            return self.last_acknowledge

    def wait_for_acknowledgement(self, msg_id, timeout=10):
        """Wait for the acknowledgement matching msg_id."""
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            with self._ack_lock:
                acknowledgement = self.last_acknowledge

            if isinstance(acknowledgement, dict):
                if (
                    acknowledgement.get(config.KEY_MSG_ID) == msg_id
                    and acknowledgement.get(config.KEY_RECEIVED) is True
                ):
                    return True

            self._ack_event.wait(timeout=min(0.05, deadline - time.monotonic()))

        return False


def main():
    """Interactive terminal entry point for the Field Observer."""
    broker_host = input(
        f"MQTT broker hostname [{config.BROKER}]: "
    ).strip() or config.BROKER

    broker_port_text = input(
        f"MQTT broker port [{config.PORT}]: "
    ).strip()
    broker_port = int(broker_port_text or config.PORT)

    observer = FieldObserver(broker_host=broker_host, broker_port=broker_port)

    try:
        observer.connect(timeout=15)
        print("Connected to MQTT broker")

        while True:
            robot_text = input("Robot number (1 or 2, or q to quit): ").strip()
            if robot_text.lower() == "q":
                break

            text = input("Text to send: ").strip()
            if observer.send_text(int(robot_text), text):
                print("Message sent")
                msg_id = observer.last_sent_msg_id
                if observer.wait_for_acknowledgement(msg_id, timeout=10):
                    print("Received by Remote Operator!")
                else:
                    print("Acknowledgement timed out: Remote Operator did not respond.")
            else:
                print("Message could not be sent")

    except (ConnectionError, TypeError, ValueError) as error:
        print(f"Error: {error}")
    finally:
        observer.disconnect()
        print("Disconnected from MQTT broker")


if __name__ == "__main__":
    main()
