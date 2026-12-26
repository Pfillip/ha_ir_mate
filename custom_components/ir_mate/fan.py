"""Fans controlled by IR."""

from __future__ import annotations

from homeassistant.components.fan import ATTR_PERCENTAGE, FanEntity, FanEntityFeature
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
    async_add_devices(entry, async_add_entities, "fan", IrMateFan)


class IrMateFan(IrMateDeviceEntity, FanEntity):
    """A fan with direct speed keys or speed up and down keys."""

    def __init__(self, hub: IrMateHub, subentry: ConfigSubentry) -> None:
        super().__init__(hub, subentry)
        self._direct = [f"speed_{n}" for n in range(1, 5) if self.has(f"speed_{n}")]
        relative = self.has("speed_up") and self.has("speed_down")
        self._steps = len(self._direct) or (
            int(self.config.get(CONF_STEPS, 3)) if relative else 0
        )
        self._level = 1
        self._attr_oscillating = False
        features = FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
        if self._steps:
            features |= FanEntityFeature.SET_SPEED
            self._attr_speed_count = self._steps
        if self.has("oscillate"):
            features |= FanEntityFeature.OSCILLATE
        self._attr_supported_features = features

    @property
    def is_on(self) -> bool:
        return self._is_on

    @property
    def percentage(self) -> int | None:
        if not self._steps:
            return None
        return round(self._level * 100 / self._steps) if self._is_on else 0

    def restore(self, state: str, attributes) -> None:
        super().restore(state, attributes)
        if self._steps and (percentage := attributes.get(ATTR_PERCENTAGE)):
            self._level = self._to_level(percentage)
        self._attr_oscillating = bool(attributes.get("oscillating"))

    def _to_level(self, percentage: int) -> int:
        return max(1, min(self._steps, round(percentage * self._steps / 100)))

    async def async_turn_on(
        self, percentage: int | None = None, preset_mode: str | None = None, **kwargs
    ) -> None:
        if not self._is_on or percentage is None:
            await self.set_power(True)
        if percentage:
            await self.async_set_percentage(percentage)

    async def async_turn_off(self, **kwargs) -> None:
        await self.set_power(False)

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage == 0:
            await self.set_power(False)
            return
        if not self._is_on:
            await self.set_power(True)
        target = self._to_level(percentage)
        if self._direct:
            await self.send(self._direct[target - 1])
        else:
            delta = target - self._level
            role = "speed_up" if delta > 0 else "speed_down"
            for _ in range(abs(delta)):
                await self.send(role)
        self._level = target
        self.async_write_ha_state()

    async def async_oscillate(self, oscillating: bool) -> None:
        if oscillating != self._attr_oscillating:
            await self.send("oscillate")
            self._attr_oscillating = oscillating
            self.async_write_ha_state()

    def follow(self, roles: list[str], command_ids: list[str]) -> None:
        for index, role in enumerate(self._direct):
            if role in roles:
                self._level = index + 1
                if self._state_entity is None:
                    self._is_on = True
        if "speed_up" in roles and not self._direct:
            self._level = min(self._steps or 1, self._level + 1)
        if "speed_down" in roles and not self._direct:
            self._level = max(1, self._level - 1)
        if "oscillate" in roles:
            self._attr_oscillating = not self._attr_oscillating
