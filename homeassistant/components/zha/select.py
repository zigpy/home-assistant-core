"""Support for ZHA controls using the select platform."""

from typing import override

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import ZHAEntity
from .helpers import async_setup_zha_platform, convert_zha_error_to_ha_error


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Zigbee Home Automation siren from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.SELECT, ZHAEnumSelectEntity
    )


class ZHAEnumSelectEntity(ZHAEntity, SelectEntity):
    """Representation of a ZHA select entity."""

    @override
    def _update_capability_attrs(self) -> None:
        """Re-derive capability attributes from the cached state."""
        self._attr_options = self._zha_state.options

    @property
    @override
    def current_option(self) -> str | None:
        """Return the selected entity option to represent the entity state."""
        return self._zha_state.current_option

    @convert_zha_error_to_ha_error()
    @override
    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        await self.entity_data.entity.async_select_option(option=option)
        self.async_write_ha_state()

    @callback
    @override
    def restore_external_state_attributes(self, state: State) -> None:
        """Restore entity state."""
        if state.state and state.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            self.entity_data.entity.restore_external_state_attributes(
                state=state.state,
            )
