"""Tests beside the real Teslemetry integration, with its cloud and radio replaced."""

from collections.abc import Generator
from pathlib import Path
import time
from unittest.mock import AsyncMock, patch

from bleak.backends.device import BLEDevice
import pytest

from custom_components.teslemetry_bluetooth.const import DOMAIN
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, SERVICE_PRESS
from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component

from .common import LIBRARY, TESLEMETRY, MockConfigEntry, exceptions
from .conftest import ADDRESS, SUCCESS, VIN

START_CHARGING = "button.test_car_start_charging_bluetooth"

METADATA = {
    "uid": "abc-123",
    "region": "NA",
    "scopes": ["vehicle_device_data", "vehicle_cmds", "vehicle_charging_cmds"],
    "vehicles": {
        VIN: {
            "access": True,
            "polling": False,
            "firmware": "2026.20.1",
            "name": "Test Car",
            "config": {
                "rear_seat_heaters": 1,
                "third_row_seats": False,
                "has_seat_cooling": False,
            },
        }
    },
    "energy_sites": {},
}
PRODUCTS = {
    "response": [
        {
            "vin": VIN,
            "display_name": "Test Car",
            "state": "asleep",
            "command_signing": "allowed",
        }
    ],
    "count": 1,
}


@pytest.fixture
def cloud_request(tmp_path: Path) -> Generator[AsyncMock]:
    """Replace Teslemetry's cloud, and return the mock that takes every other request."""
    teslemetry = f"{LIBRARY}.teslemetry.Teslemetry"
    with (
        patch(f"{teslemetry}.metadata", return_value=METADATA),
        patch(f"{teslemetry}.products", return_value=PRODUCTS),
        patch(f"{teslemetry}._request", return_value=SUCCESS) as request,
        # An absolute path keeps the new key out of the shared test config folder.
        patch(f"{TESLEMETRY}.helpers.VEHICLE_KEY_FILE", str(tmp_path / "key.pem")),
        patch("teslemetry_stream.TeslemetryStream.listen"),
        patch("teslemetry_stream.TeslemetryStreamVehicle.get_config"),
        patch("teslemetry_stream.TeslemetryStreamVehicle.update_config"),
        patch(
            f"{TESLEMETRY}.async_ble_device_from_address",
            return_value=BLEDevice(ADDRESS, "Test Car", {}),
        ),
    ):
        yield request


@pytest.mark.usefixtures("mock_bluetooth")
async def test_real_teslemetry(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    config_entry: MockConfigEntry,
    cloud_request: AsyncMock,
) -> None:
    """A vehicle paired in the installed Teslemetry gets Bluetooth-only entities."""
    teslemetry_entry = MockConfigEntry(
        domain="teslemetry",
        version=2,
        unique_id="abc-123",
        data={
            "auth_implementation": "teslemetry",
            "token": {
                "access_token": "test_access_token",
                "refresh_token": "test_refresh_token",
                "expires_at": int(time.time()) + 3600,
            },
        },
        subentries_data=[
            ConfigSubentryData(
                data={"vin": VIN, "address": ADDRESS},
                subentry_type="vehicle",
                title="Test Car",
                unique_id=VIN,
            )
        ],
    )
    teslemetry_entry.add_to_hass(hass)
    assert await async_setup_component(hass, "teslemetry", {})
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    assert teslemetry_entry.state is ConfigEntryState.LOADED
    assert config_entry.state is ConfigEntryState.LOADED

    device = device_registry.async_get_device_by_identifier(
        ("teslemetry", VIN), teslemetry_entry.entry_id
    )
    assert entity_registry.async_get(START_CHARGING).device_id == device.id

    cloud_request.reset_mock()
    with patch(
        f"{LIBRARY}.tesla.vehicle.bluetooth.VehicleBluetooth.charge_start",
        return_value=SUCCESS,
    ) as charge_start:
        await _start_charging(hass)
        charge_start.assert_awaited_once_with()

        charge_start.side_effect = exceptions.BluetoothTimeout()
        with pytest.raises(HomeAssistantError) as exc:
            await _start_charging(hass)
    assert exc.value.translation_key == "bluetooth_failed"
    cloud_request.assert_not_called()


async def _start_charging(hass: HomeAssistant) -> None:
    await hass.services.async_call(
        BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: START_CHARGING}, blocking=True
    )
