"""Support for ZHA button."""

from typing import override

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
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
    """Set up the Zigbee Home Automation button from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.BUTTON, ZHAButton
    )


class ZHAButton(ZHAEntity, ButtonEntity):
    """Defines a ZHA button."""

    def __init__(self, entity_data: EntityData) -> None:
        """Initialize the ZHA binary sensor."""
        super().__init__(entity_data)
        if self._zha_state.device_class is not None:
            self._attr_device_class = ButtonDeviceClass(self._zha_state.device_class)

    @convert_zha_error_to_ha_error()
    @override
    async def async_press(self) -> None:
        """Send out a update command."""
        await self.entity_data.entity.async_press()
