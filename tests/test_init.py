"""Tests for NOAA Tides integration setup."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch


from homeassistant.core import HomeAssistant

from custom_components.noaa_tides import (
    async_reload_entry,
    async_setup_entry,
    async_unload_entry,
)


async def test_async_setup_entry(
    hass: HomeAssistant,
    tide_config_entry_data: dict,
    tide_config_entry_options: dict,
    mock_noaa_station: MagicMock,
) -> None:
    """Test successful setup entry."""
    from homeassistant.config_entries import ConfigEntry

    entry = MagicMock(spec=ConfigEntry)
    entry.entry_id = "test_entry_id"
    entry.data = tide_config_entry_data
    entry.options = tide_config_entry_options
    entry.async_on_unload = MagicMock()
    entry.add_update_listener = MagicMock()

    with patch(
        "custom_components.noaa_tides.NOAATidesCoordinator.async_config_entry_first_refresh",
        new_callable=AsyncMock,
    ):
        with patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new_callable=AsyncMock,
        ):
            result = await async_setup_entry(hass, entry)

    assert result is True
    assert entry.runtime_data is not None
    entry.async_on_unload.assert_called_once()


async def test_async_unload_entry(
    hass: HomeAssistant,
    tide_config_entry_data: dict,
    tide_config_entry_options: dict,
) -> None:
    """Test unload entry."""
    from homeassistant.config_entries import ConfigEntry

    entry = MagicMock(spec=ConfigEntry)
    entry.entry_id = "test_entry_id"
    entry.data = tide_config_entry_data
    entry.options = tide_config_entry_options

    with patch.object(
        hass.config_entries,
        "async_unload_platforms",
        new_callable=AsyncMock,
        return_value=True,
    ) as mock_unload:
        result = await async_unload_entry(hass, entry)

    assert result is True
    mock_unload.assert_called_once()


async def test_async_reload_entry(
    hass: HomeAssistant,
    tide_config_entry_data: dict,
    tide_config_entry_options: dict,
) -> None:
    """Test reload entry."""
    from homeassistant.config_entries import ConfigEntry

    entry = MagicMock(spec=ConfigEntry)
    entry.entry_id = "test_entry_id"
    entry.data = tide_config_entry_data
    entry.options = tide_config_entry_options

    with patch.object(
        hass.config_entries,
        "async_reload",
        new_callable=AsyncMock,
    ) as mock_reload:
        await async_reload_entry(hass, entry)

    mock_reload.assert_called_once_with("test_entry_id")
