"""Buttons for learned commands and for correcting toggled devices."""

from __future__ import annotations

import asyncio

import voluptuous as vol

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import CONF_NAME, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_platform
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_STATE_ENTITY, DOMAIN, NEEDS_POWER
from .hub import IrMateConfigEntry, IrMateHub, flip_requested


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IrMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    hub = entry.runtime_data
    entity_platform.async_get_current_platform().async_register_entity_service(
        "send_command",
        {
            vol.Optional("count", default=1): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=100)
            ),
            vol.Optional("delay", default=0.3): vol.All(
                cv.positive_float, vol.Range(max=10)
            ),
        },
        "async_send_command",
    )
    for command_id in hub.commands:
        async_add_entities(
            [IrMateButton(hub, command_id)], config_subentry_id=command_id
        )
    # Only a toggle key can get out of step: offer to correct the shown state.
    for subentry in entry.subentries.values():
        data = subentry.data
        if (
            subentry.subentry_type in (*NEEDS_POWER, "media_player")
            and data.get("toggle") in hub.commands
            and not (data.get("on") and data.get("off"))
            and not data.get(CONF_STATE_ENTITY)
        ):
            async_add_entities(
                [IrMateFlipButton(subentry)],
                config_subentry_id=subentry.subentry_id,
            )


class IrMateFlipButton(ButtonEntity):
    """Turns the assumed on/off state around without sending anything."""

    _attr_has_entity_name = True
    _attr_translation_key = "flip_state"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:swap-horizontal"

    def __init__(self, subentry: ConfigSubentry) -> None:
        self._subentry_id = subentry.subentry_id
        self._attr_unique_id = f"{subentry.subentry_id}_flip"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry.subentry_id)},
            name=subentry.data[CONF_NAME],
            manufacturer="IR Mate",
        )

    async def async_press(self) -> None:
        async_dispatcher_send(self.hass, flip_requested(self._subentry_id))

    async def async_send_command(self, count: int, delay: float) -> None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="not_a_command"
        )


class IrMateButton(ButtonEntity):
    """Sends a learned command."""

    _attr_icon = "mdi:remote"

    def __init__(self, hub: IrMateHub, command_id: str) -> None:
        self._hub = hub
        self._command_id = command_id
        self._attr_unique_id = command_id
        self._attr_name = hub.commands[command_id].name

    async def async_press(self) -> None:
        await self._hub.async_send(self._command_id)

    async def async_send_command(self, count: int, delay: float) -> None:
        """Send the command several times, like pressing the key repeatedly."""
        for number in range(count):
            if number:
                await asyncio.sleep(delay)
            await self._hub.async_send(self._command_id)
