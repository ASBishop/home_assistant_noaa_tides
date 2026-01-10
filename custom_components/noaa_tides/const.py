"""Constants for the NOAA Tides and Currents integration."""

from typing import Final

DOMAIN: Final = "noaa_tides"

# Configuration keys
CONF_STATION_ID: Final = "station_id"
CONF_STATION_TYPE: Final = "station_type"

# Station types
STATION_TYPE_TIDES: Final = "tides"
STATION_TYPE_TEMP: Final = "temp"
STATION_TYPE_BUOY: Final = "buoy"

STATION_TYPES: Final = [STATION_TYPE_TIDES, STATION_TYPE_TEMP, STATION_TYPE_BUOY]

# Timezone options
TIMEZONE_GMT: Final = "gmt"
TIMEZONE_LST: Final = "lst"
TIMEZONE_LST_LDT: Final = "lst_ldt"

TIMEZONES: Final = [TIMEZONE_GMT, TIMEZONE_LST, TIMEZONE_LST_LDT]

# Unit systems
UNIT_SYSTEM_ENGLISH: Final = "english"
UNIT_SYSTEM_METRIC: Final = "metric"

UNIT_SYSTEMS: Final = [UNIT_SYSTEM_ENGLISH, UNIT_SYSTEM_METRIC]

# Defaults
DEFAULT_NAME: Final = "NOAA Tides"
DEFAULT_TIMEZONE: Final = TIMEZONE_LST_LDT
DEFAULT_SCAN_INTERVAL: Final = 360  # seconds

# Attribution
ATTRIBUTION_NOAA: Final = "Data provided by NOAA Tides and Currents"
ATTRIBUTION_NDBC: Final = "Data provided by NOAA National Data Buoy Center"

# API URLs
NDBC_BUOY_URL: Final = "https://www.ndbc.noaa.gov/data/realtime2/{station_id}.txt"

# Update intervals (seconds)
UPDATE_INTERVAL_TIDES: Final = 3600  # 1 hour - tide predictions don't change often
UPDATE_INTERVAL_TEMP: Final = 600  # 10 minutes - temperature updates more frequently
UPDATE_INTERVAL_BUOY: Final = 600  # 10 minutes - buoy data updates frequently
