"""Tests for the NOAA Tides sensors."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import ATTR_ATTRIBUTION, UnitOfTemperature

from custom_components.noaa_tides.const import (
    ATTRIBUTION_NDBC,
    ATTRIBUTION_NOAA,
    STATION_TYPE_BUOY,
    STATION_TYPE_TEMP,
    STATION_TYPE_TIDES,
)
from custom_components.noaa_tides.coordinator import BuoyData, TemperatureData, TideData
from custom_components.noaa_tides.sensor import (
    NOAABuoySensor,
    NOAATemperatureSensor,
    NOAATideFactorSensor,
    NOAATidesSensor,
)


@pytest.fixture
def mock_coordinator() -> MagicMock:
    """Create a mock coordinator."""
    coordinator = MagicMock()
    coordinator.station_id = "8512354"
    coordinator.unit_system = "english"
    return coordinator


@pytest.fixture
def mock_tide_entry() -> MagicMock:
    """Create a mock tide config entry."""
    entry = MagicMock()
    entry.data = {
        "station_id": "8512354",
        "station_type": STATION_TYPE_TIDES,
        "name": "Test Tides",
    }
    return entry


@pytest.fixture
def mock_temp_entry() -> MagicMock:
    """Create a mock temperature config entry."""
    entry = MagicMock()
    entry.data = {
        "station_id": "8510560",
        "station_type": STATION_TYPE_TEMP,
        "name": "Test Temperature",
    }
    return entry


@pytest.fixture
def mock_buoy_entry() -> MagicMock:
    """Create a mock buoy config entry."""
    entry = MagicMock()
    entry.data = {
        "station_id": "44017",
        "station_type": STATION_TYPE_BUOY,
        "name": "Test Buoy",
    }
    return entry


def test_tide_sensor_properties(
    mock_coordinator: MagicMock, mock_tide_entry: MagicMock
) -> None:
    """Test tide sensor basic properties."""
    mock_coordinator.data = TideData(
        next_tide_time="3:30 PM",
        next_tide_type="High",
        last_tide_time="9:15 AM",
        last_tide_type="Low",
        high_tide_level=4.5,
        tide_factor=75.0,
        state="High tide at 3:30 PM",
    )

    sensor = NOAATidesSensor(mock_coordinator, mock_tide_entry, "Test Tides")

    assert sensor.native_value == "High tide at 3:30 PM"
    assert sensor._attr_icon == "mdi:waves"
    assert sensor._attr_unique_id == "8512354_tides"


def test_tide_sensor_attributes(
    mock_coordinator: MagicMock, mock_tide_entry: MagicMock
) -> None:
    """Test tide sensor extra attributes."""
    mock_coordinator.data = TideData(
        next_tide_time="3:30 PM",
        next_tide_type="High",
        last_tide_time="9:15 AM",
        last_tide_type="Low",
        high_tide_level=4.5,
        tide_factor=75.0,
        state="High tide at 3:30 PM",
    )

    sensor = NOAATidesSensor(mock_coordinator, mock_tide_entry, "Test Tides")
    attrs = sensor.extra_state_attributes

    assert attrs[ATTR_ATTRIBUTION] == ATTRIBUTION_NOAA
    assert attrs["next_tide_time"] == "3:30 PM"
    assert attrs["next_tide_type"] == "High"
    assert attrs["last_tide_time"] == "9:15 AM"
    assert attrs["last_tide_type"] == "Low"
    assert attrs["high_tide_level"] == 4.5
    assert attrs["tide_factor"] == 75.0


def test_tide_sensor_no_data(
    mock_coordinator: MagicMock, mock_tide_entry: MagicMock
) -> None:
    """Test tide sensor with no data."""
    mock_coordinator.data = None

    sensor = NOAATidesSensor(mock_coordinator, mock_tide_entry, "Test Tides")

    assert sensor.native_value is None
    attrs = sensor.extra_state_attributes
    assert attrs == {ATTR_ATTRIBUTION: ATTRIBUTION_NOAA}


def test_tide_factor_sensor(
    mock_coordinator: MagicMock, mock_tide_entry: MagicMock
) -> None:
    """Test tide factor sensor."""
    mock_coordinator.data = TideData(tide_factor=65.3)

    sensor = NOAATideFactorSensor(mock_coordinator, mock_tide_entry, "Test Tides")

    assert sensor.native_value == 65.3
    assert sensor._attr_native_unit_of_measurement == "%"
    assert sensor._attr_state_class == SensorStateClass.MEASUREMENT
    assert sensor._attr_unique_id == "8512354_tide_factor"


def test_temperature_sensor_properties(
    mock_coordinator: MagicMock, mock_temp_entry: MagicMock
) -> None:
    """Test temperature sensor basic properties."""
    mock_coordinator.station_id = "8510560"
    mock_coordinator.data = TemperatureData(
        water_temperature=65.5,
        water_temperature_time="2024-01-15T12:00",
        air_temperature=72.0,
        air_temperature_time="2024-01-15T12:00",
        state=65.5,
    )

    sensor = NOAATemperatureSensor(
        mock_coordinator, mock_temp_entry, "Test Temperature"
    )

    assert sensor.native_value == 65.5
    assert sensor._attr_device_class == SensorDeviceClass.TEMPERATURE
    assert sensor._attr_state_class == SensorStateClass.MEASUREMENT
    assert sensor._attr_native_unit_of_measurement == UnitOfTemperature.FAHRENHEIT
    assert sensor._attr_unique_id == "8510560_temperature"


def test_temperature_sensor_metric(
    mock_coordinator: MagicMock, mock_temp_entry: MagicMock
) -> None:
    """Test temperature sensor with metric units."""
    mock_coordinator.station_id = "8510560"
    mock_coordinator.unit_system = "metric"
    mock_coordinator.data = TemperatureData(
        water_temperature=18.5,
        state=18.5,
    )

    sensor = NOAATemperatureSensor(
        mock_coordinator, mock_temp_entry, "Test Temperature"
    )

    assert sensor._attr_native_unit_of_measurement == UnitOfTemperature.CELSIUS


def test_temperature_sensor_attributes(
    mock_coordinator: MagicMock, mock_temp_entry: MagicMock
) -> None:
    """Test temperature sensor extra attributes."""
    mock_coordinator.station_id = "8510560"
    mock_coordinator.data = TemperatureData(
        water_temperature=65.5,
        water_temperature_time="2024-01-15T12:00",
        air_temperature=72.0,
        air_temperature_time="2024-01-15T12:00",
        state=65.5,
    )

    sensor = NOAATemperatureSensor(
        mock_coordinator, mock_temp_entry, "Test Temperature"
    )
    attrs = sensor.extra_state_attributes

    assert attrs[ATTR_ATTRIBUTION] == ATTRIBUTION_NOAA
    assert attrs["water_temperature"] == 65.5
    assert attrs["water_temperature_time"] == "2024-01-15T12:00"
    assert attrs["air_temperature"] == 72.0
    assert attrs["air_temperature_time"] == "2024-01-15T12:00"


def test_buoy_sensor_properties(
    mock_coordinator: MagicMock, mock_buoy_entry: MagicMock
) -> None:
    """Test buoy sensor basic properties."""
    mock_coordinator.station_id = "44017"
    mock_coordinator.data = BuoyData(
        water_temperature=54.1,
        air_temperature=59.9,
        wind_speed=5.1,
        wind_direction=180,
        wave_height=1.2,
        dominant_wave_period=8.0,
        pressure=1015.2,
        data_time="2024-01-15T12:00",
        state=54.1,
    )

    sensor = NOAABuoySensor(mock_coordinator, mock_buoy_entry, "Test Buoy")

    assert sensor.native_value == 54.1
    assert sensor._attr_device_class == SensorDeviceClass.TEMPERATURE
    assert sensor._attr_unique_id == "44017_buoy"


def test_buoy_sensor_attributes(
    mock_coordinator: MagicMock, mock_buoy_entry: MagicMock
) -> None:
    """Test buoy sensor extra attributes."""
    mock_coordinator.station_id = "44017"
    mock_coordinator.data = BuoyData(
        water_temperature=54.1,
        air_temperature=59.9,
        wind_speed=5.1,
        wind_direction=180,
        wave_height=1.2,
        dominant_wave_period=8.0,
        pressure=1015.2,
        data_time="2024-01-15T12:00",
        state=54.1,
    )

    sensor = NOAABuoySensor(mock_coordinator, mock_buoy_entry, "Test Buoy")
    attrs = sensor.extra_state_attributes

    assert attrs[ATTR_ATTRIBUTION] == ATTRIBUTION_NDBC
    assert attrs["water_temperature"] == 54.1
    assert attrs["air_temperature"] == 59.9
    assert attrs["wind_speed"] == 5.1
    assert attrs["wind_direction"] == 180
    assert attrs["wave_height"] == 1.2
    assert attrs["dominant_wave_period"] == 8.0
    assert attrs["pressure"] == 1015.2
    assert attrs["data_time"] == "2024-01-15T12:00"


def test_base_sensor_device_info(
    mock_coordinator: MagicMock, mock_tide_entry: MagicMock
) -> None:
    """Test base sensor device info."""
    sensor = NOAATidesSensor(mock_coordinator, mock_tide_entry, "Test Tides")

    device_info = sensor._attr_device_info

    assert device_info["manufacturer"] == "NOAA"
    assert device_info["model"] == "Tides and Currents Station"
    assert "tidesandcurrents.noaa.gov" in device_info["configuration_url"]


def test_buoy_sensor_device_info(
    mock_coordinator: MagicMock, mock_buoy_entry: MagicMock
) -> None:
    """Test buoy sensor device info."""
    mock_coordinator.station_id = "44017"
    sensor = NOAABuoySensor(mock_coordinator, mock_buoy_entry, "Test Buoy")

    device_info = sensor._attr_device_info

    assert device_info["manufacturer"] == "NOAA"
    assert device_info["model"] == "NDBC Buoy"
    assert "ndbc.noaa.gov" in device_info["configuration_url"]
