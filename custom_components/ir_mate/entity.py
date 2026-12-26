"""Base class for devices built from learned commands."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import CONF_NAME, STATE_ON
from homeassistant.core import Event, EventStateChangedData, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_STATE_ENTITY, DOMAIN
from .hub import IrMateConfigEntry, IrMateHub, flip_requested, signal_received


@callback
def async_add_devices(
    entry: IrMateConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    kind: str,
    factory: Callable[[IrMateHub, ConfigSubentry], Entity],
) -> None:
    """Add one entity for every device of this kind."""
    for subentry in entry.subentries.values():
        if subentry.subentry_type == kind:
            async_add_entities(
                [factory(entry.runtime_data, subentry)],
                config_subentry_id=subentry.subentry_id,
            )


class IrMateDeviceEntity(RestoreEntity):
    """A device controlled by IR. Its state is assumed."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False

    def __init__(self, hub: IrMateHub, subentry: ConfigSubentry) -> None:
        self.hub = hub
        self.config = subentry.data
        self._state_entity: str | None = subentry.data.get(CONF_STATE_ENTITY)
        self._is_on = False
        self._attr_unique_id = subentry.subentry_id
        self._attr_assumed_state = self._state_entity is None
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry.subentry_id)},
            name=subentry.data[CONF_NAME],
            manufacturer="IR Mate",
        )

    def has(self, role: str) -> bool:
        """Whether a command is assigned to the role."""
        return self.config.get(role) in self.hub.commands

    def commands_of(self, role: str) -> dict[str, str]:
        """Name to command id, for roles with several commands."""
        return {
            self.hub.commands[command_id].name: command_id
            for command_id in self.config.get(role, [])
            if command_id in self.hub.commands
        }

    async def send(self, role: str) -> None:
        """Send the command of a role."""
        if not self.has(role):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="unknown_command"
            )
        await self.hub.async_send(self.config[role])

    async def set_power(self, on: bool) -> None:
        """Switch on or off, with separate commands or a toggle."""
        role = "on" if on else "off"
        if self.has(role):
            await self.send(role)
        elif self._is_on != on:
            await self.send("toggle")
        if self._state_entity is None:
            self._is_on = on
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self.restore(last.state, last.attributes)
        if self._state_entity:
            self._read_state_entity()
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass, [self._state_entity], self._async_state_changed
                )
            )
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, flip_requested(self._attr_unique_id), self._async_flip
            )
        )
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                signal_received(self.hub.entry.entry_id),
                self._async_commands_received,
            )
        )

    @callback
    def _async_flip(self) -> None:
        """The shown state is wrong: turn it around without sending."""
        self._is_on = not self._is_on
        self.async_write_ha_state()

    def restore(self, state: str, attributes) -> None:
        """Take over the state from before the restart."""
        self._is_on = state not in ("off", "unknown", "unavailable", "standby")

    def _read_state_entity(self) -> None:
        state = self.hass.states.get(self._state_entity)
        if state is None or state.state in ("unknown", "unavailable"):
            return
        # A sensor (e.g. power draw) counts as on above zero.
        try:
            self._is_on = float(state.state) > 0
        except ValueError:
            self._is_on = state.state in (STATE_ON, "playing", "paused", "idle")

    @callback
    def _async_state_changed(self, event: Event[EventStateChangedData]) -> None:
        self._read_state_entity()
        self.async_write_ha_state()

    @callback
    def _async_commands_received(self, command_ids: list[str]) -> None:
        """Follow the original remote control."""
        roles = [
            role
            for role, value in self.config.items()
            if (value in command_ids if isinstance(value, str) else False)
            or (isinstance(value, list) and set(value) & set(command_ids))
        ]
        if not roles:
            return
        # One key for both directions is a toggle.
        if "on" in roles and "off" in roles:
            roles = ["toggle"]
        if self._state_entity is None:
            if "on" in roles:
                self._is_on = True
            elif "off" in roles:
                self._is_on = False
            elif "toggle" in roles:
                self._is_on = not self._is_on
        self.follow(roles, command_ids)
        self.async_write_ha_state()

    def follow(self, roles: list[str], command_ids: list[str]) -> None:
        """Update kind specific state."""
