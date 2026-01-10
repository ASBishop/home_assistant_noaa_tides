"""The NOAA Tides and Currents integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN  # noqa: F401
from .coordinator import NOAATidesCoordinator

LOG = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]

type NOAATidesConfigEntry = ConfigEntry[NOAATidesCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: NOAATidesConfigEntry) -> bool:
    """Set up NOAA Tides and Currents from a config entry."""
    coordinator = NOAATidesCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: NOAATidesConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(hass: HomeAssistant, entry: NOAATidesConfigEntry) -> None:
    """Reload config entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
