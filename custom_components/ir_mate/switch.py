"""Switches controlled by IR."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import IrMateDeviceEntity, async_add_devices
from .hub import IrMateConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IrMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_devices(entry, async_add_entities, "switch", IrMateSwitch)


class IrMateSwitch(IrMateDeviceEntity, SwitchEntity):
    """A switch."""

    @property
    def is_on(self) -> bool:
        return self._is_on

    async def async_turn_on(self, **kwargs) -> None:
        await self.set_power(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.set_power(False)
