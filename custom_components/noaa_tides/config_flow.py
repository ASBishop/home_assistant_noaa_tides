"""Config flow for NOAA Tides and Currents integration."""

from __future__ import annotations

import logging
from typing import Any

import noaa_coops as nc
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.const import (
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    CONF_TIME_ZONE,
    CONF_UNIT_SYSTEM,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_STATION_ID,
    CONF_STATION_TYPE,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TIMEZONE,
    DOMAIN,
    STATION_TYPE_BUOY,
    STATION_TYPE_TEMP,
    STATION_TYPE_TIDES,
    UNIT_SYSTEM_ENGLISH,
    UNIT_SYSTEM_METRIC,
)

LOG = logging.getLogger(__name__)


class NOAATidesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for NOAA Tides and Currents."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            station_id = user_input[CONF_STATION_ID].strip()
            station_type = user_input[CONF_STATION_TYPE]

            # validate the station ID based on type
            valid, error_key = await self._validate_station(station_id, station_type)

            if valid:
                # create unique ID from station_id and type to allow multiple sensors
                await self.async_set_unique_id(f"{station_id}_{station_type}")
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=user_input.get(CONF_NAME)
                    or f"{station_type.title()} - {station_id}",
                    data={
                        CONF_STATION_ID: station_id,
                        CONF_STATION_TYPE: station_type,
                        CONF_NAME: user_input.get(CONF_NAME)
                        or f"{station_type.title()} - {station_id}",
                    },
                    options={
                        CONF_TIME_ZONE: user_input.get(
                            CONF_TIME_ZONE, DEFAULT_TIMEZONE
                        ),
                        CONF_UNIT_SYSTEM: user_input.get(
                            CONF_UNIT_SYSTEM, UNIT_SYSTEM_ENGLISH
                        ),
                        CONF_SCAN_INTERVAL: user_input.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                        ),
                    },
                )
            errors["base"] = error_key

        # build the schema with selectors
        data_schema = vol.Schema(
            {
                vol.Required(CONF_STATION_ID): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Required(
                    CONF_STATION_TYPE, default=STATION_TYPE_TIDES
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            {
                                "value": STATION_TYPE_TIDES,
                                "label": "Tides (Water Level)",
                            },
                            {
                                "value": STATION_TYPE_TEMP,
                                "label": "Temperature (Water/Air)",
                            },
                            {
                                "value": STATION_TYPE_BUOY,
                                "label": "Buoy (Offshore Data)",
                            },
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(CONF_NAME): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Optional(CONF_TIME_ZONE, default=DEFAULT_TIMEZONE): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            {"value": "gmt", "label": "GMT (UTC)"},
                            {"value": "lst", "label": "Local Standard Time"},
                            {"value": "lst_ldt", "label": "Local Time (with DST)"},
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_UNIT_SYSTEM, default=UNIT_SYSTEM_ENGLISH
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            {"value": UNIT_SYSTEM_ENGLISH, "label": "Imperial (ft, F)"},
                            {"value": UNIT_SYSTEM_METRIC, "label": "Metric (m, C)"},
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=60,
                        max=3600,
                        step=60,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="seconds",
                    )
                ),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
            description_placeholders={
                "tides_url": "https://tidesandcurrents.noaa.gov/",
                "buoy_url": "https://www.ndbc.noaa.gov/",
            },
        )

    async def _validate_station(
        self, station_id: str, station_type: str
    ) -> tuple[bool, str | None]:
        """Validate the station ID by attempting to connect."""
        try:
            if station_type == STATION_TYPE_BUOY:
                # buoy validation - check if we can fetch data
                valid = await self._validate_buoy_station(station_id)
                if not valid:
                    return False, "invalid_buoy_station"
            else:
                # NOAA CO-OPS station validation
                valid = await self._validate_coops_station(station_id)
                if not valid:
                    return False, "invalid_station"
            return True, None
        except Exception as err:
            LOG.error(f"Error validating station {station_id}: {err}")
            return False, "cannot_connect"

    async def _validate_coops_station(self, station_id: str) -> bool:
        """Validate a NOAA CO-OPS station ID."""

        def _check_station() -> bool:
            try:
                station = nc.Station(station_id)
                # try to get station metadata to verify it exists
                return station is not None
            except Exception:
                return False

        return await self.hass.async_add_executor_job(_check_station)

    async def _validate_buoy_station(self, station_id: str) -> bool:
        """Validate a NDBC buoy station ID."""
        import aiohttp

        url = f"https://www.ndbc.noaa.gov/data/realtime2/{station_id}.txt"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url, timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    return response.status == 200
        except Exception:
            return False

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Get the options flow for this handler."""
        return NOAATidesOptionsFlow(config_entry)


class NOAATidesOptionsFlow(OptionsFlow):
    """Handle options flow for NOAA Tides and Currents."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_options = self.config_entry.options

        data_schema = vol.Schema(
            {
                vol.Optional(
                    CONF_TIME_ZONE,
                    default=current_options.get(CONF_TIME_ZONE, DEFAULT_TIMEZONE),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            {"value": "gmt", "label": "GMT (UTC)"},
                            {"value": "lst", "label": "Local Standard Time"},
                            {"value": "lst_ldt", "label": "Local Time (with DST)"},
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_UNIT_SYSTEM,
                    default=current_options.get(CONF_UNIT_SYSTEM, UNIT_SYSTEM_ENGLISH),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            {"value": UNIT_SYSTEM_ENGLISH, "label": "Imperial (ft, F)"},
                            {"value": UNIT_SYSTEM_METRIC, "label": "Metric (m, C)"},
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=current_options.get(
                        CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=60,
                        max=3600,
                        step=60,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="seconds",
                    )
                ),
            }
        )

        return self.async_show_form(step_id="init", data_schema=data_schema)
