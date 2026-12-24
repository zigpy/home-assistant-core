"""Tests for the diagnostics data provided by the ESPHome integration."""

from collections.abc import Callable, Coroutine
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.diagnostics import (
    get_diagnostics_for_config_entry,
    get_diagnostics_for_device,
)
from pytest_homeassistant.typing import ClientSessionGenerator
from syrupy.assertion import SnapshotAssertion
from syrupy.filters import props
from zigpy.device import ZigbeeDevice
from zigpy.profiles import zha
from zigpy.state import Key
from zigpy.types import EUI64, NWK, KeyData
from zigpy.zcl.clusters import security

from homeassistant.components.diagnostics import REDACTED
from homeassistant.components.zha.helpers import (
    ZHADeviceProxy,
    ZHAGatewayProxy,
    get_zha_gateway,
    get_zha_gateway_proxy,
)
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .conftest import (
    FIXTURE_GRP_WITH_ENTITIES_ID,
    FIXTURE_GRP_WITH_ENTITIES_NAME,
    SIG_EP_INPUT,
    SIG_EP_OUTPUT,
    SIG_EP_PROFILE,
    SIG_EP_TYPE,
)


@pytest.fixture(autouse=True)
def required_platforms_only():
    """Only set up required platform and base platforms."""
    with patch(
        "homeassistant.components.zha.PLATFORMS", (Platform.ALARM_CONTROL_PANEL,)
    ):
        yield


async def test_diagnostics_for_config_entry(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    config_entry: MockConfigEntry,
    setup_zha: Callable[..., Coroutine[None]],
    zigpy_device_mock: Callable[..., ZigbeeDevice],
    snapshot: SnapshotAssertion,
) -> None:
    """Test diagnostics for config entry."""

    # Blocked devices are IEEE addresses, so they're redacted
    await setup_zha({"zigpy_config": {"blocked_devices": ["aa:bb:cc:dd:ee:ff:00:11"]}})
    gateway = get_zha_gateway(hass)

    zigpy_device = zigpy_device_mock(
        {
            1: {
                SIG_EP_INPUT: [security.IasAce.cluster_id, security.IasZone.cluster_id],
                SIG_EP_OUTPUT: [],
                SIG_EP_TYPE: zha.DeviceType.IAS_ANCILLARY_CONTROL,
                SIG_EP_PROFILE: zha.PROFILE_ID,
            }
        },
        ieee="01:2d:6f:00:0a:90:69:e8",
        node_descriptor=b"\x02@\x8c\x02\x10RR\x00\x00\x00R\x00\x00",
    )

    gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zigpy_device)
    await hass.async_block_till_done(wait_background_tasks=True)

    scan = {c: c for c in range(11, 26 + 1)}

    gateway.application_controller.energy_scan.side_effect = None
    gateway.application_controller.energy_scan.return_value = scan
    gateway.application_controller.state.network_info.nwk_addresses = {
        EUI64.convert("11:22:33:44:55:66:77:88"): NWK(0x1234)
    }

    diagnostics_data = await get_diagnostics_for_config_entry(
        hass, hass_client, config_entry
    )

    assert diagnostics_data == snapshot(
        exclude=props("created_at", "modified_at", "entry_id", "versions")
    )


async def test_diagnostics_for_config_entry_redacts_keys(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    config_entry: MockConfigEntry,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test the network's keys are redacted from the config entry diagnostics."""
    await setup_zha(
        {
            "zigpy_config": {
                "network": {
                    "channel": 20,
                    "key": list(range(16)),
                    "tc_link_key": list(range(16, 32)),
                }
            }
        }
    )
    app = get_zha_gateway(hass).application_controller
    app.energy_scan.side_effect = None
    app.energy_scan.return_value = {c: c for c in range(11, 26 + 1)}

    network_info = app.state.network_info
    network_info.tc_link_key = Key(key=KeyData(range(16, 32)))
    network_info.key_table = [
        Key(
            key=KeyData(range(32, 48)),
            partner_ieee=EUI64.convert("11:22:33:44:55:66:77:88"),
        )
    ]
    network_info.stack_specific = {
        "ezsp": {"hashed_tclk": bytes(range(48, 64)).hex()},
        "zstack": {"tclk_seed": bytes(range(64, 80)).hex()},
    }

    diagnostics_data = await get_diagnostics_for_config_entry(
        hass, hass_client, config_entry
    )

    assert diagnostics_data["config"]["zigpy_config"] == {
        "network": {"channel": 20, "key": REDACTED, "tc_link_key": REDACTED}
    }
    network_info_data = diagnostics_data["application_state"]["network_info"]
    assert network_info_data["network_key"] == REDACTED
    assert network_info_data["tc_link_key"] == REDACTED
    assert network_info_data["key_table"] == REDACTED
    assert network_info_data["stack_specific"] == {
        "ezsp": {"hashed_tclk": REDACTED},
        "zstack": {"tclk_seed": REDACTED},
    }


async def test_diagnostics_for_device(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    device_registry: dr.DeviceRegistry,
    config_entry: MockConfigEntry,
    setup_zha: Callable[..., Coroutine[None]],
    zigpy_device_mock: Callable[..., ZigbeeDevice],
    snapshot: SnapshotAssertion,
) -> None:
    """Test diagnostics for device."""
    await setup_zha()
    gateway = get_zha_gateway(hass)
    gateway_proxy: ZHAGatewayProxy = get_zha_gateway_proxy(hass)

    zigpy_device = zigpy_device_mock(
        {
            1: {
                SIG_EP_INPUT: [security.IasZone.cluster_id],
                SIG_EP_OUTPUT: [security.IasAce.cluster_id],
                SIG_EP_TYPE: zha.DeviceType.IAS_ANCILLARY_CONTROL,
                SIG_EP_PROFILE: zha.PROFILE_ID,
            }
        },
        ieee="01:2d:6f:00:0a:90:69:e8",
        node_descriptor=b"\x02@\x8c\x02\x10RR\x00\x00\x00R\x00\x00",
    )

    gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zigpy_device)
    await hass.async_block_till_done(wait_background_tasks=True)

    zha_device_proxy: ZHADeviceProxy = gateway_proxy.get_device_proxy(zigpy_device.ieee)

    # add known unsupported attributes with id and name
    zha_device_proxy.device.device.endpoints[1].ias_zone.add_unsupported_attribute(
        security.IasZone.AttributeDefs.num_zone_sensitivity_levels_supported
    )

    zha_device_proxy.device.device.endpoints[1].ias_zone.add_unsupported_attribute(
        security.IasZone.AttributeDefs.current_zone_sensitivity_level
    )

    device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device_proxy.device.ieee)), config_entry.entry_id
    )
    assert device
    diagnostics_data = await get_diagnostics_for_device(
        hass, hass_client, config_entry, device
    )

    assert diagnostics_data == snapshot(exclude=props("device_reg_id", "last_seen"))


@pytest.mark.usefixtures("zigpy_app_controller_with_group")
async def test_diagnostics_for_group_device(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    device_registry: dr.DeviceRegistry,
    config_entry: MockConfigEntry,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test diagnostics for a ZHA group device."""
    await setup_zha()
    gateway_proxy: ZHAGatewayProxy = get_zha_gateway_proxy(hass)
    group_proxy = gateway_proxy.group_proxies[FIXTURE_GRP_WITH_ENTITIES_ID]
    assert group_proxy.device_id is not None

    device = device_registry.async_get(group_proxy.device_id)
    assert device

    diagnostics_data = await get_diagnostics_for_device(
        hass, hass_client, config_entry, device
    )

    assert diagnostics_data["name"] == FIXTURE_GRP_WITH_ENTITIES_NAME
    assert diagnostics_data["group_id"] == FIXTURE_GRP_WITH_ENTITIES_ID
    assert len(diagnostics_data["members"]) == 2
    for member in diagnostics_data["members"]:
        assert member["device"]["ieee"] == REDACTED
