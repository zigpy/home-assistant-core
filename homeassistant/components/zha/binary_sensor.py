"""Binary sensors on Zigbee Home Automation networks."""

from typing import override

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import ZHAEntity
from .helpers import EntityData, async_setup_zha_platform


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Zigbee Home Automation binary sensor from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.BINARY_SENSOR, BinarySensor
    )


class BinarySensor(ZHAEntity, BinarySensorEntity):
    """ZHA BinarySensor."""

    def __init__(self, entity_data: EntityData) -> None:
        """Initialize the ZHA binary sensor."""
        super().__init__(entity_data)
        if self._zha_state.device_class is not None:
            self._attr_device_class = BinarySensorDeviceClass(
                self._zha_state.device_class
            )

    @property
    @override
    def is_on(self) -> bool:
        """Return True if the switch is on based on the state machine."""
        return self._zha_state.is_on
