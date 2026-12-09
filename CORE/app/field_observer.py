"""Field Observer MQTT interface for the Remote Operator."""

import json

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
        self._next_msg_id = 1

        self.mqtt = MqttClient(
            broker=self.broker_host,
            port=self.broker_port,
            keepalive=config.KEEPALIVE,
            client_id=client_id,
        )
        self.mqtt.subscribe(config.topic("ack"), self._on_acknowledge)

    def _on_acknowledge(self, topic, payload):
        """Store the Remote Operator read receipt for terminal display."""
        try:
            self.last_acknowledge = json.loads(payload)
        except (json.JSONDecodeError, TypeError):
            self.last_acknowledge = payload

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

        payload = {
            config.KEY_SENDER: "Field Observer",
            config.KEY_TEXT: f"ROBOT_{robot_number}:{text.strip()}",
            config.KEY_MSG_ID: self._next_msg_id,
        }
        self._next_msg_id += 1

        return self.mqtt.publish(
            config.topic("observer"),
            payload,
            qos=config.QOS_COMMAND,
        )

    def get_acknowledge(self):
        """Return the latest acknowledgement received from the Remote Operator."""
        return self.last_acknowledge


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
            else:
                print("Message could not be sent")

            acknowledgement = observer.get_acknowledge()
            if acknowledgement is not None:
                print(f"Acknowledgement: {acknowledgement}")

    except (ConnectionError, TypeError, ValueError) as error:
        print(f"Error: {error}")
    finally:
        observer.disconnect()
        print("Disconnected from MQTT broker")


if __name__ == "__main__":
    main()
"""Field Observer MQTT interface for the Remote Operator."""

import json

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
        self._next_msg_id = 1

        self.mqtt = MqttClient(
            broker=self.broker_host,
            port=self.broker_port,
            keepalive=config.KEEPALIVE,
            client_id=client_id,
        )
        self.mqtt.subscribe(config.topic("ack"), self._on_acknowledge)

    def _on_acknowledge(self, topic, payload):
        """Store the Remote Operator read receipt for terminal display."""
        try:
            self.last_acknowledge = json.loads(payload)
        except (json.JSONDecodeError, TypeError):
            self.last_acknowledge = payload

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

        payload = {
            config.KEY_SENDER: "Field Observer",
            config.KEY_TEXT: f"ROBOT_{robot_number}:{text.strip()}",
            config.KEY_MSG_ID: self._next_msg_id,
        }
        self._next_msg_id += 1

        return self.mqtt.publish(
            config.topic("observer"),
            payload,
            qos=config.QOS_COMMAND,
        )

    def get_acknowledge(self):
        """Return the latest acknowledgement received from the Remote Operator."""
        return self.last_acknowledge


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
            else:
                print("Message could not be sent")

            acknowledgement = observer.get_acknowledge()
            if acknowledgement is not None:
                print(f"Acknowledgement: {acknowledgement}")

    except (ConnectionError, TypeError, ValueError) as error:
        print(f"Error: {error}")
    finally:
        observer.disconnect()
        print("Disconnected from MQTT broker")


if __name__ == "__main__":
    main()
