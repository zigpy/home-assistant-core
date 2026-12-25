"""Alarm control panels on Zigbee Home Automation networks."""

from typing import override

from zha.application.platforms.alarm_control_panel.const import (
    AlarmControlPanelEntityFeature as ZHAAlarmControlPanelEntityFeature,
    AlarmState as ZHAAlarmState,
)

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
    CodeFormat,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import ZHAEntity, convert_supported_features
from .helpers import async_setup_zha_platform, convert_zha_error_to_ha_error

ZHA_STATE_TO_ALARM_STATE_MAP = {
    ZHAAlarmState.DISARMED.value: AlarmControlPanelState.DISARMED,
    ZHAAlarmState.ARMED_HOME.value: AlarmControlPanelState.ARMED_HOME,
    ZHAAlarmState.ARMED_AWAY.value: AlarmControlPanelState.ARMED_AWAY,
    ZHAAlarmState.ARMED_NIGHT.value: AlarmControlPanelState.ARMED_NIGHT,
    ZHAAlarmState.ARMED_VACATION.value: AlarmControlPanelState.ARMED_VACATION,
    ZHAAlarmState.ARMED_CUSTOM_BYPASS.value: AlarmControlPanelState.ARMED_CUSTOM_BYPASS,
    ZHAAlarmState.PENDING.value: AlarmControlPanelState.PENDING,
    ZHAAlarmState.ARMING.value: AlarmControlPanelState.ARMING,
    ZHAAlarmState.DISARMING.value: AlarmControlPanelState.DISARMING,
    ZHAAlarmState.TRIGGERED.value: AlarmControlPanelState.TRIGGERED,
    ZHAAlarmState.UNKNOWN.value: None,
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Zigbee Home Automation alarm control panel from config entry."""
    async_setup_zha_platform(
        hass,
        config_entry,
        async_add_entities,
        Platform.ALARM_CONTROL_PANEL,
        ZHAAlarmControlPanel,
    )


class ZHAAlarmControlPanel(ZHAEntity, AlarmControlPanelEntity):
    """Entity for ZHA alarm control devices."""

    _attr_translation_key: str = "alarm_control_panel"
    _attr_code_format = CodeFormat.TEXT

    @override
    def _update_capability_attrs(self) -> None:
        """Re-derive capability attributes from the cached state."""
        # The state of the ZHA library's alarm control panel has them as an integer
        self._attr_supported_features = convert_supported_features(
            ZHAAlarmControlPanelEntityFeature(self._zha_state.supported_features),
            AlarmControlPanelEntityFeature,
        )

    @property
    @override
    def code_arm_required(self) -> bool:
        """Whether the code is required for arm actions."""
        return self._zha_state.code_arm_required

    @convert_zha_error_to_ha_error()
    @override
    async def async_alarm_disarm(self, code: str | None = None) -> None:
        """Send disarm command."""
        await self.entity_data.entity.async_alarm_disarm(code)
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_alarm_arm_home(self, code: str | None = None) -> None:
        """Send arm home command."""
        await self.entity_data.entity.async_alarm_arm_home(code)
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_alarm_arm_away(self, code: str | None = None) -> None:
        """Send arm away command."""
        await self.entity_data.entity.async_alarm_arm_away(code)
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_alarm_arm_night(self, code: str | None = None) -> None:
        """Send arm night command."""
        await self.entity_data.entity.async_alarm_arm_night(code)
        self.async_write_ha_state()

    @convert_zha_error_to_ha_error()
    @override
    async def async_alarm_trigger(self, code: str | None = None) -> None:
        """Send alarm trigger command."""
        await self.entity_data.entity.async_alarm_trigger(code)
        self.async_write_ha_state()

    @property
    @override
    def alarm_state(self) -> AlarmControlPanelState | None:
        """Return the state of the entity."""
        return ZHA_STATE_TO_ALARM_STATE_MAP.get(self._zha_state.alarm_state)
