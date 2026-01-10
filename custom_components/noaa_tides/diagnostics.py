"""Diagnostics support for NOAA Tides and Currents."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import NOAATidesConfigEntry
from .coordinator import BuoyData, TemperatureData, TideData

# keys that should not be redacted (they are public station IDs)
TO_REDACT: set[str] = set()


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: NOAATidesConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data

    # serialize coordinator data based on type
    coordinator_data: dict[str, Any] = {}
    if isinstance(data, TideData):
        coordinator_data = {
            "type": "tide",
            "next_tide_time": data.next_tide_time,
            "next_tide_type": data.next_tide_type,
            "last_tide_time": data.last_tide_time,
            "last_tide_type": data.last_tide_type,
            "high_tide_level": data.high_tide_level,
            "low_tide_level": data.low_tide_level,
            "tide_factor": data.tide_factor,
            "state": data.state,
            "has_raw_data": data.raw_data is not None,
        }
    elif isinstance(data, TemperatureData):
        coordinator_data = {
            "type": "temperature",
            "water_temperature": data.water_temperature,
            "water_temperature_time": data.water_temperature_time,
            "air_temperature": data.air_temperature,
            "air_temperature_time": data.air_temperature_time,
            "state": data.state,
        }
    elif isinstance(data, BuoyData):
        coordinator_data = {
            "type": "buoy",
            "water_temperature": data.water_temperature,
            "air_temperature": data.air_temperature,
            "wind_speed": data.wind_speed,
            "wind_direction": data.wind_direction,
            "wave_height": data.wave_height,
            "dominant_wave_period": data.dominant_wave_period,
            "pressure": data.pressure,
            "data_time": data.data_time,
            "state": data.state,
            "raw_data_keys": list(data.raw_data.keys()) if data.raw_data else None,
        }

    diagnostics_data = {
        "config_entry": {
            "entry_id": entry.entry_id,
            "version": entry.version,
            "domain": entry.domain,
            "title": entry.title,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "coordinator": {
            "station_id": coordinator.station_id,
            "station_type": coordinator.station_type,
            "timezone": coordinator.timezone,
            "unit_system": coordinator.unit_system,
            "last_update_success": coordinator.last_update_success,
            "update_interval": str(coordinator.update_interval),
        },
        "data": coordinator_data,
    }

    return diagnostics_data
