"""Tests for the NOAA Tides coordinator."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.noaa_tides.coordinator import (
    BuoyData,
    NOAATidesCoordinator,
    TemperatureData,
    TideData,
)


async def test_coordinator_tide_data(
    hass: HomeAssistant,
    tide_config_entry_data: dict,
    tide_config_entry_options: dict,
    mock_noaa_station: MagicMock,
) -> None:
    """Test coordinator fetches tide data correctly."""
    from homeassistant.config_entries import ConfigEntry

    entry = MagicMock(spec=ConfigEntry)
    entry.data = tide_config_entry_data
    entry.options = tide_config_entry_options

    coordinator = NOAATidesCoordinator(hass, entry)

    # manually call update
    data = await coordinator._async_update_data()

    assert isinstance(data, TideData)
    assert data.raw_data is not None


async def test_coordinator_temperature_data(
    hass: HomeAssistant,
    temp_config_entry_data: dict,
    tide_config_entry_options: dict,
    mock_noaa_temp_station: MagicMock,
) -> None:
    """Test coordinator fetches temperature data correctly."""
    from homeassistant.config_entries import ConfigEntry

    entry = MagicMock(spec=ConfigEntry)
    entry.data = temp_config_entry_data
    entry.options = tide_config_entry_options

    coordinator = NOAATidesCoordinator(hass, entry)

    # manually call update
    data = await coordinator._async_update_data()

    assert isinstance(data, TemperatureData)
    assert data.water_temperature == 65.5
    assert data.air_temperature == 72.0


async def test_coordinator_buoy_data(
    hass: HomeAssistant,
    buoy_config_entry_data: dict,
    tide_config_entry_options: dict,
    mock_aiohttp_session: MagicMock,
) -> None:
    """Test coordinator fetches buoy data correctly."""
    from homeassistant.config_entries import ConfigEntry

    entry = MagicMock(spec=ConfigEntry)
    entry.data = buoy_config_entry_data
    entry.options = tide_config_entry_options

    coordinator = NOAATidesCoordinator(hass, entry)

    # manually call update
    data = await coordinator._async_update_data()

    assert isinstance(data, BuoyData)
    # buoy returns celsius converted to fahrenheit for english units
    # 12.3 C = 54.14 F
    assert data.water_temperature == pytest.approx(54.1, rel=0.1)


async def test_coordinator_update_failure(
    hass: HomeAssistant,
    tide_config_entry_data: dict,
    tide_config_entry_options: dict,
) -> None:
    """Test coordinator handles update failure."""
    from homeassistant.config_entries import ConfigEntry

    entry = MagicMock(spec=ConfigEntry)
    entry.data = tide_config_entry_data
    entry.options = tide_config_entry_options

    coordinator = NOAATidesCoordinator(hass, entry)

    with patch(
        "custom_components.noaa_tides.coordinator.nc.Station",
        side_effect=Exception("Connection error"),
    ):
        with pytest.raises(UpdateFailed) as exc_info:
            await coordinator._async_update_data()

        assert "Error fetching data from NOAA" in str(exc_info.value)


async def test_process_tide_data() -> None:
    """Test tide data processing."""

    from custom_components.noaa_tides.coordinator import NOAATidesCoordinator

    # create mock coordinator to test _process_tide_data
    coordinator = MagicMock(spec=NOAATidesCoordinator)
    coordinator._process_tide_data = NOAATidesCoordinator._process_tide_data

    # create test dataframe with past and future tide times
    now = datetime.now()
    past_time = now.replace(hour=now.hour - 2, minute=0)
    future_time = now.replace(hour=now.hour + 2, minute=30)

    tide_index = pd.DatetimeIndex([past_time, future_time])
    tide_df = pd.DataFrame(
        {
            "predicted_wl": [1.5, 4.2],
            "hi_lo": ["L", "H"],
        },
        index=tide_index,
    )

    data = coordinator._process_tide_data(coordinator, tide_df)

    assert isinstance(data, TideData)
    assert data.next_tide_type == "High"
    assert data.last_tide_type == "Low"
    assert data.high_tide_level == 4.2
    assert data.tide_factor is not None


async def test_process_buoy_data() -> None:
    """Test buoy data processing."""
    from custom_components.noaa_tides.coordinator import NOAATidesCoordinator

    # create mock coordinator
    coordinator = MagicMock(spec=NOAATidesCoordinator)
    coordinator._process_buoy_data = NOAATidesCoordinator._process_buoy_data
    coordinator.timezone = "lst_ldt"
    coordinator.unit_system = "metric"

    buoy_text = """#YY  MM DD hh mm WDIR WSPD GST  WVHT   DPD   APD MWD   PRES  ATMP  WTMP  DEWP  VIS PTDY  TIDE
#yr  mo dy hr mn degT m/s  m/s     m   sec   sec degT   hPa  degC  degC  degC  nmi  hPa    ft
2024 01 15 12 00  180  5.1  6.2   1.2   8.0   5.5  170 1015.2  15.5  12.3  10.2   MM   MM    MM
"""

    data = coordinator._process_buoy_data(coordinator, buoy_text)

    assert isinstance(data, BuoyData)
    assert data.water_temperature == 12.3  # metric, no conversion
    assert data.air_temperature == 15.5
    assert data.wind_speed == 5.1
    assert data.wind_direction == 180
    assert data.wave_height == 1.2
    assert data.pressure == 1015.2


async def test_process_buoy_data_english_units() -> None:
    """Test buoy data processing with english units."""
    from custom_components.noaa_tides.coordinator import NOAATidesCoordinator

    coordinator = MagicMock(spec=NOAATidesCoordinator)
    coordinator._process_buoy_data = NOAATidesCoordinator._process_buoy_data
    coordinator.timezone = "lst_ldt"
    coordinator.unit_system = "english"

    buoy_text = """#YY  MM DD hh mm WDIR WSPD GST  WVHT   DPD   APD MWD   PRES  ATMP  WTMP  DEWP  VIS PTDY  TIDE
#yr  mo dy hr mn degT m/s  m/s     m   sec   sec degT   hPa  degC  degC  degC  nmi  hPa    ft
2024 01 15 12 00  180  5.1  6.2   1.2   8.0   5.5  170 1015.2  15.5  12.3  10.2   MM   MM    MM
"""

    data = coordinator._process_buoy_data(coordinator, buoy_text)

    # 12.3 C = 54.14 F
    assert data.water_temperature == pytest.approx(54.1, rel=0.1)
    # 15.5 C = 59.9 F
    assert data.air_temperature == pytest.approx(59.9, rel=0.1)
