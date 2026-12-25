"""Support for ZHA valves."""

from typing import override

from homeassistant.components.valve import (
    ValveDeviceClass,
    ValveEntity,
    ValveEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import ZHASupportedFeaturesEntity
from .helpers import async_setup_zha_platform, convert_zha_error_to_ha_error


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Zigbee Home Automation valve from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.VALVE, ZHAValve
    )


class ZHAValve(ZHASupportedFeaturesEntity, ValveEntity):
    """Representation of a ZHA valve."""

    _supported_features_type = ValveEntityFeature

    @override
    def _update_capability_attrs(self) -> None:
        """Re-derive capability attributes from the cached state."""
        super()._update_capability_attrs()

        device_class = self._zha_state.device_class
        self._attr_device_class = (
            ValveDeviceClass(device_class) if device_class is not None else None
        )
        self._attr_reports_position = self._zha_state.reports_position

    @property
    @override
    def current_valve_position(self) -> int | None:
        """Return the current position of the valve."""
        return self._zha_state.current_position

    @property
    @override
    def is_opening(self) -> bool | None:
        """Return if the valve is opening."""
        return self._zha_state.is_opening

    @property
    @override
    def is_closing(self) -> bool | None:
        """Return if the valve is closing."""
        return self._zha_state.is_closing

    @property
    @override
    def is_closed(self) -> bool | None:
        """Return if the valve is closed."""
        return self._zha_state.is_closed

    @convert_zha_error_to_ha_error()
    @override
    async def async_open_valve(self) -> None:
        """Open the valve."""
        await self.entity_data.entity.async_open_valve()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_close_valve(self) -> None:
        """Close the valve."""
        await self.entity_data.entity.async_close_valve()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_set_valve_position(self, position: int) -> None:
        """Move the valve to a specific position."""
        await self.entity_data.entity.async_set_valve_position(position=position)
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_stop_valve(self) -> None:
        """Stop the valve."""
        await self.entity_data.entity.async_stop_valve()
        self.async_write_ha_state()
