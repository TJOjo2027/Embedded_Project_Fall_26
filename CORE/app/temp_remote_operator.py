"""Temporary Remote Operator MQTT receiver for local send/receive testing.

This file is temporary and should be removed or replaced when the real
Remote Operator implementation is available.
"""

import signal
import sys
import threading

import paho.mqtt.client as mqtt


class TempRemoteOperator:
    """Subscribe to the temporary Field Observer send topic and receive text."""

    # TODO: MODIFY TOPIC NAMES HERE
    SEND_TOPIC = "field_observer/to_remote_operator"

    # TODO: MODIFY TOPIC NAMES HERE
    ACKNOWLEDGE_TOPIC = "remote_operator/acknowledge"

    def __init__(self, broker_host, broker_port=1883, client_id="temp-remote-operator"):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.connected = threading.Event()
        self.last_message = None

        self.client = mqtt.Client(client_id=client_id)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code):
        """Subscribe after CONNACK so received payloads arrive only when connected."""
        if reason_code == 0:
            self.connected.set()
            # TODO: MODIFY TOPIC NAMES HERE
            client.subscribe(self.SEND_TOPIC, qos=1)
            print(f"Connected. Subscribed to: {self.SEND_TOPIC}")
        else:
            self.connected.clear()
            print(f"Connection rejected with reason code: {reason_code}")

    def _on_disconnect(self, client, userdata, reason_code):
        """Record loss of broker connectivity."""
        self.connected.clear()
        print("Disconnected from MQTT broker")

    def _on_message(self, client, userdata, message):
        """Decode and print a received text payload, then optionally send an acknowledgement."""
        payload = message.payload.decode("utf-8", errors="replace")
        self.last_message = payload
        print(f"Received on {message.topic}: {payload}")

        # TODO: MODIFY TOPIC NAMES HERE
        # The acknowledgement topic can be replaced later with the MQTT ICD topic.
        acknowledgement = f"ACK:{payload}"
        client.publish(self.ACKNOWLEDGE_TOPIC, payload=acknowledgement, qos=1)
        print(f"Acknowledgement sent on {self.ACKNOWLEDGE_TOPIC}: {acknowledgement}")

    def connect(self, timeout=10):
        """Connect and wait for a successful broker acknowledgement."""
        self.client.connect(self.broker_host, self.broker_port, keepalive=60)
        self.client.loop_start()

        if not self.connected.wait(timeout=timeout):
            self.client.loop_stop()
            raise ConnectionError(
                f"Unable to connect to MQTT broker "
                f"{self.broker_host}:{self.broker_port}"
            )

        return True

    def disconnect(self):
        """Stop the MQTT network loop and disconnect from the broker."""
        if self.connected.is_set():
            self.client.disconnect()
        self.client.loop_stop()
        self.connected.clear()


def main():
    """Run the temporary subscriber until Ctrl+C is pressed."""
    # The public EMQX broker is used for development testing; broker_host remains
    # configurable so the project can switch brokers without changing MQTT logic.
    broker_host = input("MQTT broker hostname [broker.emqx.io]: ").strip()
    broker_host = broker_host or "broker.emqx.io"

    broker_port_text = input("MQTT broker port [1883]: ").strip()
    broker_port = int(broker_port_text or "1883")

    receiver = TempRemoteOperator(broker_host=broker_host, broker_port=broker_port)

    try:
        receiver.connect()
        print("Waiting for Field Observer messages. Press Ctrl+C to stop.")
        stop_event = threading.Event()

        def stop(_signal_number, _frame):
            stop_event.set()

        signal.signal(signal.SIGINT, stop)
        signal.signal(signal.SIGTERM, stop)
        stop_event.wait()

    except (ConnectionError, TypeError, ValueError) as error:
        print(f"Error: {error}")
    finally:
        receiver.disconnect()


if __name__ == "__main__":
    main()
