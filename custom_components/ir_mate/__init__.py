"""IR Mate: learned IR commands as Home Assistant entities."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN, PLATFORMS
from .hub import IrMateConfigEntry, IrMateHub


async def async_setup_entry(hass: HomeAssistant, entry: IrMateConfigEntry) -> bool:
    """Set up one IR Mate."""
    hub = IrMateHub(hass, entry)
    entry.runtime_data = hub
    hub.async_start()
    # The IR Mate itself, so automations can pick a key press as trigger.
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name="IR Mate",
        manufacturer="IR Mate",
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_updated))
    return True


async def _async_updated(hass: HomeAssistant, entry: IrMateConfigEntry) -> None:
    """Reload after a command or device was added, changed or removed."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: IrMateConfigEntry) -> bool:
    """Unload one IR Mate."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: IrMateConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Allow removing a device whose definition is gone."""
    return not any(
        (DOMAIN, key) in device.identifiers
        for key in (entry.entry_id, *entry.subentries)
    )
