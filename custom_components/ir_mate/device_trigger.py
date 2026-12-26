"""Device triggers: "command X was pressed on the remote"."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components.device_automation import DEVICE_TRIGGER_BASE_SCHEMA
from homeassistant.components.homeassistant.triggers import event as event_trigger
from homeassistant.const import CONF_DEVICE_ID, CONF_DOMAIN, CONF_PLATFORM, CONF_TYPE
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.trigger import TriggerActionType, TriggerInfo
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, EVENT_COMMAND, SUBENTRY_COMMAND

CONF_SUBTYPE = "subtype"
CONF_COMMAND_ID = "command_id"

TRIGGER_SCHEMA = DEVICE_TRIGGER_BASE_SCHEMA.extend(
    {
        vol.Required(CONF_TYPE): "pressed",
        vol.Required(CONF_SUBTYPE): cv.string,
        vol.Required(CONF_COMMAND_ID): cv.string,
    }
)


async def async_get_triggers(
    hass: HomeAssistant, device_id: str
) -> list[dict[str, str]]:
    """One trigger per learned command, on the IR Mate's own device."""
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        return []
    return [
        {
            CONF_PLATFORM: "device",
            CONF_DOMAIN: DOMAIN,
            CONF_DEVICE_ID: device_id,
            CONF_TYPE: "pressed",
            CONF_SUBTYPE: subentry.title,
            CONF_COMMAND_ID: subentry.subentry_id,
        }
        for entry in hass.config_entries.async_entries(DOMAIN)
        if (DOMAIN, entry.entry_id) in device.identifiers
        for subentry in entry.subentries.values()
        if subentry.subentry_type == SUBENTRY_COMMAND
    ]


async def async_attach_trigger(
    hass: HomeAssistant,
    config: ConfigType,
    action: TriggerActionType,
    trigger_info: TriggerInfo,
) -> CALLBACK_TYPE:
    """Listen for the event of this command."""
    event_config = event_trigger.TRIGGER_SCHEMA(
        {
            event_trigger.CONF_PLATFORM: "event",
            event_trigger.CONF_EVENT_TYPE: EVENT_COMMAND,
            event_trigger.CONF_EVENT_DATA: {CONF_COMMAND_ID: config[CONF_COMMAND_ID]},
        }
    )
    return await event_trigger.async_attach_trigger(
        hass, event_config, action, trigger_info, platform_type="device"
    )
