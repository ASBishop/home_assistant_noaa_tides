"""Tests for the NOAA Tides config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch


from homeassistant import config_entries
from homeassistant.const import (
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    CONF_TIME_ZONE,
    CONF_UNIT_SYSTEM,
)
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.noaa_tides.const import (
    CONF_STATION_ID,
    CONF_STATION_TYPE,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TIMEZONE,
    DOMAIN,
    STATION_TYPE_BUOY,
    STATION_TYPE_TEMP,
    STATION_TYPE_TIDES,
    UNIT_SYSTEM_ENGLISH,
)


async def test_form_tide_station(
    hass: HomeAssistant, mock_setup_entry: AsyncMock
) -> None:
    """Test we get the form for tide station."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {}

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_coops_station",
        return_value=True,
    ):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_STATION_ID: "8512354",
                CONF_STATION_TYPE: STATION_TYPE_TIDES,
                CONF_NAME: "Test Tides",
                CONF_TIME_ZONE: DEFAULT_TIMEZONE,
                CONF_UNIT_SYSTEM: UNIT_SYSTEM_ENGLISH,
                CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
            },
        )
        await hass.async_block_till_done()

    assert result2["type"] == FlowResultType.CREATE_ENTRY
    assert result2["title"] == "Test Tides"
    assert result2["data"] == {
        CONF_STATION_ID: "8512354",
        CONF_STATION_TYPE: STATION_TYPE_TIDES,
        CONF_NAME: "Test Tides",
    }
    assert result2["options"] == {
        CONF_TIME_ZONE: DEFAULT_TIMEZONE,
        CONF_UNIT_SYSTEM: UNIT_SYSTEM_ENGLISH,
        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
    }
    assert len(mock_setup_entry.mock_calls) == 1


async def test_form_temperature_station(
    hass: HomeAssistant, mock_setup_entry: AsyncMock
) -> None:
    """Test we get the form for temperature station."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_coops_station",
        return_value=True,
    ):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_STATION_ID: "8510560",
                CONF_STATION_TYPE: STATION_TYPE_TEMP,
                CONF_NAME: "Ocean Temp",
            },
        )
        await hass.async_block_till_done()

    assert result2["type"] == FlowResultType.CREATE_ENTRY
    assert result2["title"] == "Ocean Temp"
    assert result2["data"][CONF_STATION_TYPE] == STATION_TYPE_TEMP


async def test_form_buoy_station(
    hass: HomeAssistant, mock_setup_entry: AsyncMock
) -> None:
    """Test we get the form for buoy station."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_buoy_station",
        return_value=True,
    ):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_STATION_ID: "44017",
                CONF_STATION_TYPE: STATION_TYPE_BUOY,
                CONF_NAME: "Test Buoy",
            },
        )
        await hass.async_block_till_done()

    assert result2["type"] == FlowResultType.CREATE_ENTRY
    assert result2["title"] == "Test Buoy"
    assert result2["data"][CONF_STATION_TYPE] == STATION_TYPE_BUOY


async def test_form_invalid_station(hass: HomeAssistant) -> None:
    """Test we handle invalid station ID."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_coops_station",
        return_value=False,
    ):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_STATION_ID: "invalid_station",
                CONF_STATION_TYPE: STATION_TYPE_TIDES,
            },
        )

    assert result2["type"] == FlowResultType.FORM
    assert result2["errors"] == {"base": "invalid_station"}


async def test_form_invalid_buoy_station(hass: HomeAssistant) -> None:
    """Test we handle invalid buoy station ID."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_buoy_station",
        return_value=False,
    ):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_STATION_ID: "invalid_buoy",
                CONF_STATION_TYPE: STATION_TYPE_BUOY,
            },
        )

    assert result2["type"] == FlowResultType.FORM
    assert result2["errors"] == {"base": "invalid_buoy_station"}


async def test_form_cannot_connect(hass: HomeAssistant) -> None:
    """Test we handle connection errors."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_coops_station",
        side_effect=Exception("Connection error"),
    ):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_STATION_ID: "8512354",
                CONF_STATION_TYPE: STATION_TYPE_TIDES,
            },
        )

    assert result2["type"] == FlowResultType.FORM
    assert result2["errors"] == {"base": "cannot_connect"}


async def test_form_already_configured(
    hass: HomeAssistant, mock_setup_entry: AsyncMock
) -> None:
    """Test we handle already configured station."""
    # first, create an entry
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_coops_station",
        return_value=True,
    ):
        await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_STATION_ID: "8512354",
                CONF_STATION_TYPE: STATION_TYPE_TIDES,
                CONF_NAME: "Test Tides",
            },
        )
        await hass.async_block_till_done()

    # try to add the same station again
    result2 = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_coops_station",
        return_value=True,
    ):
        result3 = await hass.config_entries.flow.async_configure(
            result2["flow_id"],
            {
                CONF_STATION_ID: "8512354",
                CONF_STATION_TYPE: STATION_TYPE_TIDES,
                CONF_NAME: "Test Tides 2",
            },
        )

    assert result3["type"] == FlowResultType.ABORT
    assert result3["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant, mock_setup_entry: AsyncMock) -> None:
    """Test options flow."""
    # create a config entry
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.noaa_tides.config_flow.NOAATidesConfigFlow._validate_coops_station",
        return_value=True,
    ):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_STATION_ID: "8512354",
                CONF_STATION_TYPE: STATION_TYPE_TIDES,
                CONF_NAME: "Test Tides",
            },
        )
        await hass.async_block_till_done()

    entry = result2["result"]

    # test options flow
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "init"

    result2 = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_TIME_ZONE: "gmt",
            CONF_UNIT_SYSTEM: "metric",
            CONF_SCAN_INTERVAL: 600,
        },
    )
    await hass.async_block_till_done()

    assert result2["type"] == FlowResultType.CREATE_ENTRY
    assert entry.options == {
        CONF_TIME_ZONE: "gmt",
        CONF_UNIT_SYSTEM: "metric",
        CONF_SCAN_INTERVAL: 600,
    }
