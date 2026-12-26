"""Constants for IR Mate."""

from homeassistant.const import Platform

DOMAIN = "ir_mate"

PLATFORMS = [
    Platform.BUTTON,
    Platform.COVER,
    Platform.EVENT,
    Platform.FAN,
    Platform.LIGHT,
    Platform.MEDIA_PLAYER,
    Platform.SWITCH,
]

EVENT_RECEIVED = "esphome.ir_received"
EVENT_COMMAND = "ir_mate_command_received"

CONF_ACTION = "action"
CONF_CODE = "code"
CONF_REPEAT = "repeat"
CONF_STATE_ENTITY = "state_entity"
CONF_STEPS = "steps"

SUBENTRY_COMMAND = "command"

# Roles a command can have, per kind of device.
ROLES: dict[str, tuple[str, ...]] = {
    "light": ("on", "off", "toggle", "brightness_up", "brightness_down"),
    "switch": ("on", "off", "toggle"),
    "fan": (
        "on",
        "off",
        "toggle",
        "speed_1",
        "speed_2",
        "speed_3",
        "speed_4",
        "speed_up",
        "speed_down",
        "oscillate",
    ),
    "cover": ("open", "close", "stop"),
    "media_player": (
        "on",
        "off",
        "toggle",
        "volume_up",
        "volume_down",
        "mute",
        "play",
        "pause",
        "play_pause",
        "next",
        "previous",
    ),
}

# Roles that take any number of commands.
LIST_ROLES: dict[str, str] = {"light": "effects", "media_player": "sources"}

NEEDS_POWER = ("light", "switch", "fan")
HAS_STATE_ENTITY = ("light", "switch", "fan", "media_player")
HAS_STEPS = {"light": 10, "fan": 3}

LEARN_TIMEOUT = 30
