"""Key presses of the original remote as an event entity.

The automation editor offers this under "by target", unlike device triggers.
"""

from __future__ import annotations

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .hub import IrMateConfigEntry, IrMateHub, signal_received


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IrMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    if entry.runtime_data.commands:
        async_add_entities([IrMateKeyEvent(entry.runtime_data)])


class IrMateKeyEvent(EventEntity):
    """Fires when a learned command is received."""

    _attr_has_entity_name = True
    _attr_translation_key = "key_press"
    _attr_device_class = EventDeviceClass.BUTTON

    def __init__(self, hub: IrMateHub) -> None:
        self._hub = hub
        self._attr_unique_id = f"{hub.entry.entry_id}_key_press"
        self._attr_event_types = [command.name for command in hub.commands.values()]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, hub.entry.entry_id)}
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                signal_received(self._hub.entry.entry_id),
                self._async_received,
            )
        )

    @callback
    def _async_received(self, command_ids: list[str]) -> None:
        for command_id in command_ids:
            self._trigger_event(self._hub.commands[command_id].name)
            self.async_write_ha_state()
