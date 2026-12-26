"""Covers and screens controlled by IR."""

from __future__ import annotations

from homeassistant.components.cover import CoverEntity, CoverEntityFeature
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import IrMateDeviceEntity, async_add_devices
from .hub import IrMateConfigEntry, IrMateHub


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IrMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_devices(entry, async_add_entities, "cover", IrMateCover)


class IrMateCover(IrMateDeviceEntity, CoverEntity):
    """A cover. Its position is not known."""

    def __init__(self, hub: IrMateHub, subentry: ConfigSubentry) -> None:
        super().__init__(hub, subentry)
        self._attr_is_closed = None
        features = CoverEntityFeature(0)
        if self.has("open"):
            features |= CoverEntityFeature.OPEN
        if self.has("close"):
            features |= CoverEntityFeature.CLOSE
        if self.has("stop"):
            features |= CoverEntityFeature.STOP
        self._attr_supported_features = features

    def restore(self, state: str, attributes) -> None:
        if state in ("open", "closed"):
            self._attr_is_closed = state == "closed"

    async def async_open_cover(self, **kwargs) -> None:
        await self.send("open")
        self._attr_is_closed = False
        self.async_write_ha_state()

    async def async_close_cover(self, **kwargs) -> None:
        await self.send("close")
        self._attr_is_closed = True
        self.async_write_ha_state()

    async def async_stop_cover(self, **kwargs) -> None:
        await self.send("stop")

    def follow(self, roles: list[str], command_ids: list[str]) -> None:
        if "open" in roles:
            self._attr_is_closed = False
        elif "close" in roles:
            self._attr_is_closed = True
