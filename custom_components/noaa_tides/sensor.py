"""Sensor platform for NOAA Tides and Currents."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    ATTR_ATTRIBUTION,
    CONF_NAME,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import NOAATidesConfigEntry
from .const import (
    ATTRIBUTION_NDBC,
    ATTRIBUTION_NOAA,
    CONF_STATION_ID,
    CONF_STATION_TYPE,
    DOMAIN,
    STATION_TYPE_BUOY,
    STATION_TYPE_TEMP,
    STATION_TYPE_TIDES,
    UNIT_SYSTEM_METRIC,
)
from .coordinator import (
    BuoyData,
    NOAATidesCoordinator,
    TemperatureData,
    TideData,
)

LOG = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NOAATidesConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up NOAA Tides sensors from a config entry."""
    coordinator = entry.runtime_data
    station_type = entry.data[CONF_STATION_TYPE]
    name = entry.data.get(CONF_NAME, f"NOAA {station_type.title()}")

    entities: list[SensorEntity] = []

    if station_type == STATION_TYPE_TIDES:
        entities.append(NOAATidesSensor(coordinator, entry, name))
        entities.append(NOAATideFactorSensor(coordinator, entry, name))
    elif station_type == STATION_TYPE_TEMP:
        entities.append(NOAATemperatureSensor(coordinator, entry, name))
    elif station_type == STATION_TYPE_BUOY:
        entities.append(NOAABuoySensor(coordinator, entry, name))

    async_add_entities(entities)


class NOAABaseSensor(CoordinatorEntity[NOAATidesCoordinator], SensorEntity):
    """Base sensor for NOAA Tides and Currents."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: NOAATidesCoordinator,
        entry: NOAATidesConfigEntry,
        name: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._entry = entry
        self._station_id = entry.data[CONF_STATION_ID]
        self._station_type = entry.data[CONF_STATION_TYPE]
        self._name = name

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{self._station_id}_{self._station_type}")},
            name=name,
            manufacturer="NOAA",
            model=self._get_model_name(),
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=self._get_configuration_url(),
        )

    def _get_model_name(self) -> str:
        """Get the model name based on station type."""
        if self._station_type == STATION_TYPE_TIDES:
            return "Tides and Currents Station"
        elif self._station_type == STATION_TYPE_TEMP:
            return "Temperature Station"
        elif self._station_type == STATION_TYPE_BUOY:
            return "NDBC Buoy"
        return "NOAA Station"

    def _get_configuration_url(self) -> str:
        """Get the configuration URL for the station."""
        if self._station_type == STATION_TYPE_BUOY:
            return (
                f"https://www.ndbc.noaa.gov/station_page.php?station={self._station_id}"
            )
        return (
            f"https://tidesandcurrents.noaa.gov/stationhome.html?id={self._station_id}"
        )


class NOAATidesSensor(NOAABaseSensor):
    """Sensor for NOAA tide predictions."""

    _attr_icon = "mdi:waves"
    _attr_translation_key = "next_tide"

    def __init__(
        self,
        coordinator: NOAATidesCoordinator,
        entry: NOAATidesConfigEntry,
        name: str,
    ) -> None:
        """Initialize the tide sensor."""
        super().__init__(coordinator, entry, name)
        self._attr_unique_id = f"{self._station_id}_tides"

    @property
    def native_value(self) -> str | None:
        """Return the state of the sensor."""
        data: TideData | None = self.coordinator.data
        if data is None:
            return None
        return data.state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        data: TideData | None = self.coordinator.data
        attrs: dict[str, Any] = {ATTR_ATTRIBUTION: ATTRIBUTION_NOAA}

        if data is None:
            return attrs

        if data.next_tide_time:
            attrs["next_tide_time"] = data.next_tide_time
        if data.next_tide_type:
            attrs["next_tide_type"] = data.next_tide_type
        if data.last_tide_time:
            attrs["last_tide_time"] = data.last_tide_time
        if data.last_tide_type:
            attrs["last_tide_type"] = data.last_tide_type
        if data.high_tide_level is not None:
            attrs["high_tide_level"] = data.high_tide_level
        if data.low_tide_level is not None:
            attrs["low_tide_level"] = data.low_tide_level
        if data.tide_factor is not None:
            attrs["tide_factor"] = round(data.tide_factor, 1)

        return attrs


class NOAATideFactorSensor(NOAABaseSensor):
    """Sensor for tide factor (0-100 scale)."""

    _attr_icon = "mdi:wave"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "tide_factor"

    def __init__(
        self,
        coordinator: NOAATidesCoordinator,
        entry: NOAATidesConfigEntry,
        name: str,
    ) -> None:
        """Initialize the tide factor sensor."""
        super().__init__(coordinator, entry, name)
        self._attr_unique_id = f"{self._station_id}_tide_factor"

    @property
    def native_value(self) -> float | None:
        """Return the state of the sensor."""
        data: TideData | None = self.coordinator.data
        if data is None or data.tide_factor is None:
            return None
        return round(data.tide_factor, 1)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        return {ATTR_ATTRIBUTION: ATTRIBUTION_NOAA}


class NOAATemperatureSensor(NOAABaseSensor):
    """Sensor for NOAA water/air temperature."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "water_temperature"

    def __init__(
        self,
        coordinator: NOAATidesCoordinator,
        entry: NOAATidesConfigEntry,
        name: str,
    ) -> None:
        """Initialize the temperature sensor."""
        super().__init__(coordinator, entry, name)
        self._attr_unique_id = f"{self._station_id}_temperature"
        self._attr_native_unit_of_measurement = (
            UnitOfTemperature.CELSIUS
            if coordinator.unit_system == UNIT_SYSTEM_METRIC
            else UnitOfTemperature.FAHRENHEIT
        )

    @property
    def native_value(self) -> float | None:
        """Return the state of the sensor."""
        data: TemperatureData | None = self.coordinator.data
        if data is None:
            return None
        return data.state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        data: TemperatureData | None = self.coordinator.data
        attrs: dict[str, Any] = {ATTR_ATTRIBUTION: ATTRIBUTION_NOAA}

        if data is None:
            return attrs

        if data.water_temperature is not None:
            attrs["water_temperature"] = data.water_temperature
        if data.water_temperature_time:
            attrs["water_temperature_time"] = data.water_temperature_time
        if data.air_temperature is not None:
            attrs["air_temperature"] = data.air_temperature
        if data.air_temperature_time:
            attrs["air_temperature_time"] = data.air_temperature_time

        return attrs


class NOAABuoySensor(NOAABaseSensor):
    """Sensor for NDBC buoy data."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "buoy_temperature"

    def __init__(
        self,
        coordinator: NOAATidesCoordinator,
        entry: NOAATidesConfigEntry,
        name: str,
    ) -> None:
        """Initialize the buoy sensor."""
        super().__init__(coordinator, entry, name)
        self._attr_unique_id = f"{self._station_id}_buoy"
        self._attr_native_unit_of_measurement = (
            UnitOfTemperature.CELSIUS
            if coordinator.unit_system == UNIT_SYSTEM_METRIC
            else UnitOfTemperature.FAHRENHEIT
        )

    @property
    def native_value(self) -> float | None:
        """Return the state of the sensor."""
        data: BuoyData | None = self.coordinator.data
        if data is None:
            return None
        return data.state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        data: BuoyData | None = self.coordinator.data
        attrs: dict[str, Any] = {ATTR_ATTRIBUTION: ATTRIBUTION_NDBC}

        if data is None:
            return attrs

        if data.water_temperature is not None:
            attrs["water_temperature"] = data.water_temperature
        if data.air_temperature is not None:
            attrs["air_temperature"] = data.air_temperature
        if data.wind_speed is not None:
            attrs["wind_speed"] = data.wind_speed
        if data.wind_direction is not None:
            attrs["wind_direction"] = data.wind_direction
        if data.wave_height is not None:
            attrs["wave_height"] = data.wave_height
        if data.dominant_wave_period is not None:
            attrs["dominant_wave_period"] = data.dominant_wave_period
        if data.pressure is not None:
            attrs["pressure"] = data.pressure
        if data.data_time:
            attrs["data_time"] = data.data_time

        return attrs
