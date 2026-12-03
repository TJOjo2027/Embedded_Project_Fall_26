"""Reusable MQTT connection and message support for CORE application roles."""

import threading

import paho.mqtt.client as mqtt


class MQTTClient:
    """Own one Paho MQTT connection and expose simple string operations."""

    # TODO: MODIFY TOPIC NAMES HERE
    # Replace these placeholder names with the MQTT ICD topic names later.
    SEND_TOPIC = "field_observer/to_remote_operator"
    ACKNOWLEDGE_TOPIC = "remote_operator/acknowledge"

    def __init__(
        self,
        broker_host,
        broker_port=1883,
        client_id="core-mqtt-client",
        keepalive=60,
    ):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.keepalive = keepalive
        self.connected = threading.Event()
        self.last_message = None

        self.client = mqtt.Client(client_id=client_id)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code):
        """Mark connected after CONNACK and subscribe to the acknowledgement topic."""
        if reason_code == 0:
            self.connected.set()
            # TODO: MODIFY TOPIC NAMES HERE
            client.subscribe(self.ACKNOWLEDGE_TOPIC, qos=1)
        else:
            self.connected.clear()

    def _on_disconnect(self, client, userdata, reason_code):
        """Clear connected state when the broker connection is lost."""
        self.connected.clear()

    def _on_message(self, client, userdata, message):
        """Decode a received MQTT payload and retain it for later inspection."""
        self.last_message = message.payload.decode("utf-8", errors="replace")

    def connect(self, timeout=10):
        """Start MQTT networking and wait for a successful broker connection."""
        self.client.connect(
            host=self.broker_host,
            port=self.broker_port,
            keepalive=self.keepalive,
        )
        self.client.loop_start()

        if not self.connected.wait(timeout=timeout):
            self.client.loop_stop()
            raise ConnectionError(
                f"Unable to connect to MQTT broker "
                f"{self.broker_host}:{self.broker_port}"
            )

        return True

    def disconnect(self):
        """Stop MQTT networking and disconnect cleanly."""
        if self.connected.is_set():
            self.client.disconnect()
        self.client.loop_stop()
        self.connected.clear()

    @property
    def is_connected(self):
        """Return whether the broker connection is currently established."""
        return self.connected.is_set()

    def publish_text(self, text, topic=None):
        """Publish a plain text string to the send topic."""
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if not text.strip():
            raise ValueError("text cannot be empty")
        if not self.is_connected:
            raise ConnectionError("MQTT client is not connected")

        # TODO: MODIFY TOPIC NAMES HERE
        publish_topic = topic or self.SEND_TOPIC
        result = self.client.publish(publish_topic, payload=text, qos=1)

        return result.rc == mqtt.MQTT_ERR_SUCCESS

    def get_last_message(self):
        """Return the latest acknowledgement text received from the broker."""
        return self.last_message
