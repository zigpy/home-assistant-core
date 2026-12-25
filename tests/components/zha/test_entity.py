"""Test ZHA entities."""

from collections.abc import Callable, Coroutine
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry
from zigpy.application import ControllerApplication
from zigpy.device import ZigbeeDevice
from zigpy.profiles import zha
from zigpy.zcl.clusters import general

from homeassistant.components.zha.const import DOMAIN
from homeassistant.components.zha.helpers import get_zha_gateway, get_zha_gateway_proxy
from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .common import find_entity_id
from .conftest import (
    FIXTURE_GRP_WITH_ENTITIES_ID,
    FIXTURE_GRP_WITH_ENTITIES_NAME,
    SIG_EP_INPUT,
    SIG_EP_OUTPUT,
    SIG_EP_PROFILE,
    SIG_EP_TYPE,
)


async def test_device_registry_via_device(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    setup_zha: Callable[..., Coroutine[None]],
    zigpy_device_mock: Callable[..., ZigbeeDevice],
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test a ZHA device links to the coordinator device via via_device_id."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = zigpy_device_mock(
        {
            1: {
                SIG_EP_INPUT: [general.Basic.cluster_id],
                SIG_EP_OUTPUT: [],
                SIG_EP_TYPE: zha.DeviceType.ON_OFF_SWITCH,
                SIG_EP_PROFILE: zha.PROFILE_ID,
            }
        },
    )

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zigpy_device)
    await hass.async_block_till_done(wait_background_tasks=True)

    coordinator_device = device_registry.async_get_device_by_identifier(
        (DOMAIN, str(gateway.state.node_info.ieee)), config_entry.entry_id
    )
    assert coordinator_device is not None
    # The coordinator itself is not linked to a via device
    assert coordinator_device.via_device_id is None

    reg_device = device_registry.async_get_device_by_identifier(
        (DOMAIN, str(zha_device.ieee)), config_entry.entry_id
    )
    assert reg_device is not None
    assert reg_device.via_device_id == coordinator_device.id


async def test_device_registry_via_device_without_entities(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    setup_zha: Callable[..., Coroutine[None]],
    zigpy_device_mock: Callable[..., ZigbeeDevice],
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test a ZHA device without entities links to the coordinator device."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = zigpy_device_mock(
        {
            1: {
                SIG_EP_INPUT: [],
                SIG_EP_OUTPUT: [],
                SIG_EP_TYPE: zha.DeviceType.ON_OFF_SWITCH,
                SIG_EP_PROFILE: zha.PROFILE_ID,
            }
        },
        ieee="11:22:33:44:55:66:77:88",
    )

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zigpy_device)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert not zha_device.platform_entities

    coordinator_device = device_registry.async_get_device_by_identifier(
        (DOMAIN, str(gateway.state.node_info.ieee)), config_entry.entry_id
    )
    assert coordinator_device is not None

    reg_device = device_registry.async_get_device_by_identifier(
        (DOMAIN, str(zha_device.ieee)), config_entry.entry_id
    )
    assert reg_device is not None
    assert reg_device.via_device_id == coordinator_device.id


@pytest.mark.usefixtures("zigpy_app_controller_with_group")
async def test_group_entity_name_and_device_info(
    hass: HomeAssistant,
    setup_zha: Callable[..., Coroutine[Any, Any, None]],
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test that group entities use group device info and return None for name."""
    await setup_zha()

    gateway_proxy = get_zha_gateway_proxy(hass)
    group_proxy = gateway_proxy.group_proxies[FIXTURE_GRP_WITH_ENTITIES_ID]
    assert group_proxy.device_id is not None

    # Find the group entity
    entity_entries = er.async_entries_for_device(
        entity_registry, group_proxy.device_id, include_disabled_entities=True
    )
    assert len(entity_entries) > 0

    # The entity should use the group device name (friendly name = group name)
    entity = hass.states.get(entity_entries[0].entity_id)
    assert entity is not None
    assert entity.name == FIXTURE_GRP_WITH_ENTITIES_NAME

    # Verify device info points to the group device
    device = device_registry.async_get(group_proxy.device_id)
    assert device is not None
    config_entry_id = gateway_proxy.config_entry.entry_id
    expected_identifier = (
        f"{config_entry_id}_group_0x{FIXTURE_GRP_WITH_ENTITIES_ID:04x}"
    )
    assert group_proxy.device_identifier == expected_identifier
    assert ("zha", expected_identifier) in device.identifiers
    assert device.manufacturer == "Zigbee"
    assert device.model == "Group"
    assert device.entry_type == dr.DeviceEntryType.SERVICE


@pytest.fixture
def joined_switch(
    zigpy_app_controller: ControllerApplication,
    zigpy_device_mock: Callable[..., ZigbeeDevice],
) -> ZigbeeDevice:
    """Return a switch that is on the network before ZHA is set up."""
    zigpy_device = zigpy_device_mock(
        {
            1: {
                SIG_EP_INPUT: [general.Basic.cluster_id, general.OnOff.cluster_id],
                SIG_EP_OUTPUT: [],
                SIG_EP_TYPE: zha.DeviceType.ON_OFF_SWITCH,
                SIG_EP_PROFILE: zha.PROFILE_ID,
            }
        },
    )
    zigpy_app_controller.devices[zigpy_device.ieee] = zigpy_device
    return zigpy_device


async def test_entity_availability(
    hass: HomeAssistant,
    setup_zha: Callable[..., Coroutine[None]],
    joined_switch: ZigbeeDevice,
) -> None:
    """Test entities follow the availability of their ZHA device."""
    await setup_zha()
    device_proxy = get_zha_gateway_proxy(hass).get_device_proxy(joined_switch.ieee)
    entity_id = find_entity_id(Platform.SWITCH, device_proxy, hass)

    for available, state in (
        (True, STATE_OFF),
        (False, STATE_UNAVAILABLE),
        (True, STATE_OFF),
    ):
        device_proxy.device.update_available(available)
        await hass.async_block_till_done()
        assert hass.states.get(entity_id).state == state


async def test_disabled_entities(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    setup_zha: Callable[..., Coroutine[None]],
    joined_switch: ZigbeeDevice,
) -> None:
    """Test disabled entities are also disabled in ZHA, so it doesn't poll them."""
    unique_ids = {
        # Disabled by ZHA by default
        Platform.SENSOR: f"{joined_switch.ieee}-1-0-rssi",
        # Disabled by the user below
        Platform.SWITCH: f"{joined_switch.ieee}-1-6",
    }

    def zha_entities_enabled() -> list[bool]:
        device = get_zha_gateway(hass).devices[joined_switch.ieee]
        return [device.platform_entities[key].enabled for key in unique_ids.items()]

    await setup_zha()
    sensor_id, switch_id = (
        entity_registry.async_get_entity_id(platform, DOMAIN, unique_id)
        for platform, unique_id in unique_ids.items()
    )
    assert (
        entity_registry.async_get(sensor_id).disabled_by
        is er.RegistryEntryDisabler.INTEGRATION
    )
    assert zha_entities_enabled() == [False, True]

    entity_registry.async_update_entity(
        switch_id, disabled_by=er.RegistryEntryDisabler.USER
    )
    await hass.async_block_till_done()
    assert zha_entities_enabled() == [False, False]

    # The registry entries exist already, so nothing in the registry changes
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert zha_entities_enabled() == [False, False]
