"""Fixtures for NOAA Tides and Currents tests."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pandas as pd
import pytest

from homeassistant.const import (
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    CONF_TIME_ZONE,
    CONF_UNIT_SYSTEM,
)

from custom_components.noaa_tides.const import (
    CONF_STATION_ID,
    CONF_STATION_TYPE,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TIMEZONE,
    STATION_TYPE_BUOY,
    STATION_TYPE_TEMP,
    STATION_TYPE_TIDES,
    UNIT_SYSTEM_ENGLISH,
)

pytest_plugins = ["pytest_homeassistant_custom_component"]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations for all tests."""


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    """Override async_setup_entry."""
    with patch(
        "custom_components.noaa_tides.async_setup_entry",
        return_value=True,
    ) as mock_setup:
        yield mock_setup


@pytest.fixture
def tide_config_entry_data() -> dict:
    """Return tide station config entry data."""
    return {
        CONF_STATION_ID: "8512354",
        CONF_STATION_TYPE: STATION_TYPE_TIDES,
        CONF_NAME: "Test Tides",
    }


@pytest.fixture
def tide_config_entry_options() -> dict:
    """Return tide station config entry options."""
    return {
        CONF_TIME_ZONE: DEFAULT_TIMEZONE,
        CONF_UNIT_SYSTEM: UNIT_SYSTEM_ENGLISH,
        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
    }


@pytest.fixture
def temp_config_entry_data() -> dict:
    """Return temperature station config entry data."""
    return {
        CONF_STATION_ID: "8510560",
        CONF_STATION_TYPE: STATION_TYPE_TEMP,
        CONF_NAME: "Test Temperature",
    }


@pytest.fixture
def buoy_config_entry_data() -> dict:
    """Return buoy station config entry data."""
    return {
        CONF_STATION_ID: "44017",
        CONF_STATION_TYPE: STATION_TYPE_BUOY,
        CONF_NAME: "Test Buoy",
    }


@pytest.fixture
def mock_noaa_station() -> Generator[MagicMock]:
    """Mock noaa_coops Station class."""
    with patch("custom_components.noaa_tides.coordinator.nc.Station") as mock_station:
        station_instance = MagicMock()
        mock_station.return_value = station_instance

        # create sample tide data
        tide_index = pd.DatetimeIndex(
            [
                datetime.now().replace(hour=6, minute=0),
                datetime.now().replace(hour=12, minute=30),
                datetime.now().replace(hour=18, minute=45),
            ]
        )
        tide_df = pd.DataFrame(
            {
                "predicted_wl": [1.5, 4.2, 0.8],
                "hi_lo": ["L", "H", "L"],
            },
            index=tide_index,
        )
        station_instance.get_data.return_value = tide_df

        yield station_instance


@pytest.fixture
def mock_noaa_temp_station() -> Generator[MagicMock]:
    """Mock noaa_coops Station class for temperature data."""
    with patch("custom_components.noaa_tides.coordinator.nc.Station") as mock_station:
        station_instance = MagicMock()
        mock_station.return_value = station_instance

        # create sample temperature data
        temp_index = pd.DatetimeIndex([datetime.now()])
        water_temp_df = pd.DataFrame(
            {
                "water_temp": [65.5],
            },
            index=temp_index,
        )
        air_temp_df = pd.DataFrame(
            {
                "air_temp": [72.0],
            },
            index=temp_index,
        )

        def get_data_side_effect(**kwargs):
            if kwargs.get("product") == "water_temperature":
                return water_temp_df
            elif kwargs.get("product") == "air_temperature":
                return air_temp_df
            return pd.DataFrame()

        station_instance.get_data.side_effect = get_data_side_effect
        yield station_instance


@pytest.fixture
def mock_buoy_response() -> str:
    """Return mock NDBC buoy response."""
    return """#YY  MM DD hh mm WDIR WSPD GST  WVHT   DPD   APD MWD   PRES  ATMP  WTMP  DEWP  VIS PTDY  TIDE
#yr  mo dy hr mn degT m/s  m/s     m   sec   sec degT   hPa  degC  degC  degC  nmi  hPa    ft
2024 01 15 12 00  180  5.1  6.2   1.2   8.0   5.5  170 1015.2  15.5  12.3  10.2   MM   MM    MM
"""


@pytest.fixture
def mock_aiohttp_session(mock_buoy_response: str) -> Generator[MagicMock]:
    """Mock aiohttp ClientSession."""
    with patch(
        "custom_components.noaa_tides.coordinator.aiohttp.ClientSession"
    ) as mock_session:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value=mock_buoy_response)

        mock_context = AsyncMock()
        mock_context.__aenter__.return_value = mock_response
        mock_context.__aexit__.return_value = None

        mock_session_instance = AsyncMock()
        mock_session_instance.get.return_value = mock_context
        mock_session_instance.__aenter__.return_value = mock_session_instance
        mock_session_instance.__aexit__.return_value = None

        mock_session.return_value = mock_session_instance
        yield mock_session
