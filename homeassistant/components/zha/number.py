"""Support for ZHA AnalogOutput cluster."""

from typing import Any, override

from homeassistant.components.number import NumberDeviceClass, NumberMode, RestoreNumber
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import ZHAEntity
from .helpers import EntityData, async_setup_zha_platform, convert_zha_error_to_ha_error


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Zigbee Home Automation Analog Output from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.NUMBER, ZhaNumber
    )


class ZhaNumber(ZHAEntity, RestoreNumber):
    """Representation of a ZHA Number entity."""

    def __init__(self, entity_data: EntityData, **kwargs: Any) -> None:
        """Initialize the ZHA number entity."""
        super().__init__(entity_data, **kwargs)
        entity = entity_data.entity
        if entity.device_class is not None:
            self._attr_device_class = NumberDeviceClass(entity.device_class)

    @override
    def _update_capability_attrs(self) -> None:
        """Re-derive capability attributes from the cached state."""
        state = self._zha_state
        self._attr_mode = NumberMode(state.mode)
        self._attr_native_min_value = state.native_min_value
        self._attr_native_max_value = state.native_max_value
        self._attr_native_step = state.native_step
        self._attr_native_unit_of_measurement = state.native_unit_of_measurement

    @property
    @override
    def native_value(self) -> float | None:
        """Return the current value."""
        return self._zha_state.native_value

    @convert_zha_error_to_ha_error()
    @override
    async def async_set_native_value(self, value: float) -> None:
        """Update the current value from HA."""
        await self.entity_data.entity.async_set_native_value(value=value)
        self.async_write_ha_state()
