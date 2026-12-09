"""Shared MQTT client for the Field Observer and Remote Operator."""

import json
import threading
import time

import paho.mqtt.client as mqtt


class MqttClient:
    """MQTT wrapper used by RemoteObserver and FieldObserver."""

    def __init__(self, broker, port=1883, keepalive=60, client_id=None):
        self.broker = broker
        self.port = port
        self.keepalive = keepalive
        self.connected = threading.Event()
        self._subscriptions = {}
        self._last_will = None

        self.client = mqtt.Client(client_id=client_id)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def set_last_will(self, topic, payload, qos=1, retain=True):
        """Set the broker Last Will before connect()."""
        self._last_will = (topic, payload, qos, retain)

    def connect(self, timeout=10):
        """Connect to the broker and start Paho's network loop."""
        if self._last_will is not None:
            topic, payload, qos, retain = self._last_will
            self.client.will_set(
                topic,
                json.dumps(payload).encode("utf-8"),
                qos=qos,
                retain=retain,
            )

        attempts = 3
        for attempt in range(attempts):
            try:
                self.client.connect(
                    self.broker,
                    self.port,
                    keepalive=self.keepalive,
                )
                break
            except OSError:
                if attempt == attempts - 1:
                    raise ConnectionError(
                        f"Unable to connect to MQTT broker "
                        f"{self.broker}:{self.port}"
                    )
                time.sleep(1)

        self.client.loop_start()

        if not self.connected.wait(timeout=timeout):
            self.client.loop_stop()
            raise ConnectionError(
                f"Unable to connect to MQTT broker {self.broker}:{self.port}"
            )
        return True

    def disconnect(self):
        """Disconnect cleanly and stop Paho's network loop."""
        if self.connected.is_set():
            self.client.disconnect()
        self.client.loop_stop()
        self.connected.clear()

    def subscribe(self, topic, callback):
        """Subscribe and retain the callback for reconnection and dispatch."""
        self._subscriptions[topic] = callback
        if self.connected.is_set():
            self.client.subscribe(topic, qos=1)

    def publish(self, topic, data, qos=1, retain=False):
        """Publish a dictionary as JSON or publish a string unchanged."""
        if not self.connected.is_set():
            return False

        payload = data if isinstance(data, str) else json.dumps(data)
        result = self.client.publish(topic, payload=payload, qos=qos, retain=retain)
        return result.rc == mqtt.MQTT_ERR_SUCCESS

    def _on_connect(self, client, userdata, flags, reason_code):
        """Restore subscriptions after a successful CONNACK."""
        if reason_code == 0:
            self.connected.set()
            for topic in self._subscriptions:
                client.subscribe(topic, qos=1)
        else:
            self.connected.clear()

    def _on_disconnect(self, client, userdata, reason_code):
        """Clear connection state after a broker disconnect."""
        self.connected.clear()

    def _on_message(self, client, userdata, message):
        """Dispatch the decoded payload to the topic callback."""
        payload = message.payload.decode("utf-8", errors="replace")
        callback = self._subscriptions.get(message.topic)
        if callback is not None:
            callback(message.topic, payload)


# Compatibility name used by the original Field Observer implementation.
MQTTClient = MqttClient
"""Shared MQTT client for the Field Observer and Remote Operator."""

import json
import threading
import time

import paho.mqtt.client as mqtt


class MqttClient:
    """MQTT wrapper used by RemoteObserver and FieldObserver."""

    def __init__(self, broker, port=1883, keepalive=60, client_id=None):
        self.broker = broker
        self.port = port
        self.keepalive = keepalive
        self.connected = threading.Event()
        self._subscriptions = {}
        self._last_will = None

        self.client = mqtt.Client(client_id=client_id)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def set_last_will(self, topic, payload, qos=1, retain=True):
        """Set the broker Last Will before connect()."""
        self._last_will = (topic, payload, qos, retain)

    def connect(self, timeout=10):
        """Connect to the broker and start Paho's network loop."""
        if self._last_will is not None:
            topic, payload, qos, retain = self._last_will
            self.client.will_set(
                topic,
                json.dumps(payload).encode("utf-8"),
                qos=qos,
                retain=retain,
            )

        attempts = 3
        for attempt in range(attempts):
            try:
                self.client.connect(
                    self.broker,
                    self.port,
                    keepalive=self.keepalive,
                )
                break
            except OSError:
                if attempt == attempts - 1:
                    raise ConnectionError(
                        f"Unable to connect to MQTT broker "
                        f"{self.broker}:{self.port}"
                    )
                time.sleep(1)

        self.client.loop_start()

        if not self.connected.wait(timeout=timeout):
            self.client.loop_stop()
            raise ConnectionError(
                f"Unable to connect to MQTT broker {self.broker}:{self.port}"
            )
        return True

    def disconnect(self):
        """Disconnect cleanly and stop Paho's network loop."""
        if self.connected.is_set():
            self.client.disconnect()
        self.client.loop_stop()
        self.connected.clear()

    def subscribe(self, topic, callback):
        """Subscribe and retain the callback for reconnection and dispatch."""
        self._subscriptions[topic] = callback
        if self.connected.is_set():
            self.client.subscribe(topic, qos=1)

    def publish(self, topic, data, qos=1, retain=False):
        """Publish a dictionary as JSON or publish a string unchanged."""
        if not self.connected.is_set():
            return False

        payload = data if isinstance(data, str) else json.dumps(data)
        result = self.client.publish(topic, payload=payload, qos=qos, retain=retain)
        return result.rc == mqtt.MQTT_ERR_SUCCESS

    def _on_connect(self, client, userdata, flags, reason_code):
        """Restore subscriptions after a successful CONNACK."""
        if reason_code == 0:
            self.connected.set()
            for topic in self._subscriptions:
                client.subscribe(topic, qos=1)
        else:
            self.connected.clear()

    def _on_disconnect(self, client, userdata, reason_code):
        """Clear connection state after a broker disconnect."""
        self.connected.clear()

    def _on_message(self, client, userdata, message):
        """Dispatch the decoded payload to the topic callback."""
        payload = message.payload.decode("utf-8", errors="replace")
        callback = self._subscriptions.get(message.topic)
        if callback is not None:
            callback(message.topic, payload)


# Compatibility name used by the original Field Observer implementation.
MQTTClient = MqttClient
