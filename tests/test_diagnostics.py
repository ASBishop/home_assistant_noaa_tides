"""Tests for NOAA Tides diagnostics."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import MagicMock

import pytest

from homeassistant.core import HomeAssistant

from custom_components.noaa_tides.coordinator import BuoyData, TemperatureData, TideData
from custom_components.noaa_tides.diagnostics import async_get_config_entry_diagnostics


@pytest.fixture
def mock_config_entry() -> MagicMock:
    """Create a mock config entry."""
    entry = MagicMock()
    entry.entry_id = "test_entry_id"
    entry.version = 1
    entry.domain = "noaa_tides"
    entry.title = "Test NOAA Tides"
    entry.data = {
        "station_id": "8512354",
        "station_type": "tides",
        "name": "Test Station",
    }
    entry.options = {
        "time_zone": "lst_ldt",
        "unit_system": "english",
        "scan_interval": 360,
    }
    return entry


@pytest.fixture
def mock_coordinator_with_tide_data(mock_config_entry: MagicMock) -> MagicMock:
    """Create a mock coordinator with tide data."""
    coordinator = MagicMock()
    coordinator.station_id = "8512354"
    coordinator.station_type = "tides"
    coordinator.timezone = "lst_ldt"
    coordinator.unit_system = "english"
    coordinator.last_update_success = True
    coordinator.update_interval = timedelta(seconds=360)
    coordinator.data = TideData(
        next_tide_time="3:30 PM",
        next_tide_type="High",
        last_tide_time="9:15 AM",
        last_tide_type="Low",
        high_tide_level=4.5,
        tide_factor=75.0,
        state="High tide at 3:30 PM",
        raw_data="dataframe",
    )
    return coordinator


async def test_diagnostics_tide_data(
    hass: HomeAssistant,
    mock_config_entry: MagicMock,
    mock_coordinator_with_tide_data: MagicMock,
) -> None:
    """Test diagnostics with tide data."""
    mock_config_entry.runtime_data = mock_coordinator_with_tide_data

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert diagnostics["config_entry"]["entry_id"] == "test_entry_id"
    assert diagnostics["config_entry"]["domain"] == "noaa_tides"
    assert diagnostics["config_entry"]["title"] == "Test NOAA Tides"

    assert diagnostics["coordinator"]["station_id"] == "8512354"
    assert diagnostics["coordinator"]["station_type"] == "tides"
    assert diagnostics["coordinator"]["last_update_success"] is True

    assert diagnostics["data"]["type"] == "tide"
    assert diagnostics["data"]["next_tide_time"] == "3:30 PM"
    assert diagnostics["data"]["next_tide_type"] == "High"
    assert diagnostics["data"]["tide_factor"] == 75.0
    assert diagnostics["data"]["has_raw_data"] is True


async def test_diagnostics_temperature_data(
    hass: HomeAssistant,
    mock_config_entry: MagicMock,
) -> None:
    """Test diagnostics with temperature data."""
    coordinator = MagicMock()
    coordinator.station_id = "8510560"
    coordinator.station_type = "temp"
    coordinator.timezone = "lst_ldt"
    coordinator.unit_system = "english"
    coordinator.last_update_success = True
    coordinator.update_interval = timedelta(seconds=360)
    coordinator.data = TemperatureData(
        water_temperature=65.5,
        water_temperature_time="2024-01-15T12:00",
        air_temperature=72.0,
        air_temperature_time="2024-01-15T12:00",
        state=65.5,
    )

    mock_config_entry.runtime_data = coordinator

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert diagnostics["data"]["type"] == "temperature"
    assert diagnostics["data"]["water_temperature"] == 65.5
    assert diagnostics["data"]["air_temperature"] == 72.0


async def test_diagnostics_buoy_data(
    hass: HomeAssistant,
    mock_config_entry: MagicMock,
) -> None:
    """Test diagnostics with buoy data."""
    coordinator = MagicMock()
    coordinator.station_id = "44017"
    coordinator.station_type = "buoy"
    coordinator.timezone = "lst_ldt"
    coordinator.unit_system = "english"
    coordinator.last_update_success = True
    coordinator.update_interval = timedelta(seconds=360)
    coordinator.data = BuoyData(
        water_temperature=54.1,
        air_temperature=59.9,
        wind_speed=5.1,
        wind_direction=180,
        wave_height=1.2,
        state=54.1,
        raw_data={"WTMP": 12.3, "ATMP": 15.5},
    )

    mock_config_entry.runtime_data = coordinator

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert diagnostics["data"]["type"] == "buoy"
    assert diagnostics["data"]["water_temperature"] == 54.1
    assert diagnostics["data"]["wind_speed"] == 5.1
    assert diagnostics["data"]["raw_data_keys"] == ["WTMP", "ATMP"]
