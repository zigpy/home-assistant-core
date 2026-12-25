"""Support for ZHA covers."""

from typing import Any, override

from zha.application.platforms.cover import Shade as ZhaShade

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
    CoverServiceArgument,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import ZHASupportedFeaturesEntity
from .helpers import async_setup_zha_platform, convert_zha_error_to_ha_error


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Zigbee Home Automation cover from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.COVER, ZhaCover
    )


class ZhaCover(ZHASupportedFeaturesEntity, CoverEntity):
    """Representation of a ZHA cover."""

    _supported_features_type = CoverEntityFeature

    @override
    def _update_capability_attrs(self) -> None:
        """Re-derive capability attributes from the cached state."""
        super()._update_capability_attrs()

        device_class = self._zha_state.device_class
        self._attr_device_class = (
            CoverDeviceClass(device_class) if device_class is not None else None
        )

    @property
    @override
    def is_closed(self) -> bool | None:
        """Return True if the cover is closed."""
        return self._zha_state.is_closed

    @property
    @override
    def is_opening(self) -> bool:
        """Return if the cover is opening or not."""
        return self._zha_state.is_opening

    @property
    @override
    def is_closing(self) -> bool:
        """Return if the cover is closing or not."""
        return self._zha_state.is_closing

    @property
    @override
    def current_cover_position(self) -> int | None:
        """Return the current position of ZHA cover."""
        return self._zha_state.current_position

    @property
    @override
    def current_cover_tilt_position(self) -> int | None:
        """Return the current tilt position of the cover."""
        return self._zha_state.current_tilt_position

    @convert_zha_error_to_ha_error()
    @override
    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open the cover."""
        await self.entity_data.entity.async_open_cover()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_open_cover_tilt(self, **kwargs: Any) -> None:
        """Open the cover tilt."""
        await self.entity_data.entity.async_open_cover_tilt()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close the cover."""
        await self.entity_data.entity.async_close_cover()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_close_cover_tilt(self, **kwargs: Any) -> None:
        """Close the cover tilt."""
        await self.entity_data.entity.async_close_cover_tilt()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_set_cover_position(self, **kwargs: Any) -> None:
        """Move the cover to a specific position."""
        await self.entity_data.entity.async_set_cover_position(
            position=kwargs.get(CoverServiceArgument.POSITION)
        )
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_set_cover_tilt_position(self, **kwargs: Any) -> None:
        """Move the cover tilt to a specific position."""
        await self.entity_data.entity.async_set_cover_tilt_position(
            tilt_position=kwargs.get(CoverServiceArgument.TILT_POSITION)
        )
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Stop the cover."""
        await self.entity_data.entity.async_stop_cover()
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_stop_cover_tilt(self, **kwargs: Any) -> None:
        """Stop the cover tilt."""
        await self.entity_data.entity.async_stop_cover_tilt()
        self.async_write_ha_state()

    @callback
    @override
    def restore_external_state_attributes(self, state: State) -> None:
        """Restore entity state."""

        # Shades are a subtype of cover that do not need external state restored
        if isinstance(self.entity_data.entity, ZhaShade):
            return

        # Same as `light`, some entity state is not derived from ZCL attributes
        self.entity_data.entity.restore_external_state_attributes(state=state.state)
