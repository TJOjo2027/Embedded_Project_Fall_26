import json
import threading
import time

import config
from robot_state import RobotState


class RemoteObserver:
    def __init__(self, mqtt):
        self._mqtt = mqtt
        self._robots = {robot_id: RobotState() for robot_id in config.ROBOT_IDS}
        self._selected_robot = config.DEFAULT_ROBOT
        self._messages = []
        self._last_page_seen = time.monotonic()
        self._running = False
        self._lock = threading.RLock()

        self._mqtt.subscribe(config.topic("observer"), self.on_observer_message)

    def handle_key(self, code, event):
        with self._lock:
            self._last_page_seen = time.monotonic()

            entry = config.KEYMAP.get(code)
            if entry is None:
                return

            subsystem, action, mode, value = entry

            if mode == "hold":
                robot = self._robots[self._selected_robot]
                if event == "keydown":
                    if code not in robot.held_keys:
                        robot.held_keys.add(code)
                        self.send_command(subsystem, action, "start")
                elif event == "keyup":
                    if code in robot.held_keys:
                        robot.held_keys.remove(code)
                        self.send_command(subsystem, action, "stop")

            elif mode == "toggle" and event == "keydown":
                robot = self._robots[self._selected_robot]
                if subsystem == "claw":
                    robot.claw_open = not robot.claw_open
                    self.send_command(subsystem, action, "set", {
                        config.KEY_CLAW_OPEN: robot.claw_open
                    })
                elif subsystem == "buzzer":
                    robot.buzzer_on = not robot.buzzer_on
                    self.send_command(subsystem, action, "set", {
                        config.KEY_BUZZER_ON: robot.buzzer_on
                    })

            elif mode == "speed" and event == "keydown":
                robot = self._robots[self._selected_robot]
                robot.speed = max(
                    config.SPEED_MIN,
                    min(config.SPEED_MAX, robot.speed + value)
                )
                self.send_command(subsystem, action, "set")

            elif mode == "select" and event == "keydown":
                self.select_robot(value)

            elif mode == "stop" and event == "keydown":
                for robot_id in config.ROBOT_IDS:
                    self.stop_all(robot_id)

    def send_command(self, subsystem, action, state, extra=None, robot_id=None):
        with self._lock:
            if robot_id is None:
                robot_id = self._selected_robot

            if robot_id not in self._robots:
                return

            payload = {
                config.KEY_ACTION: action,
                config.KEY_STATE: state,
            }

            if extra:
                payload.update(extra)

            if subsystem == "drive":
                payload[config.KEY_SPEED] = self._robots[robot_id].speed

            topic = config.topic("command", robot=robot_id, subsystem=subsystem)
            self._mqtt.publish(topic, payload, qos=config.QOS_COMMAND)

    def select_robot(self, robot_id):
        with self._lock:
            if robot_id not in self._robots:
                return
            if robot_id == self._selected_robot:
                return

            old_robot = self._selected_robot
            self.stop_all(old_robot)
            self._selected_robot = robot_id

    def stop_all(self, robot_id):
        with self._lock:
            if robot_id not in self._robots:
                return

            stop_action = config.KEYMAP["Escape"][1]
            self.send_command("drive", stop_action, "stop", robot_id=robot_id)
            self.send_command("claw", stop_action, "stop", robot_id=robot_id)

            self._robots[robot_id].held_keys.clear()

    def get_state(self):
        with self._lock:
            self._last_page_seen = time.monotonic()

            robots = {}
            for robot_id, robot in self._robots.items():
                robots[str(robot_id)] = {
                    "speed": robot.speed,
                    "claw_open": robot.claw_open,
                    "buzzer_on": robot.buzzer_on,
                    "held_keys": sorted(robot.held_keys),
                }

            return {
                "selected_robot": self._selected_robot,
                "robots": robots,
                "messages": list(self._messages),
            }

    def on_observer_message(self, topic, payload):
        with self._lock:
            try:
                data = json.loads(payload)
            except (ValueError, TypeError):
                return

            if not isinstance(data, dict):
                return

            text = data.get(config.KEY_TEXT)
            if text is None:
                return

            msg_id = data.get(config.KEY_MSG_ID)
            message = {
                "msg_id": msg_id,
                "sender": data.get(config.KEY_SENDER, ""),
                "text": text,
                "time": time.strftime("%H:%M:%S"),
            }
            self._messages.append(message)

            # Temporary terminal integration output; the web UI also displays
            # the same message through get_state().
            print(
                f"[FIELD OBSERVER] {message['sender']} | "
                f"msg_id={message['msg_id']} | {message['text']}",
                flush=True,
            )

            if len(self._messages) > 50:
                del self._messages[:-50]

            if msg_id is not None:
                receipt = {
                    config.KEY_MSG_ID: msg_id,
                    config.KEY_RECEIVED: True,
                }
                self._mqtt.publish(
                    config.topic("ack"),
                    receipt,
                    qos=config.QOS_COMMAND,
                )

    def start(self):
        with self._lock:
            if self._running:
                return
            self._running = True

        heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            name="remote-observer-heartbeat",
            daemon=True,
        )
        heartbeat_thread.start()

    def shutdown(self):
        with self._lock:
            self._running = False

            for robot_id in config.ROBOT_IDS:
                self.stop_all(robot_id)

            offline_status = {
                config.KEY_ONLINE: False,
                config.KEY_SELECTED: None,
            }
            self._mqtt.publish(
                config.topic("status"),
                offline_status,
                qos=config.QOS_COMMAND,
                retain=True,
            )

    def _heartbeat_loop(self):
        while True:
            with self._lock:
                if not self._running:
                    return

                heartbeat = {
                    config.KEY_ONLINE: True,
                    config.KEY_SELECTED: self._selected_robot,
                }
                self._mqtt.publish(
                    config.topic("status"),
                    heartbeat,
                    qos=config.QOS_COMMAND,
                    retain=True,
                )

                self._check_page_watchdog()

            time.sleep(config.HEARTBEAT_PERIOD)

    def _check_page_watchdog(self):
        with self._lock:
            elapsed = time.monotonic() - self._last_page_seen
            if elapsed <= config.PAGE_TIMEOUT:
                return

            for robot_id, robot in self._robots.items():
                if robot.held_keys:
import json
import threading
import time

import config
from robot_state import RobotState


class RemoteObserver:
    def __init__(self, mqtt):
        self._mqtt = mqtt
        self._robots = {robot_id: RobotState() for robot_id in config.ROBOT_IDS}
        self._selected_robot = config.DEFAULT_ROBOT
        self._messages = []
        self._last_page_seen = time.monotonic()
        self._running = False
        self._lock = threading.RLock()

        self._mqtt.subscribe(config.topic("observer"), self.on_observer_message)

    def handle_key(self, code, event):
        with self._lock:
            self._last_page_seen = time.monotonic()

            entry = config.KEYMAP.get(code)
            if entry is None:
                return

            subsystem, action, mode, value = entry

            if mode == "hold":
                robot = self._robots[self._selected_robot]
                if event == "keydown":
                    if code not in robot.held_keys:
                        robot.held_keys.add(code)
                        self.send_command(subsystem, action, "start")
                elif event == "keyup":
                    if code in robot.held_keys:
                        robot.held_keys.remove(code)
                        self.send_command(subsystem, action, "stop")

            elif mode == "toggle" and event == "keydown":
                robot = self._robots[self._selected_robot]
                if subsystem == "claw":
                    robot.claw_open = not robot.claw_open
                    self.send_command(subsystem, action, "set", {
                        config.KEY_CLAW_OPEN: robot.claw_open
                    })
                elif subsystem == "buzzer":
                    robot.buzzer_on = not robot.buzzer_on
                    self.send_command(subsystem, action, "set", {
                        config.KEY_BUZZER_ON: robot.buzzer_on
                    })

            elif mode == "speed" and event == "keydown":
                robot = self._robots[self._selected_robot]
                robot.speed = max(
                    config.SPEED_MIN,
                    min(config.SPEED_MAX, robot.speed + value)
                )
                self.send_command(subsystem, action, "set")

            elif mode == "select" and event == "keydown":
                self.select_robot(value)

            elif mode == "stop" and event == "keydown":
                for robot_id in config.ROBOT_IDS:
                    self.stop_all(robot_id)

    def send_command(self, subsystem, action, state, extra=None, robot_id=None):
        with self._lock:
            if robot_id is None:
                robot_id = self._selected_robot

            if robot_id not in self._robots:
                return

            payload = {
                config.KEY_ACTION: action,
                config.KEY_STATE: state,
            }

            if extra:
                payload.update(extra)

            if subsystem == "drive":
                payload[config.KEY_SPEED] = self._robots[robot_id].speed

            topic = config.topic("command", robot=robot_id, subsystem=subsystem)
            self._mqtt.publish(topic, payload, qos=config.QOS_COMMAND)

    def select_robot(self, robot_id):
        with self._lock:
            if robot_id not in self._robots:
                return
            if robot_id == self._selected_robot:
                return

            old_robot = self._selected_robot
            self.stop_all(old_robot)
            self._selected_robot = robot_id

    def stop_all(self, robot_id):
        with self._lock:
            if robot_id not in self._robots:
                return

            stop_action = config.KEYMAP["Escape"][1]
            self.send_command("drive", stop_action, "stop", robot_id=robot_id)
            self.send_command("claw", stop_action, "stop", robot_id=robot_id)

            self._robots[robot_id].held_keys.clear()

    def get_state(self):
        with self._lock:
            self._last_page_seen = time.monotonic()

            robots = {}
            for robot_id, robot in self._robots.items():
                robots[str(robot_id)] = {
                    "speed": robot.speed,
                    "claw_open": robot.claw_open,
                    "buzzer_on": robot.buzzer_on,
                    "held_keys": sorted(robot.held_keys),
                }

            return {
                "selected_robot": self._selected_robot,
                "robots": robots,
                "messages": list(self._messages),
            }

    def on_observer_message(self, topic, payload):
        with self._lock:
            try:
                data = json.loads(payload)
            except (ValueError, TypeError):
                return

            if not isinstance(data, dict):
                return

            text = data.get(config.KEY_TEXT)
            if text is None:
                return

            msg_id = data.get(config.KEY_MSG_ID)
            message = {
                "msg_id": msg_id,
                "sender": data.get(config.KEY_SENDER, ""),
                "text": text,
                "time": time.strftime("%H:%M:%S"),
            }
            self._messages.append(message)

            # Temporary terminal integration output; the web UI also displays
            # the same message through get_state().
            print(
                f"[FIELD OBSERVER] {message['sender']} | "
                f"msg_id={message['msg_id']} | {message['text']}",
                flush=True,
            )

            if len(self._messages) > 50:
                del self._messages[:-50]

            if msg_id is not None:
                receipt = {
                    config.KEY_MSG_ID: msg_id,
                    config.KEY_RECEIVED: True,
                }
                self._mqtt.publish(
                    config.topic("ack"),
                    receipt,
                    qos=config.QOS_COMMAND,
                )

    def start(self):
        with self._lock:
            if self._running:
                return
            self._running = True

        heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            name="remote-observer-heartbeat",
            daemon=True,
        )
        heartbeat_thread.start()

    def shutdown(self):
        with self._lock:
            self._running = False

            for robot_id in config.ROBOT_IDS:
                self.stop_all(robot_id)

            offline_status = {
                config.KEY_ONLINE: False,
                config.KEY_SELECTED: None,
            }
            self._mqtt.publish(
                config.topic("status"),
                offline_status,
                qos=config.QOS_COMMAND,
                retain=True,
            )

    def _heartbeat_loop(self):
        while True:
            with self._lock:
                if not self._running:
                    return

                heartbeat = {
                    config.KEY_ONLINE: True,
                    config.KEY_SELECTED: self._selected_robot,
                }
                self._mqtt.publish(
                    config.topic("status"),
                    heartbeat,
                    qos=config.QOS_COMMAND,
                    retain=True,
                )

                self._check_page_watchdog()

            time.sleep(config.HEARTBEAT_PERIOD)

    def _check_page_watchdog(self):
        with self._lock:
            elapsed = time.monotonic() - self._last_page_seen
            if elapsed <= config.PAGE_TIMEOUT:
                return

            for robot_id, robot in self._robots.items():
                if robot.held_keys:
                    self.stop_all(robot_id)