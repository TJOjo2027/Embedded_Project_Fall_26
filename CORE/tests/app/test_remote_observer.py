import sys
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))

import config
from remote_observer import RemoteObserver
import remote_observer


class FakeMqtt:
    def __init__(self):
        self.subscriptions = {}
        self.publishes = []

    def subscribe(self, topic, callback):
        self.subscriptions[topic] = callback
        print(f"[MQTT] Subscribed to {topic}")

    def publish(self, topic, data, qos=0, retain=False):
        self.publishes.append((topic, data, qos, retain))
        print(f"[MQTT] Published to {topic}: {data} | QoS={qos} | retain={retain}")


class RemoteObserverCommandTests(unittest.TestCase):
    def setUp(self):
        print("\n--- New RemoteObserver test ---")
        self.mqtt = FakeMqtt()
        self.observer = RemoteObserver(self.mqtt)

    def tearDown(self):
        print("[STATE]", self.observer.get_state())

    def test_hold_key_starts_once_and_stops_on_release(self):
        print("[KEY] KeyW keydown")
        self.observer.handle_key("KeyW", "keydown")
        print("[KEY] KeyW keydown repeated")
        self.observer.handle_key("KeyW", "keydown")
        print("[KEY] KeyW keyup")
        self.observer.handle_key("KeyW", "keyup")

        self.assertEqual(self.mqtt.publishes, [
            (
                "Italian_Sando/robot1/cmd/drive",
                {config.KEY_ACTION: "forward", config.KEY_STATE: "start", config.KEY_SPEED: 3},
                config.QOS_COMMAND,
                False,
            ),
            (
                "Italian_Sando/robot1/cmd/drive",
                {config.KEY_ACTION: "forward", config.KEY_STATE: "stop", config.KEY_SPEED: 3},
                config.QOS_COMMAND,
                False,
            ),
        ])

    def test_speed_clamps_and_is_included_in_drive_command(self):
        for press_number in range(1, 6):
            print(f"[KEY] Equal keydown ({press_number}/5)")
            self.observer.handle_key("Equal", "keydown")

        print("[KEY] Minus keydown")
        self.observer.handle_key("Minus", "keydown")
        state = self.observer.get_state()
        print(f"[STATE] Robot 1 speed = {state['robots']['1']['speed']}")

        self.assertEqual(state["robots"]["1"]["speed"], 4)
        self.assertEqual(
            self.mqtt.publishes[-1][1][config.KEY_SPEED],
            4,
        )

    def test_claw_toggle_uses_absolute_state(self):
        print("[KEY] Space keydown")
        self.observer.handle_key("Space", "keydown")

        self.assertEqual(self.mqtt.publishes[-1], (
            "Italian_Sando/robot1/cmd/claw",
            {
                config.KEY_ACTION: "claw_toggle",
                config.KEY_STATE: "set",
                config.KEY_CLAW_OPEN: True,
            },
            config.QOS_COMMAND,
            False,
        ))

    def test_robot_switch_stops_old_robot_first(self):
        print("[KEY] KeyW keydown")
        self.observer.handle_key("KeyW", "keydown")
        print("[KEY] Digit2 keydown")
        self.observer.handle_key("Digit2", "keydown")

        topics = [publish[0] for publish in self.mqtt.publishes]
        self.assertEqual(topics[-3], "Italian_Sando/robot1/cmd/drive")
        self.assertEqual(topics[-2], "Italian_Sando/robot1/cmd/drive")
        self.assertEqual(topics[-1], "Italian_Sando/robot1/cmd/claw")
        self.assertEqual(self.observer.get_state()["selected_robot"], 2)

    def test_page_watchdog_stops_robot_with_held_key(self):
        print("[SAFETY] Hold KeyW, then expire the page timeout")
        self.observer.handle_key("KeyW", "keydown")
        self.observer._last_page_seen -= config.PAGE_TIMEOUT + 0.1
        self.observer._check_page_watchdog()

        held_keys = self.observer.get_state()["robots"]["1"]["held_keys"]
        self.assertEqual(held_keys, [])
        self.assertEqual(self.mqtt.publishes[-2][1][config.KEY_ACTION], "stop_all")
        self.assertEqual(self.mqtt.publishes[-1][1][config.KEY_ACTION], "stop_all")

    def test_shutdown_stops_both_and_publishes_offline_status(self):
        print("[SAFETY] Shutdown")
        self.observer.shutdown()

        status_publish = self.mqtt.publishes[-1]
        self.assertEqual(status_publish[0], config.topic("status"))
        self.assertEqual(status_publish[1], {
            config.KEY_ONLINE: False,
            config.KEY_SELECTED: None,
        })
        self.assertEqual(status_publish[2], config.QOS_COMMAND)
        self.assertTrue(status_publish[3])

    def test_heartbeat_start_publishes_retained_online_status(self):
        print("[SAFETY] Start heartbeat, then shut down")
        self.observer.start()

        import time
        time.sleep(config.HEARTBEAT_PERIOD + 0.05)

        heartbeat_publish = self.mqtt.publishes[-1]
        self.assertEqual(heartbeat_publish[0], config.topic("status"))
        self.assertEqual(heartbeat_publish[1], {
            config.KEY_ONLINE: True,
            config.KEY_SELECTED: 1,
        })
        self.assertEqual(heartbeat_publish[2], config.QOS_COMMAND)
        self.assertTrue(heartbeat_publish[3])

        self.observer.shutdown()

    def test_observer_message_and_read_receipt(self):
        print("[MESSAGE] Send a valid Field Observer message")
        payload = '{"sender":"Field Observer","text":"Inspect the blue core","msg_id":7}'
        self.observer.on_observer_message(config.topic("observer"), payload)

        state = self.observer.get_state()
        self.assertEqual(len(state["messages"]), 1)
        self.assertEqual(state["messages"][0][config.KEY_TEXT], "Inspect the blue core")
        self.assertEqual(self.mqtt.publishes[-1][0], config.topic("ack"))
        self.assertEqual(self.mqtt.publishes[-1][1], {
            config.KEY_MSG_ID: 7,
            config.KEY_RECEIVED: True,
        })

    def test_claw_rotation_estimate_tracks_left_and_right_hold(self):
        self.observer.handle_key("ArrowRight", "keydown")
        self.observer._claw_rotation_last_update[1] = 10.0

        with patch.object(remote_observer.time, "monotonic", return_value=12.0):
            self.observer._update_claw_rotation(1)

        state = self.observer.get_state()
        self.assertEqual(state["robots"]["1"]["claw_rotation_angle"], 90.0)

        self.observer.handle_key("ArrowRight", "keyup")
        self.observer.handle_key("ArrowLeft", "keydown")
        self.observer._claw_rotation_last_update[1] = 20.0

        with patch.object(remote_observer.time, "monotonic", return_value=22.0):
            self.observer._update_claw_rotation(1)

        state = self.observer.get_state()
        self.assertEqual(state["robots"]["1"]["claw_rotation_angle"], 0.0)


if __name__ == "__main__":
    unittest.main()
