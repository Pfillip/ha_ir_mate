"""TVs, receivers and the like controlled by IR."""

from __future__ import annotations

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature as Feature,
    MediaPlayerState,
)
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
    async_add_devices(entry, async_add_entities, "media_player", IrMateMediaPlayer)


class IrMateMediaPlayer(IrMateDeviceEntity, MediaPlayerEntity):
    """A media player."""

    def __init__(self, hub: IrMateHub, subentry: ConfigSubentry) -> None:
        super().__init__(hub, subentry)
        self._sources = self.commands_of("sources")
        self._attr_is_volume_muted = False
        self._playing = False
        features = Feature(0)
        if self.has("on") or self.has("toggle"):
            features |= Feature.TURN_ON
        if self.has("off") or self.has("toggle"):
            features |= Feature.TURN_OFF
        if self.has("volume_up") and self.has("volume_down"):
            features |= Feature.VOLUME_STEP
        if self.has("mute"):
            features |= Feature.VOLUME_MUTE
        if self.has("play") or self.has("play_pause"):
            features |= Feature.PLAY
        if self.has("pause") or self.has("play_pause"):
            features |= Feature.PAUSE
        if self.has("next"):
            features |= Feature.NEXT_TRACK
        if self.has("previous"):
            features |= Feature.PREVIOUS_TRACK
        if self._sources:
            features |= Feature.SELECT_SOURCE
            self._attr_source_list = list(self._sources)
            self._attr_source = None
        self._attr_supported_features = features
        self._has_power = bool(features & (Feature.TURN_ON | Feature.TURN_OFF))
        # Without a power key the device counts as always on.
        self._is_on = not self._has_power

    @property
    def state(self) -> MediaPlayerState:
        if self._has_power and not self._is_on:
            return MediaPlayerState.OFF
        return MediaPlayerState.PLAYING if self._playing else MediaPlayerState.ON

    def restore(self, state: str, attributes) -> None:
        if self._has_power:
            super().restore(state, attributes)
        self._playing = state == "playing"
        self._attr_is_volume_muted = bool(attributes.get("is_volume_muted"))
        if (source := attributes.get("source")) in self._sources:
            self._attr_source = source

    async def async_turn_on(self) -> None:
        await self.set_power(True)

    async def async_turn_off(self) -> None:
        self._playing = False
        await self.set_power(False)

    async def async_volume_up(self) -> None:
        await self.send("volume_up")

    async def async_volume_down(self) -> None:
        await self.send("volume_down")

    async def async_mute_volume(self, mute: bool) -> None:
        if mute != self._attr_is_volume_muted:
            await self.send("mute")
            self._attr_is_volume_muted = mute
            self.async_write_ha_state()

    async def async_media_play(self) -> None:
        await self.send("play" if self.has("play") else "play_pause")
        self._playing = True
        self.async_write_ha_state()

    async def async_media_pause(self) -> None:
        await self.send("pause" if self.has("pause") else "play_pause")
        self._playing = False
        self.async_write_ha_state()

    async def async_media_next_track(self) -> None:
        await self.send("next")

    async def async_media_previous_track(self) -> None:
        await self.send("previous")

    async def async_select_source(self, source: str) -> None:
        if source in self._sources:
            await self.hub.async_send(self._sources[source])
            self._attr_source = source
            self.async_write_ha_state()

    def follow(self, roles: list[str], command_ids: list[str]) -> None:
        if "mute" in roles:
            self._attr_is_volume_muted = not self._attr_is_volume_muted
        if "play" in roles:
            self._playing = True
        elif "pause" in roles:
            self._playing = False
        elif "play_pause" in roles:
            self._playing = not self._playing
        for name, command_id in self._sources.items():
            if command_id in command_ids:
                self._attr_source = name
