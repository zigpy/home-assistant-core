"""Fans on Zigbee Home Automation networks."""

from typing import Any, override

from homeassistant.components.fan import FanEntity, FanEntityFeature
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
    """Set up the Zigbee Home Automation fan from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.FAN, ZhaFan
    )


class ZhaFan(FanEntity, ZHASupportedFeaturesEntity):
    """Representation of a ZHA fan."""

    _supported_features_type = FanEntityFeature
    _attr_translation_key: str = "fan"

    @property
    @override
    def preset_mode(self) -> str | None:
        """Return the current preset mode."""
        return self._zha_state.preset_mode

    @property
    @override
    def preset_modes(self) -> list[str]:
        """Return the available preset modes."""
        return self._zha_state.preset_modes

    @property
    @override
    def speed_count(self) -> int:
        """Return the number of speeds the fan supports."""
        return self._zha_state.speed_count

    @convert_zha_error_to_ha_error()
    @override
    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn the entity on."""
        await self.entity_data.entity.async_turn_on(
            percentage=percentage, preset_mode=preset_mode
        )
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the entity off."""
        await self.entity_data.entity.async_turn_off()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_set_percentage(self, percentage: int) -> None:
        """Set the speed percentage of the fan."""
        await self.entity_data.entity.async_set_percentage(percentage=percentage)
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set the preset mode for the fan."""
        await self.entity_data.entity.async_set_preset_mode(preset_mode=preset_mode)
        self.async_write_ha_state()

    @property
    @override
    def percentage(self) -> int | None:
        """Return the current speed percentage."""
        return self._zha_state.percentage
