"""DataUpdateCoordinator for NOAA Tides and Currents."""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from datetime import timezone as tz
from typing import Any

import aiohttp
import noaa_coops as nc

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL, CONF_TIME_ZONE, CONF_UNIT_SYSTEM
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_STATION_ID,
    CONF_STATION_TYPE,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TIMEZONE,
    DOMAIN,
    STATION_TYPE_BUOY,
    STATION_TYPE_TEMP,
    STATION_TYPE_TIDES,
)

LOG = logging.getLogger(__name__)


@dataclass
class TideData:
    """Data class for tide information."""

    next_tide_time: str | None = None
    next_tide_type: str | None = None
    last_tide_time: str | None = None
    last_tide_type: str | None = None
    high_tide_level: float | None = None
    low_tide_level: float | None = None
    tide_factor: float | None = None
    state: str | None = None
    raw_data: Any = None


@dataclass
class TemperatureData:
    """Data class for temperature information."""

    water_temperature: float | None = None
    water_temperature_time: str | None = None
    air_temperature: float | None = None
    air_temperature_time: str | None = None
    state: float | None = None


@dataclass
class BuoyData:
    """Data class for buoy information."""

    water_temperature: float | None = None
    air_temperature: float | None = None
    wind_speed: float | None = None
    wind_direction: float | None = None
    wave_height: float | None = None
    dominant_wave_period: float | None = None
    pressure: float | None = None
    data_time: str | None = None
    raw_data: dict[str, Any] | None = None
    state: float | None = None


class NOAATidesCoordinator(
    DataUpdateCoordinator[TideData | TemperatureData | BuoyData]
):
    """Coordinator for NOAA Tides and Currents data."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
    ) -> None:
        """Initialize the coordinator."""
        self.config_entry = config_entry
        self.station_id: str = config_entry.data[CONF_STATION_ID]
        self.station_type: str = config_entry.data[CONF_STATION_TYPE]
        self.timezone: str = config_entry.options.get(CONF_TIME_ZONE, DEFAULT_TIMEZONE)
        self.unit_system: str = config_entry.options.get(CONF_UNIT_SYSTEM, "english")
        self._station: nc.Station | None = None

        scan_interval = config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )

        super().__init__(
            hass,
            LOG,
            name=f"{DOMAIN}_{self.station_id}",
            update_interval=timedelta(seconds=scan_interval),
        )

    async def _async_update_data(self) -> TideData | TemperatureData | BuoyData:
        """Fetch data from NOAA."""
        try:
            if self.station_type == STATION_TYPE_TIDES:
                return await self._fetch_tide_data()
            elif self.station_type == STATION_TYPE_TEMP:
                return await self._fetch_temperature_data()
            elif self.station_type == STATION_TYPE_BUOY:
                return await self._fetch_buoy_data()
            else:
                raise UpdateFailed(f"Unknown station type: {self.station_type}")
        except Exception as err:
            raise UpdateFailed(f"Error fetching data from NOAA: {err}") from err

    async def _fetch_tide_data(self) -> TideData:
        """Fetch tide prediction data."""

        def _get_data() -> TideData:
            if self._station is None:
                self._station = nc.Station(self.station_id)

            begin = datetime.now() - timedelta(hours=24)
            end = begin + timedelta(hours=48)

            df_predictions = self._station.get_data(
                begin_date=begin.strftime("%Y%m%d %H:%M"),
                end_date=end.strftime("%Y%m%d %H:%M"),
                product="predictions",
                datum="MLLW",
                interval="hilo",
                units=self.unit_system,
                time_zone=self.timezone,
            )

            return self._process_tide_data(df_predictions)

        return await self.hass.async_add_executor_job(_get_data)

    def _process_tide_data(self, df) -> TideData:
        """Process tide dataframe into TideData."""
        data = TideData(raw_data=df)
        now = datetime.now()
        most_recent = None

        for index, row in df.iterrows():
            if most_recent is None or (index <= now and index > most_recent):
                most_recent = index
            elif index > now:
                data.next_tide_time = index.strftime("%-I:%M %p")
                data.last_tide_time = (
                    most_recent.strftime("%-I:%M %p") if most_recent else None
                )

                if row.hi_lo == "H":
                    data.next_tide_type = "High"
                    data.last_tide_type = "Low"
                    data.high_tide_level = row.predicted_wl
                    data.state = f"High tide at {data.next_tide_time}"
                elif row.hi_lo == "L":
                    data.next_tide_type = "Low"
                    data.last_tide_type = "High"
                    data.low_tide_level = row.predicted_wl
                    data.state = f"Low tide at {data.next_tide_time}"

                # calculate tide factor using sine approximation
                if most_recent is not None:
                    predicted_period = (index - most_recent).seconds
                    if predicted_period > 0:
                        if data.next_tide_type == "High":
                            data.tide_factor = 50 - (
                                50
                                * math.cos(
                                    (now - most_recent).seconds
                                    * math.pi
                                    / predicted_period
                                )
                            )
                        else:
                            data.tide_factor = 50 + (
                                50
                                * math.cos(
                                    (now - most_recent).seconds
                                    * math.pi
                                    / predicted_period
                                )
                            )
                break

        return data

    async def _fetch_temperature_data(self) -> TemperatureData:
        """Fetch temperature data."""

        def _get_data() -> TemperatureData:
            if self._station is None:
                self._station = nc.Station(self.station_id)

            end = datetime.now()
            begin = end - timedelta(minutes=60)
            data = TemperatureData()

            try:
                temps = self._station.get_data(
                    begin_date=begin.strftime("%Y%m%d %H:%M"),
                    end_date=end.strftime("%Y%m%d %H:%M"),
                    product="water_temperature",
                    units=self.unit_system,
                    time_zone=self.timezone,
                ).tail(1)

                if temps is not None and len(temps) > 0:
                    data.water_temperature = temps.water_temp.iloc[0]
                    data.water_temperature_time = temps.index[0].strftime(
                        "%Y-%m-%dT%H:%M"
                    )
                    data.state = data.water_temperature
            except Exception as err:
                LOG.debug(f"Could not fetch water temperature: {err}")

            try:
                air_temps = self._station.get_data(
                    begin_date=begin.strftime("%Y%m%d %H:%M"),
                    end_date=end.strftime("%Y%m%d %H:%M"),
                    product="air_temperature",
                    units=self.unit_system,
                    time_zone=self.timezone,
                ).tail(1)

                if air_temps is not None and len(air_temps) > 0:
                    data.air_temperature = air_temps.air_temp.iloc[0]
                    data.air_temperature_time = air_temps.index[0].strftime(
                        "%Y-%m-%dT%H:%M"
                    )
                    # use air temp as state if no water temp
                    if data.state is None:
                        data.state = data.air_temperature
            except Exception as err:
                LOG.debug(f"Could not fetch air temperature: {err}")

            return data

        return await self.hass.async_add_executor_job(_get_data)

    async def _fetch_buoy_data(self) -> BuoyData:
        """Fetch buoy data from NDBC."""
        url = f"https://www.ndbc.noaa.gov/data/realtime2/{self.station_id}.txt"

        async with aiohttp.ClientSession() as session:
            async with session.get(
                url, timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status != 200:
                    raise UpdateFailed(f"NDBC returned status {response.status}")
                text = await response.text()

        return self._process_buoy_data(text)

    def _process_buoy_data(self, text: str) -> BuoyData:
        """Process buoy text data into BuoyData."""
        lines = text.splitlines()
        if len(lines) < 3:
            raise UpdateFailed("Insufficient buoy data received")

        fields = lines[0].strip("#").split()
        _units = lines[1].strip("#").split()  # noqa: F841 - units available for future use
        values = lines[2].split()

        raw_data: dict[str, Any] = {}
        for i, field in enumerate(fields):
            if i < len(values):
                val = values[i]
                if val == "MM":
                    raw_data[field] = None
                elif "." in val:
                    raw_data[field] = float(val)
                else:
                    try:
                        raw_data[field] = int(val)
                    except ValueError:
                        raw_data[field] = val

        data = BuoyData(raw_data=raw_data)

        # extract data time
        if all(k in raw_data for k in ("YY", "MM", "DD", "hh", "mm")):
            try:
                data_time = datetime(
                    raw_data["YY"],
                    raw_data["MM"],
                    raw_data["DD"],
                    hour=raw_data["hh"],
                    minute=raw_data["mm"],
                    tzinfo=tz.utc,
                )
                if self.timezone == "gmt":
                    data.data_time = data_time.strftime("%Y-%m-%dT%H:%M")
                else:
                    data.data_time = (
                        data_time.replace(tzinfo=tz.utc)
                        .astimezone(tz=None)
                        .strftime("%Y-%m-%dT%H:%M")
                    )
            except Exception:
                pass

        # extract common fields
        wtmp = raw_data.get("WTMP")
        if wtmp is not None:
            if self.unit_system == "english":
                data.water_temperature = round((wtmp * 9 / 5) + 32, 1)
            else:
                data.water_temperature = wtmp
            data.state = data.water_temperature

        atmp = raw_data.get("ATMP")
        if atmp is not None:
            if self.unit_system == "english":
                data.air_temperature = round((atmp * 9 / 5) + 32, 1)
            else:
                data.air_temperature = atmp

        wspd = raw_data.get("WSPD")
        if wspd is not None:
            data.wind_speed = wspd

        wdir = raw_data.get("WDIR")
        if wdir is not None:
            data.wind_direction = wdir

        wvht = raw_data.get("WVHT")
        if wvht is not None:
            data.wave_height = wvht

        dpd = raw_data.get("DPD")
        if dpd is not None:
            data.dominant_wave_period = dpd

        pres = raw_data.get("PRES")
        if pres is not None:
            data.pressure = pres

        return data
