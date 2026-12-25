"""Switches on Zigbee Home Automation networks."""

from typing import Any, override

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import ZHAEntity
from .helpers import async_setup_zha_platform, convert_zha_error_to_ha_error


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Zigbee Home Automation switch from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.SWITCH, Switch
    )


class Switch(ZHAEntity, SwitchEntity):
    """ZHA switch."""

    @property
    @override
    def is_on(self) -> bool:
        """Return if the switch is on based on the statemachine."""
        return self._zha_state.is_on

    @convert_zha_error_to_ha_error()
    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the entity on."""
        await self.entity_data.entity.async_turn_on()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the entity off."""
        await self.entity_data.entity.async_turn_off()
        self.async_write_ha_state()
