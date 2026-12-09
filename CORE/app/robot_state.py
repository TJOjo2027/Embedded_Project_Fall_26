from dataclasses import dataclass, field

import config


@dataclass
class RobotState:
    speed: int = config.SPEED_DEFAULT
    claw_open: bool = False
    buzzer_on: bool = False
    held_keys: set[str] = field(default_factory=set)
    held_keys: set[str] = field(default_factory=set)
