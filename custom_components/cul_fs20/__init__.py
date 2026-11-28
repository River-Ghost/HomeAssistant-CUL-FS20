"""CUL FS20 integration: receive FS20 buttons through a CUL (868 MHz)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import CONF_PORT
from .hub import CulHub

PLATFORMS = [Platform.EVENT]

type CulConfigEntry = ConfigEntry[CulHub]


async def async_setup_entry(hass: HomeAssistant, entry: CulConfigEntry) -> bool:
    hub = CulHub(hass, entry.entry_id, entry.data[CONF_PORT])
    entry.runtime_data = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await hub.async_start()  # start after platforms so listeners exist
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CulConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_stop()
    return unloaded
