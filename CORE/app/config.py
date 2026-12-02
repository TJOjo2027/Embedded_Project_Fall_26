# Broker Settings
BROKER = "broker.emqx.io"
PORT = 1883
KEEPALIVE = 5

# Constant prefix for all topics, links the MQTT broker to this project and team
PREFIX = "Italian_Sando"

# Site Settings (Claude gave this)
WEB_HOST = "0.0.0.0"
WEB_PORT = 5000

# Robot Settings
ROBOT_IDS = (1, 2)
DEFAULT_ROBOT = 1
SPEED_MIN = 1
SPEED_MAX = 5
SPEED_DEFAULT = 3

# Timing Settings (Claude wrote site -> robot functionality for connection loss edge cases on the site)
HEARTBEAT_PERIOD = 0.5      # how often "operator online" is published
PAGE_TIMEOUT = 1.0          # stop robots if the web page goes quiet this long while a key is held
NO_SIGNAL_AFTER = 2.0       # show "no signal" if a camera sends nothing this long

# Topics Settings
TOPICS = {
    # Remote Operator -> Robot N
    # payload: command (described in key name settings below)
    # subsystem: drive, claw, buzzer
    # Remote Operator is PUBLISHING
    "command":"{prefix}/robot{robot}/cmd/{subsystem}",
    # Robot N -> Remote Operator
    # payload: raw JPEG bytes (not JSON)
    # Remote Operator is SUBSCRIBING
    "frame":"{prefix}/robot{robot}/video/frame",
    # Robot N -> Remote Operator
    # payload: robot status (optional)
    # Remote Operator is SUBSCRIBING
    "robot_status":"{prefix}/robot{robot}/status",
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
}

# From Claude (allows topics to be generated dynamically without changing topic structure)
def topic(name, **parts):
    """topic("command", robot=1, subsystem="drive") -> "Italian_Sando/robot1/cmd/drive" """
    return TOPICS[name].format(prefix=PREFIX, **parts)

# From Claude (Quality of Service for MQTT messages, 0 = at most once, 1 = at least once, 2 = exactly once)
QOS_COMMAND = 1             # commands, heartbeat, messages: delivery confirmed
QOS_FRAME = 0               # video: a lost frame doesn't matter

# Key Name Settings
KEY_ACTION = "action"
KEY_STATE = "state"
KEY_SPEED = "speed_level"       # 1-5, in every drive command
KEY_CLAW_OPEN = "claw_open"     # true = open, false = closed (with action "grip")
KEY_BUZZER_ON = "buzzer_on"     # true = sounding

DRIVE_ACTIONS = ("forward", "backward", "left", "right", "rotate_ccw", "rotate_cw",
                 "set_speed", "stop_all")
CLAW_ACTIONS = ("up", "down", "rotate_ccw", "rotate_cw", "grip", "stop_all")
BUZZER_ACTIONS = ("buzzer",)
STATES = ("start", "stop", "set")   # start = begin and keep going, stop = end it, set = apply once

# --- Observer message: Field Observer -> Remote Operator ---
KEY_SENDER = "sender"
KEY_TEXT = "text"
KEY_MSG_ID = "msg_id"

# --- Read receipt: Remote Operator -> Field Observer ---
KEY_RECEIVED = "received"       # always true; msg_id says which message

# --- Heartbeat: Remote Operator -> Robots, Field Observer ---
KEY_ONLINE = "online"           # true while running, false on shutdown / Last Will
KEY_SELECTED = "selected_robot" # 1, 2, or null in the Last Will

# --- Robot status (optional): Robot N -> Remote Operator ---
KEY_DETAIL = "detail"           # short text, plus KEY_ONLINE

# Last Will: the broker publishes this on "status" if the station disappears
LAST_WILL = {KEY_ONLINE: False, KEY_SELECTED: None}

# =============================================================================
# 7. Key map  (Remote Operator only — not part of the ICD)
#    browser key code: (subsystem, action, mode, value)
#      hold   -> start on press, stop on release
#      toggle -> flip on each press
#      speed  -> add value to the speed level
#      select -> switch to robot number `value`
#      stop   -> stop everything on both robots
# =============================================================================
KEYMAP = {
    "KeyW":       ("drive",  "forward",    "hold",   0),
    "KeyA":       ("drive",  "left",       "hold",   0),
    "KeyS":       ("drive",  "backward",   "hold",   0),
    "KeyD":       ("drive",  "right",      "hold",   0),
    "KeyQ":       ("drive",  "rotate_ccw", "hold",   0),
    "KeyE":       ("drive",  "rotate_cw",  "hold",   0),
    "Equal":      ("drive",  "set_speed",  "speed",  +1),   # + key
    "Minus":      ("drive",  "set_speed",  "speed",  -1),
    "ArrowUp":    ("claw",   "up",         "hold",   0),
    "ArrowDown":  ("claw",   "down",       "hold",   0),
    "ArrowLeft":  ("claw",   "rotate_ccw", "hold",   0),
    "ArrowRight": ("claw",   "rotate_cw",  "hold",   0),
    "Space":      ("claw",   "grip",       "toggle", 0),
    "Enter":      ("buzzer", "buzzer",     "toggle", 0),
    "Digit1":     (None,     "select",     "select", 1),
    "Digit2":     (None,     "select",     "select", 2),
    "Escape":     (None,     "stop_all",   "stop",   0),
}