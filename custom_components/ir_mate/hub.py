"""Connection to one IR Mate: sending, receiving and learning."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
import time

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_DEVICE_ID, CONF_NAME
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .codes import MIN_LENGTH, matches, parse_raw, repeated
from .const import (
    CONF_ACTION,
    CONF_CODE,
    CONF_REPEAT,
    DOMAIN,
    EVENT_COMMAND,
    EVENT_RECEIVED,
    SUBENTRY_COMMAND,
)

_LOGGER = logging.getLogger(__name__)

SEND_GAP = 0.15
ECHO_WINDOW = 1.0
LEARN_WINDOW = 0.6

type IrMateConfigEntry = ConfigEntry[IrMateHub]


@dataclass
class Command:
    """A learned command."""

    name: str
    code: list[int]
    repeat: int


def signal_received(entry_id: str) -> str:
    """Dispatcher signal for recognised commands."""
    return f"{DOMAIN}_{entry_id}_received"


def flip_requested(subentry_id: str) -> str:
    """Dispatcher signal to correct the assumed state of a device."""
    return f"{DOMAIN}_{subentry_id}_flip"


class IrMateHub:
    """One IR Mate."""

    def __init__(self, hass: HomeAssistant, entry: IrMateConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.commands = {
            subentry.subentry_id: Command(
                subentry.data[CONF_NAME],
                list(subentry.data[CONF_CODE]),
                int(subentry.data.get(CONF_REPEAT, 1)),
            )
            for subentry in entry.subentries.values()
            if subentry.subentry_type == SUBENTRY_COMMAND
        }
        self._lock = asyncio.Lock()
        self._sent: list[tuple[float, list[int]]] = []
        self._learners: list[asyncio.Queue[list[int]]] = []

    @callback
    def async_start(self) -> None:
        """Listen for received signals."""
        self.entry.async_on_unload(
            self.hass.bus.async_listen(EVENT_RECEIVED, self._async_received)
        )

    @callback
    def _async_received(self, event: Event) -> None:
        device_id = self.entry.data.get(CONF_DEVICE_ID)
        if device_id and event.data.get("device_id") != device_id:
            return
        code = parse_raw(event.data.get("raw"))
        if len(code) < MIN_LENGTH:
            return
        if self._learners:
            for queue in self._learners:
                queue.put_nowait(code)
            return
        # The receiver also sees what we transmit ourselves.
        now = time.monotonic()
        self._sent = [item for item in self._sent if now - item[0] < ECHO_WINDOW]
        if any(matches(code, sent) for _, sent in self._sent):
            return
        found = [
            command_id
            for command_id, command in self.commands.items()
            if matches(code, command.code)
        ]
        if not found:
            return
        for command_id in found:
            self.hass.bus.async_fire(
                EVENT_COMMAND,
                {
                    "command": self.commands[command_id].name,
                    "command_id": command_id,
                    "config_entry_id": self.entry.entry_id,
                },
                context=event.context,
            )
        async_dispatcher_send(self.hass, signal_received(self.entry.entry_id), found)

    async def async_learn(self, timeout: float) -> list[int]:
        """Wait for a signal and return it. Raises TimeoutError."""
        queue: asyncio.Queue[list[int]] = asyncio.Queue()
        self._learners.append(queue)
        try:
            async with asyncio.timeout(timeout):
                frames = [await queue.get()]
            # Keep the longest frame of this key press.
            await asyncio.sleep(LEARN_WINDOW)
            while not queue.empty():
                frames.append(queue.get_nowait())
            return max(frames, key=len)
        finally:
            self._learners.remove(queue)

    async def async_send(self, command_id: str) -> None:
        """Send a learned command."""
        if (command := self.commands.get(command_id)) is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="unknown_command"
            )
        await self.async_send_code(command.code, command.repeat)

    async def async_send_code(self, code: list[int], repeat: int = 1) -> None:
        """Send raw timings through the ESPHome action."""
        action = self.entry.data[CONF_ACTION]
        if not self.hass.services.has_service("esphome", action):
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="action_missing",
                translation_placeholders={"action": f"esphome.{action}"},
            )
        async with self._lock:
            self._sent.append((time.monotonic(), code))
            await self.hass.services.async_call(
                "esphome", action, {"code": repeated(code, repeat)}, blocking=True
            )
            # The action returns before the device has finished transmitting.
            await asyncio.sleep(sum(map(abs, repeated(code, repeat))) / 1e6 + SEND_GAP)
            self._sent.append((time.monotonic(), code))
