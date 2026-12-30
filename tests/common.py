"""What differs between testing built-in Teslemetry and a Teslemetry release zip.

A release zip is under test when it is unpacked to custom_components/teslemetry.
This is decided here, not taken from the integration, so the stand-ins never
follow a wrong choice by the code under test.
"""

from importlib import import_module
from importlib.util import find_spec

# pytest-homeassistant replaced pytest-homeassistant-custom-component after Home
# Assistant 2026.10, so no one package covers the versions both jobs need.
_plugin = import_module(
    "pytest_homeassistant.common"
    if find_spec("pytest_homeassistant")
    else "pytest_homeassistant_custom_component.common"
)
MockConfigEntry = _plugin.MockConfigEntry
MockModule = _plugin.MockModule
async_fire_time_changed = _plugin.async_fire_time_changed
mock_config_flow = _plugin.mock_config_flow
mock_integration = _plugin.mock_integration
mock_platform = _plugin.mock_platform
mock_restore_cache_with_extra_data = _plugin.mock_restore_cache_with_extra_data

RELEASE_ZIP = find_spec("custom_components.teslemetry") is not None
TESLEMETRY = (
    "custom_components.teslemetry"
    if RELEASE_ZIP
    else "homeassistant.components.teslemetry"
)
# patch() resolves a dotted name through its parent packages, which know the
# integration only once it is imported.
import_module(TESLEMETRY)
# The tesla-fleet-api copy that the Teslemetry under test uses.
LIBRARY = f"{TESLEMETRY}._vendor.tesla_fleet_api" if RELEASE_ZIP else "tesla_fleet_api"

const = import_module(f"{LIBRARY}.const")
exceptions = import_module(f"{LIBRARY}.exceptions")
VehicleRouter = import_module(f"{LIBRARY}.router").VehicleRouter
VehicleBluetooth = import_module(f"{LIBRARY}.tesla.vehicle.bluetooth").VehicleBluetooth
