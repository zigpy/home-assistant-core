"""ZHA device automation trigger tests."""

from collections.abc import Callable, Coroutine
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, async_get_device_automations
from zha.application.const import ATTR_ENDPOINT_ID, RadioType
from zha.quirks import DEVICE_REGISTRY
from zigpy.application import ControllerApplication
from zigpy.config import CONF_DEVICE, CONF_DEVICE_PATH
from zigpy.device import ZigbeeDevice as ZigpyDevice
import zigpy.profiles.zha
import zigpy.types

from homeassistant.components import automation
from homeassistant.components.device_automation import (
    DeviceAutomationType,
    InvalidDeviceAutomationConfig,
)
from homeassistant.components.homeassistant_hardware.helpers import (
    async_register_firmware_update_in_progress,
)
from homeassistant.components.zha.helpers import (
    get_zha_data,
    get_zha_gateway,
    get_zha_gateway_proxy,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component

from .conftest import FIXTURE_GRP_WITH_ENTITIES_ID

ON = 1
OFF = 0
SHAKEN = "device_shaken"
COMMAND = "command"
COMMAND_SHAKE = "shake"
COMMAND_HOLD = "hold"
COMMAND_SINGLE = "single"
COMMAND_DOUBLE = "double"
DOUBLE_PRESS = "remote_button_double_press"
SHORT_PRESS = "remote_button_short_press"
LONG_PRESS = "remote_button_long_press"
LONG_RELEASE = "remote_button_long_release"


@pytest.fixture(autouse=True)
def sensor_platforms_only():
    """Only set up the sensor platform and required base platforms to speed up tests."""
    with patch("homeassistant.components.zha.PLATFORMS", (Platform.SENSOR,)):
        yield


def _same_lists(list_a, list_b):
    if len(list_a) != len(list_b):
        return False

    return all(item in list_b for item in list_a)


async def test_triggers(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test ZHA device triggers."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = ZigpyDevice(
        application=gateway.application_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )
    zigpy_device.device_automation_triggers = {
        (SHAKEN, SHAKEN): {COMMAND: COMMAND_SHAKE},
        (DOUBLE_PRESS, DOUBLE_PRESS): {COMMAND: COMMAND_DOUBLE},
        (SHORT_PRESS, SHORT_PRESS): {COMMAND: COMMAND_SINGLE},
        (LONG_PRESS, LONG_PRESS): {COMMAND: COMMAND_HOLD},
        (LONG_RELEASE, LONG_RELEASE): {COMMAND: COMMAND_HOLD},
    }

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zha_device.device)
    await hass.async_block_till_done(wait_background_tasks=True)

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device.ieee)),
        hass.config_entries.async_entries("zha")[0].entry_id,
    )

    triggers = await async_get_device_automations(
        hass, DeviceAutomationType.TRIGGER, reg_device.id
    )

    expected_triggers = [
        {
            "device_id": reg_device.id,
            "domain": "zha",
            "platform": "device",
            "type": "device_offline",
            "subtype": "device_offline",
            "metadata": {},
        },
        {
            "device_id": reg_device.id,
            "domain": "zha",
            "platform": "device",
            "type": SHAKEN,
            "subtype": SHAKEN,
            "metadata": {},
        },
        {
            "device_id": reg_device.id,
            "domain": "zha",
            "platform": "device",
            "type": DOUBLE_PRESS,
            "subtype": DOUBLE_PRESS,
            "metadata": {},
        },
        {
            "device_id": reg_device.id,
            "domain": "zha",
            "platform": "device",
            "type": SHORT_PRESS,
            "subtype": SHORT_PRESS,
            "metadata": {},
        },
        {
            "device_id": reg_device.id,
            "domain": "zha",
            "platform": "device",
            "type": LONG_PRESS,
            "subtype": LONG_PRESS,
            "metadata": {},
        },
        {
            "device_id": reg_device.id,
            "domain": "zha",
            "platform": "device",
            "type": LONG_RELEASE,
            "subtype": LONG_RELEASE,
            "metadata": {},
        },
    ]
    assert _same_lists(triggers, expected_triggers)


async def test_no_triggers(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test ZHA device with no triggers."""
    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = ZigpyDevice(
        application=gateway.application_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )
    zigpy_device.device_automation_triggers = {}

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zha_device.device)
    await hass.async_block_till_done(wait_background_tasks=True)

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device.ieee)),
        hass.config_entries.async_entries("zha")[0].entry_id,
    )

    triggers = await async_get_device_automations(
        hass, DeviceAutomationType.TRIGGER, reg_device.id
    )
    assert triggers == [
        {
            "device_id": reg_device.id,
            "domain": "zha",
            "platform": "device",
            "type": "device_offline",
            "subtype": "device_offline",
            "metadata": {},
        }
    ]


@pytest.mark.usefixtures("zigpy_app_controller_with_group")
async def test_get_triggers_group_device(
    hass: HomeAssistant,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test that ZHA group devices expose no ZHA device triggers."""
    await setup_zha()

    group_proxy = get_zha_gateway_proxy(hass).group_proxies[
        FIXTURE_GRP_WITH_ENTITIES_ID
    ]
    assert group_proxy.device_id is not None

    triggers = await async_get_device_automations(
        hass, DeviceAutomationType.TRIGGER, group_proxy.device_id
    )
    assert not [trigger for trigger in triggers if trigger["domain"] == "zha"]


async def test_if_fires_on_event(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    service_calls: list[ServiceCall],
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test for remote triggers firing."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = ZigpyDevice(
        application=gateway.application_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )
    ep = zigpy_device.add_endpoint(1)
    ep.add_output_cluster(0x0006)
    ep.profile_id = zigpy.profiles.zha.PROFILE_ID

    zigpy_device.device_automation_triggers = {
        (SHAKEN, SHAKEN): {COMMAND: COMMAND_SHAKE},
        (DOUBLE_PRESS, DOUBLE_PRESS): {COMMAND: COMMAND_DOUBLE},
        (SHORT_PRESS, SHORT_PRESS): {COMMAND: COMMAND_SINGLE, ATTR_ENDPOINT_ID: 1},
        (LONG_PRESS, LONG_PRESS): {COMMAND: COMMAND_HOLD},
        (LONG_RELEASE, LONG_RELEASE): {COMMAND: COMMAND_HOLD},
    }

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zha_device.device)
    await hass.async_block_till_done(wait_background_tasks=True)

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device.ieee)),
        hass.config_entries.async_entries("zha")[0].entry_id,
    )

    assert await async_setup_component(
        hass,
        automation.DOMAIN,
        {
            automation.DOMAIN: [
                {
                    "trigger": {
                        "device_id": reg_device.id,
                        "domain": "zha",
                        "platform": "device",
                        "type": SHORT_PRESS,
                        "subtype": SHORT_PRESS,
                    },
                    "action": {
                        "service": "test.automation",
                        "data": {"message": "service called"},
                    },
                }
            ]
        },
    )

    await hass.async_block_till_done()

    zha_device.emit_zha_event(
        {
            "unique_id": f"{zha_device.ieee}:1:0x0006",
            "endpoint_id": 1,
            "cluster_id": 0x0006,
            "command": COMMAND_SINGLE,
            "args": [],
            "params": {},
        },
    )
    await hass.async_block_till_done()

    assert len(service_calls) == 1
    assert service_calls[0].data["message"] == "service called"


async def test_device_offline_fires(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    service_calls: list[ServiceCall],
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test for device offline triggers firing."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = ZigpyDevice(
        application=gateway.application_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zha_device.device)
    await hass.async_block_till_done(wait_background_tasks=True)

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device.ieee)),
        hass.config_entries.async_entries("zha")[0].entry_id,
    )

    assert await async_setup_component(
        hass,
        automation.DOMAIN,
        {
            automation.DOMAIN: [
                {
                    "trigger": {
                        "device_id": reg_device.id,
                        "domain": "zha",
                        "platform": "device",
                        "type": "device_offline",
                        "subtype": "device_offline",
                    },
                    "action": {
                        "service": "test.automation",
                        "data": {"message": "service called"},
                    },
                }
            ]
        },
    )

    assert zha_device.available is True
    zha_device.available = False
    zha_device.emit_zha_event({"device_event_type": "device_offline"})
    await hass.async_block_till_done()

    assert len(service_calls) == 1
    assert service_calls[0].data["message"] == "service called"


async def test_exception_no_triggers(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    caplog: pytest.LogCaptureFixture,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test for exception when validating device triggers."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = ZigpyDevice(
        application=gateway.application_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zha_device.device)
    await hass.async_block_till_done(wait_background_tasks=True)

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device.ieee)),
        hass.config_entries.async_entries("zha")[0].entry_id,
    )

    await async_setup_component(
        hass,
        automation.DOMAIN,
        {
            automation.DOMAIN: [
                {
                    "trigger": {
                        "device_id": reg_device.id,
                        "domain": "zha",
                        "platform": "device",
                        "type": "junk",
                        "subtype": "junk",
                    },
                    "action": {
                        "service": "test.automation",
                        "data": {"message": "service called"},
                    },
                }
            ]
        },
    )
    await hass.async_block_till_done()
    assert (
        "Unnamed automation failed to setup triggers and has been disabled: "
        "device does not have trigger ('junk', 'junk')" in caplog.text
    )


async def test_exception_bad_trigger(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    caplog: pytest.LogCaptureFixture,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test for exception when validating device triggers."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = ZigpyDevice(
        application=gateway.application_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )
    zigpy_device.device_automation_triggers = {
        (SHAKEN, SHAKEN): {COMMAND: COMMAND_SHAKE},
        (DOUBLE_PRESS, DOUBLE_PRESS): {COMMAND: COMMAND_DOUBLE},
        (SHORT_PRESS, SHORT_PRESS): {COMMAND: COMMAND_SINGLE},
        (LONG_PRESS, LONG_PRESS): {COMMAND: COMMAND_HOLD},
        (LONG_RELEASE, LONG_RELEASE): {COMMAND: COMMAND_HOLD},
    }

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zha_device.device)
    await hass.async_block_till_done(wait_background_tasks=True)

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device.ieee)),
        hass.config_entries.async_entries("zha")[0].entry_id,
    )

    await async_setup_component(
        hass,
        automation.DOMAIN,
        {
            automation.DOMAIN: [
                {
                    "trigger": {
                        "device_id": reg_device.id,
                        "domain": "zha",
                        "platform": "device",
                        "type": "junk",
                        "subtype": "junk",
                    },
                    "action": {
                        "service": "test.automation",
                        "data": {"message": "service called"},
                    },
                }
            ]
        },
    )
    await hass.async_block_till_done()
    assert (
        "Unnamed automation failed to setup triggers and has been disabled: "
        "device does not have trigger ('junk', 'junk')" in caplog.text
    )


async def test_validate_trigger_config_missing_info(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test device triggers referring to a missing device."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = ZigpyDevice(
        application=gateway.application_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )
    zigpy_device.device_automation_triggers = {
        (SHAKEN, SHAKEN): {COMMAND: COMMAND_SHAKE},
        (DOUBLE_PRESS, DOUBLE_PRESS): {COMMAND: COMMAND_DOUBLE},
        (SHORT_PRESS, SHORT_PRESS): {COMMAND: COMMAND_SINGLE},
        (LONG_PRESS, LONG_PRESS): {COMMAND: COMMAND_HOLD},
        (LONG_RELEASE, LONG_RELEASE): {COMMAND: COMMAND_HOLD},
    }

    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zha_device.device)
    await hass.async_block_till_done(wait_background_tasks=True)

    # Without the cache, trigger info can't be found after the config entry is unloaded,
    # making it impossible to validate triggers
    await hass.config_entries.async_unload(config_entry.entry_id)
    get_zha_data(hass).device_trigger_cache = {}

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device.ieee)), config_entry.entry_id
    )

    assert await async_setup_component(
        hass,
        automation.DOMAIN,
        {
            automation.DOMAIN: [
                {
                    "trigger": {
                        "device_id": reg_device.id,
                        "domain": "zha",
                        "platform": "device",
                        "type": "junk",
                        "subtype": "junk",
                    },
                    "action": {
                        "service": "test.automation",
                        "data": {"message": "service called"},
                    },
                }
            ]
        },
    )

    assert "Unable to get zha device" in caplog.text

    with pytest.raises(InvalidDeviceAutomationConfig):
        await async_get_device_automations(
            hass, DeviceAutomationType.TRIGGER, reg_device.id
        )


async def test_validate_trigger_config_unloaded_bad_info(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    zigpy_app_controller: ControllerApplication,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test device triggers referring to a missing device."""

    await setup_zha()
    gateway = get_zha_gateway(hass)

    zigpy_device = ZigpyDevice(
        application=gateway.application_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )
    zigpy_device.device_automation_triggers = {
        (SHAKEN, SHAKEN): {COMMAND: COMMAND_SHAKE},
        (DOUBLE_PRESS, DOUBLE_PRESS): {COMMAND: COMMAND_DOUBLE},
        (SHORT_PRESS, SHORT_PRESS): {COMMAND: COMMAND_SINGLE},
        (LONG_PRESS, LONG_PRESS): {COMMAND: COMMAND_HOLD},
        (LONG_RELEASE, LONG_RELEASE): {COMMAND: COMMAND_HOLD},
    }

    zigpy_app_controller.devices[zigpy_device.ieee] = zigpy_device
    zha_device = gateway.get_or_create_device(zigpy_device)
    await gateway.async_device_initialized(zha_device.device)
    await hass.async_block_till_done(wait_background_tasks=True)

    # Unload the config entry to persist the device info in the cache
    await hass.config_entries.async_unload(config_entry.entry_id)

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(zha_device.ieee)), config_entry.entry_id
    )

    assert await async_setup_component(
        hass,
        automation.DOMAIN,
        {
            automation.DOMAIN: [
                {
                    "trigger": {
                        "device_id": reg_device.id,
                        "domain": "zha",
                        "platform": "device",
                        "type": "junk",
                        "subtype": "junk",
                    },
                    "action": {
                        "service": "test.automation",
                        "data": {"message": "service called"},
                    },
                }
            ]
        },
    )

    assert "Unable to find trigger" in caplog.text


async def _setup_zha_with_remote(
    device_registry: dr.DeviceRegistry,
    config_entry: MockConfigEntry,
    zigpy_app_controller: ControllerApplication,
    setup_zha: Callable[..., Coroutine[None]],
) -> dr.DeviceEntry:
    """Set up ZHA with a remote that has a device trigger."""
    remote = ZigpyDevice(
        application=zigpy_app_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:11:22:33:44"),
        nwk=0x1234,
    )
    remote.device_automation_triggers = {
        (SHORT_PRESS, SHORT_PRESS): {COMMAND: COMMAND_SINGLE}
    }
    zigpy_app_controller.devices[remote.ieee] = remote

    await setup_zha()

    reg_device = device_registry.async_get_device_by_identifier(
        ("zha", str(remote.ieee)), config_entry.entry_id
    )
    assert reg_device is not None
    return reg_device


async def test_device_trigger_cache_after_setup(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    config_entry: MockConfigEntry,
    zigpy_app_controller: ControllerApplication,
    setup_zha: Callable[..., Coroutine[None]],
) -> None:
    """Test the triggers of an unloaded network don't need a second database load."""
    with patch.object(
        RadioType.ezsp.controller,
        "new",
        AsyncMock(return_value=zigpy_app_controller),
    ) as mock_new:
        reg_device = await _setup_zha_with_remote(
            device_registry, config_entry, zigpy_app_controller, setup_zha
        )

    assert mock_new.await_count == 1

    # A device that joins after the setup is cached too
    joined = ZigpyDevice(
        application=zigpy_app_controller,
        ieee=zigpy.types.EUI64.convert("aa:bb:cc:dd:55:66:77:88"),
        nwk=0x5678,
    )
    zigpy_app_controller.devices[joined.ieee] = joined
    await get_zha_gateway(hass).async_device_initialized(joined)
    await hass.async_block_till_done(wait_background_tasks=True)

    await hass.config_entries.async_unload(config_entry.entry_id)

    joined_device = device_registry.async_get_device_by_identifier(
        ("zha", str(joined.ieee)), config_entry.entry_id
    )
    assert joined_device is not None
    assert joined_device.id in get_zha_data(hass).device_trigger_cache

    assert get_zha_data(hass).device_trigger_cache[reg_device.id] == (
        "aa:bb:cc:dd:11:22:33:44",
        {
            ("device_offline", "device_offline"): {
                "device_event_type": "device_offline"
            },
            (SHORT_PRESS, SHORT_PRESS): {COMMAND: COMMAND_SINGLE},
        },
    )


@pytest.mark.parametrize("firmware_update", [False, True])
async def test_device_trigger_cache_after_failed_setup(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    config_entry: MockConfigEntry,
    zigpy_app_controller: ControllerApplication,
    setup_zha: Callable[..., Coroutine[None]],
    firmware_update: bool,
) -> None:
    """Test the device triggers are loaded from the database if setting up ZHA fails."""
    reg_device = await _setup_zha_with_remote(
        device_registry, config_entry, zigpy_app_controller, setup_zha
    )
    await hass.config_entries.async_unload(config_entry.entry_id)

    # As after a restart of Home Assistant
    get_zha_data(hass).device_trigger_cache = {}

    if firmware_update:
        async_register_firmware_update_in_progress(
            hass, config_entry.data[CONF_DEVICE][CONF_DEVICE_PATH], "skyconnect"
        )

    with (
        patch.object(
            RadioType.ezsp.controller,
            "new",
            AsyncMock(return_value=zigpy_app_controller),
        ) as mock_new,
        patch.object(zigpy_app_controller, "startup", side_effect=TimeoutError),
        patch(
            "homeassistant.components.zha.warn_on_wrong_silabs_firmware",
            return_value=False,
        ),
    ):
        await hass.config_entries.async_setup(config_entry.entry_id)

    assert config_entry.state is ConfigEntryState.SETUP_RETRY

    # Quirk-defined triggers (e.g. remote button presses) need the quirk resolver
    assert mock_new.await_args.kwargs["device_resolver"] == DEVICE_REGISTRY.resolve

    ieee, triggers = get_zha_data(hass).device_trigger_cache[reg_device.id]
    assert ieee == "aa:bb:cc:dd:11:22:33:44"
    assert triggers[(SHORT_PRESS, SHORT_PRESS)] == {COMMAND: COMMAND_SINGLE}


async def test_device_trigger_cache_load_failure_keeps_retrying(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    zigpy_app_controller: ControllerApplication,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test that setup is still retried if the device triggers can't be loaded."""
    config_entry.add_to_hass(hass)

    with (
        patch.object(
            RadioType.ezsp.controller,
            "new",
            AsyncMock(side_effect=[zigpy_app_controller, OSError("database error")]),
        ),
        patch.object(zigpy_app_controller, "startup", side_effect=TimeoutError),
        patch(
            "homeassistant.components.zha.warn_on_wrong_silabs_firmware",
            return_value=False,
        ),
    ):
        await hass.config_entries.async_setup(config_entry.entry_id)

    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    assert "Failed to load the ZHA device triggers" in caplog.text
