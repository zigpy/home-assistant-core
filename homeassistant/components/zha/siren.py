"""Support for ZHA sirens."""

from typing import Any, override

from zha.application.platforms.siren import WarningMode

from homeassistant.components.siren import (
    SirenEntity,
    SirenEntityFeature,
    SirenServiceArgument,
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
    """Set up the Zigbee Home Automation siren from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.SIREN, ZHASiren
    )


class ZHASiren(ZHASupportedFeaturesEntity, SirenEntity):
    """Representation of a ZHA siren."""

    _supported_features_type = SirenEntityFeature
    _attr_available_tones: list[int | str] | dict[int, str] | None = {
        WarningMode.Burglar: "Burglar",
        WarningMode.Fire: "Fire",
        WarningMode.Emergency: "Emergency",
        WarningMode.Police_Panic: "Police Panic",
        WarningMode.Fire_Panic: "Fire Panic",
        WarningMode.Emergency_Panic: "Emergency Panic",
    }

    @property
    @override
    def is_on(self) -> bool:
        """Return True if entity is on."""
        return self._zha_state.is_on

    @convert_zha_error_to_ha_error()
    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on siren."""
        await self.entity_data.entity.async_turn_on(
            duration=kwargs.get(SirenServiceArgument.DURATION),
            tone=kwargs.get(SirenServiceArgument.TONE),
            volume_level=kwargs.get(SirenServiceArgument.VOLUME_LEVEL),
        )
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off siren."""
        await self.entity_data.entity.async_turn_off()
        self.async_write_ha_state()
