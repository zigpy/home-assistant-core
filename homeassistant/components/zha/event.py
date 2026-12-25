"""Events on Zigbee Home Automation networks."""

from typing import override

from zha.application.platforms.event import EntityEventTriggeredEvent

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import ZHAEntity
from .helpers import async_setup_zha_platform


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Zigbee Home Automation event from config entry."""
    async_setup_zha_platform(
        hass, config_entry, async_add_entities, Platform.EVENT, ZHAEvent
    )


class ZHAEvent(ZHAEntity, EventEntity):
    """ZHA event."""

    @override
    def _update_capability_attrs(self) -> None:
        """Re-derive capability attributes from the cached state."""
        super()._update_capability_attrs()

        device_class = self._zha_state.device_class
        self._attr_device_class = (
            EventDeviceClass(device_class) if device_class is not None else None
        )
        self._attr_event_types = self._zha_state.event_types

    @override
    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._unsubs.append(
            self.entity_data.entity.on_event(
                EntityEventTriggeredEvent.event, self._handle_entity_events
            )
        )

    @callback
    def _handle_entity_events(self, data: EntityEventTriggeredEvent) -> None:
        """Handle an event triggered by the ZHA entity."""
        self.debug("Handling event from entity: %s", data.triggered.event_type)
        self._trigger_event(data.triggered.event_type, data.triggered.event_attributes)
        self.async_write_ha_state()
