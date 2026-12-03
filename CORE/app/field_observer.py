"""Field Observer MQTT interface for sending text commands to the Remote Operator.

This module intentionally uses one MQTT client connection.  The payload text
selects whether Robot 1 or Robot 2 is the target.
"""

import threading

from CORE.app.mqtt_client import MQTTClient


class FieldObserver:
    """Send text commands to the Remote Operator and receive acknowledgements."""

    # TODO: MODIFY TOPIC NAMES HERE
    # Replace these placeholder names with the exact MQTT ICD topic names later.
    SEND_TOPIC = "field_observer/to_remote_operator"
    ACKNOWLEDGE_TOPIC = "remote_operator/acknowledge"

    def __init__(
        self,
        broker_host,
        broker_port=1883,
        client_id="field-observer",
    ):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.connected = threading.Event()
        self.last_acknowledge = None

        # Reuse the common MQTT connection implementation so connection behavior
        # is tested and maintained in one place.
        self.mqtt = MQTTClient(
            broker_host=broker_host,
            broker_port=broker_port,
            client_id=client_id,
        )
        self.mqtt.SEND_TOPIC = self.SEND_TOPIC
        self.mqtt.ACKNOWLEDGE_TOPIC = self.ACKNOWLEDGE_TOPIC

    def connect(self, timeout=10):
        """Connect to the broker through the reusable MQTT client."""
        connected = self.mqtt.connect(timeout=timeout)
        self.connected.set()
        return connected

    def disconnect(self):
        """Disconnect cleanly through the reusable MQTT client."""
        self.mqtt.disconnect()
        self.connected.clear()

    def send_text(self, robot_number, text):
        """Send text for Robot 1 or Robot 2.

        The temporary payload format is: ``ROBOT_<number>:<text>``.
        """
        if robot_number not in (1, 2):
            raise ValueError("robot_number must be 1 or 2")
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if not text.strip():
            raise ValueError("text cannot be empty")

        payload = f"ROBOT_{robot_number}:{text.strip()}"

        # TODO: MODIFY TOPIC NAMES HERE
        # Replace SEND_TOPIC when the MQTT ICD topic name is available.
        return self.mqtt.publish_text(payload, topic=self.SEND_TOPIC)

    def get_acknowledge(self):
        """Return the latest acknowledgement received from the Remote Operator."""
        acknowledgement = self.mqtt.get_last_message()
        self.last_acknowledge = acknowledgement
        return self.last_acknowledge


def main():
    """Simple interactive entry point for manually testing MQTT text sending."""
    # The public EMQX broker is used for development testing; broker_host remains
    # configurable so the project can switch brokers without changing MQTT logic.
    broker_host = input("MQTT broker hostname [broker.emqx.io]: ").strip()
    broker_host = broker_host or "broker.emqx.io"

    broker_port_text = input("MQTT broker port [1883]: ").strip()
    broker_port = int(broker_port_text or "1883")

    observer = FieldObserver(broker_host=broker_host, broker_port=broker_port)

    try:
        observer.connect()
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
