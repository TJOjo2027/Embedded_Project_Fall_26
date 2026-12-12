from enum import Enum

# Broker Settings
BROKER = "broker.emqx.io"
PORT = 1883
KEEPALIVE = 5

# Constant prefix for all topics, links the MQTT broker to this project and team
PREFIX = "Italian_Sando"

# Site Settings (Claude gave this)
WEB_HOST = "0.0.0.0"
WEB_PORT = 8000

# Robot Settings
class RobotId(str, Enum):
    BRONNY = "BRONNY"
    LEBRON = "LEBRON"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in ("1", "robot1", "robot_1", "bronny"):
                return cls.BRONNY
            if normalized in ("2", "robot2", "robot_2", "lebron"):
                return cls.LEBRON
        if value == 1:
            return cls.BRONNY
        if value == 2:
            return cls.LEBRON
        return None

    def __str__(self):
        return self.value


ROBOT_IDS = (1, 2)
DEFAULT_ROBOT = 1
SPEED_MIN = 10
SPEED_MAX = 100
SPEED_DEFAULT = 50

# Timing Settings (Claude wrote site -> robot functionality for connection loss edge cases on the site)
HEARTBEAT_PERIOD = 0.5      # how often "operator online" is published
PAGE_TIMEOUT = 1.0          # stop robots if the web page goes quiet this long while a key is held

# Topics Settings
TOPICS = {
    # Remote Operator -> Robot N
    # payload: command (described in key name settings below)
    # subsystem: drive, claw, buzzer
    # Remote Operator is PUBLISHING
    "command":"{prefix}/robot{robot}/cmd/{subsystem}",
    # Field Observer -> Remote Operator
    # payload: observer message
    # Remote Operator is SUBSCRIBING
    "observer":"{prefix}/observer/message",
    # Remote Operator -> Field Observer
    # payload: read receipt
    # Remote Operator is PUBLISHING
    "ack":"{prefix}/operator/ack",
    # Remote Operator -> Robots, Field Obs.
    # payload: heartbeat (retained + Last Will)
    # Remote Operator is PUBLISHING
    "status":"{prefix}/operator/status",
    # Remote Operator -> anyone watching
    # payload: key state (optional, debugging)
    # Remote Operator is PUBLISHING
    "keys":"{prefix}/operator/keys",

    "camera":"{prefix}/robot{robot}/camera/url"

}

# From Claude (allows topics to be generated dynamically without changing topic structure)
def topic(name, **parts):
    """topic("command", robot=1, subsystem="drive") -> "Italian_Sando/robot1/cmd/drive" """
    return TOPICS[name].format(prefix=PREFIX, **parts)

# From Claude (Quality of Service for MQTT messages, 0 = at most once, 1 = at least once, 2 = exactly once)
QOS_COMMAND = 1             # commands, heartbeat, messages: delivery confirmed

# Key Name Settings
KEY_ACTION = "action"
KEY_STATE = "state"
KEY_SPEED = "speed_level"       # 10-100 percent, in every drive command
KEY_CLAW_OPEN = "claw_open"     # true = open, false = closed (with action "claw_toggle")
KEY_BUZZER_ON = "buzzer_on"     # true = sounding

DRIVE_ACTIONS = ("forward", "backward", "left", "right", "rotate_ccw", "rotate_cw",
                 "set_speed", "stop_all")
CLAW_ACTIONS = ("up", "down", "rotate_ccw", "rotate_cw", "claw_toggle", "stop_all")
BUZZER_ACTIONS = ("buzzer",)
STATES = ("start", "stop", "set")   # start = begin and keep going, stop = end it, set = apply once

# Field Observer -> Remote Operator Message Settings (Might change name, talk to Nick about them)
KEY_SENDER = "sender"
KEY_TEXT = "text"
KEY_MSG_ID = "msg_id"

# Read Receipt Setting
KEY_RECEIVED = "received"       # always true; msg_id says which message

# Heartbeat Settings
KEY_ONLINE = "online"           # true while running, false on shutdown / Last Will
KEY_SELECTED = "selected_robot" # 1, 2, or null in the Last Will

# Claude added this
# Last Will: registered with the broker when the station connects. If the station
# dies without disconnecting cleanly (crash, Wi-Fi drop, power loss), the broker
# publishes this on "status" about 1.5 x KEEPALIVE seconds later, so the robots
# and Field Observer know the operator is gone.
LAST_WILL = {KEY_ONLINE: False, KEY_SELECTED: None}

# Keymap Settings
# browser key code: (subsystem, action, mode, value)
# modes: hold = start on press / stop on release, toggle = flip on press,
# speed = add value to speed, select = switch to robot `value`, stop = stop everything
KEYMAP = {
    "KeyW":       ("drive",  "forward",    "hold",   0),
    "KeyA":       ("drive",  "left",       "hold",   0),
    "KeyS":       ("drive",  "backward",   "hold",   0),
    "KeyD":       ("drive",  "right",      "hold",   0),
    "KeyQ":       ("drive",  "rotate_ccw", "hold",   0),
    "KeyE":       ("drive",  "rotate_cw",  "hold",   0),
    "Equal":      ("drive",  "set_speed",  "speed",  +10),   # + key
    "Minus":      ("drive",  "set_speed",  "speed",  -10),
    "ArrowUp":    ("claw",   "up",         "hold",   0),
    "ArrowDown":  ("claw",   "down",       "hold",   0),
    "ArrowLeft":  ("claw",   "rotate_ccw", "hold",   0),
    "ArrowRight": ("claw",   "rotate_cw",  "hold",   0),
    "Space":      ("claw",   "claw_toggle","toggle", 0),
    "Enter":      ("buzzer", "buzzer",     "toggle", 0),
    "Digit1":     (None,     "select",     "select", 1),
    "Digit2":     (None,     "select",     "select", 2),
    "Escape":     (None,     "stop_all",   "stop",   0),
}

# Robot camera stream URLs (direct HTTP MJPEG streams)
CAMERA_URLS = {
    1: "http://192.168.6.168:5000/video_feed",
    2: "http://192.168.6.157:5000/video_feed",
}
