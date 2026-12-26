"""Lights controlled by IR."""

from __future__ import annotations

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_STEPS
from .entity import IrMateDeviceEntity, async_add_devices
from .hub import IrMateConfigEntry, IrMateHub


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IrMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_devices(entry, async_add_entities, "light", IrMateLight)


class IrMateLight(IrMateDeviceEntity, LightEntity):
    """A light. Brightness is counted in presses of the up and down keys."""

    def __init__(self, hub: IrMateHub, subentry: ConfigSubentry) -> None:
        super().__init__(hub, subentry)
        self._steps = int(self.config.get(CONF_STEPS, 10))
        self._level = self._steps
        dimmable = self.has("brightness_up") and self.has("brightness_down")
        self._attr_color_mode = ColorMode.BRIGHTNESS if dimmable else ColorMode.ONOFF
        self._attr_supported_color_modes = {self._attr_color_mode}
        self._effects = self.commands_of("effects")
        if self._effects:
            self._attr_supported_features = LightEntityFeature.EFFECT
            self._attr_effect_list = list(self._effects)
            self._attr_effect = None

    @property
    def is_on(self) -> bool:
        return self._is_on

    @property
    def brightness(self) -> int | None:
        if self._attr_color_mode != ColorMode.BRIGHTNESS:
            return None
        return round(self._level * 255 / self._steps)

    def restore(self, state: str, attributes) -> None:
        super().restore(state, attributes)
        if brightness := attributes.get(ATTR_BRIGHTNESS):
            self._level = self._to_level(brightness)

    def _to_level(self, brightness: int) -> int:
        return max(1, min(self._steps, round(brightness * self._steps / 255)))

    async def async_turn_on(self, **kwargs) -> None:
        if not self._is_on or (ATTR_BRIGHTNESS not in kwargs and ATTR_EFFECT not in kwargs):
            await self.set_power(True)
        if ATTR_BRIGHTNESS in kwargs and self._attr_color_mode == ColorMode.BRIGHTNESS:
            target = self._to_level(kwargs[ATTR_BRIGHTNESS])
            delta = target - self._level
            # At either end press through the whole range to get back in sync.
            if target == self._steps:
                delta = self._steps
            elif target == 1:
                delta = -self._steps
            role = "brightness_up" if delta > 0 else "brightness_down"
            for _ in range(abs(delta)):
                await self.send(role)
            self._level = target
        if (effect := kwargs.get(ATTR_EFFECT)) in self._effects:
            await self.hub.async_send(self._effects[effect])
            self._attr_effect = effect
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        await self.set_power(False)

    def follow(self, roles: list[str], command_ids: list[str]) -> None:
        if "brightness_up" in roles:
            self._level = min(self._steps, self._level + 1)
        if "brightness_down" in roles:
            self._level = max(1, self._level - 1)
        for name, command_id in self._effects.items():
            if command_id in command_ids:
                self._attr_effect = name
