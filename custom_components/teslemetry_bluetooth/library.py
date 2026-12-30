"""The tesla-fleet-api names this integration uses, from Teslemetry's own copy.

A Teslemetry release zip carries a private copy of tesla-fleet-api, whose classes
are not those of the package Home Assistant's built-in Teslemetry imports. Class
checks and except clauses match only the copy the installed Teslemetry uses.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tesla_fleet_api import const, exceptions, firmware_at_least, router
else:
    try:
        from custom_components.teslemetry._vendor.tesla_fleet_api import (
            const,
            exceptions,
            firmware_at_least,
            router,
        )
    except ModuleNotFoundError:
        from tesla_fleet_api import const, exceptions, firmware_at_least, router

__all__ = [
    "AutoSeat",
    "CabinOverheatProtectionTemp",
    "ClimateKeeperMode",
    "Seat",
    "SunRoofCommand",
    "TeslaFleetError",
    "Trunk",
    "VehicleRouter",
    "WindowCommand",
    "firmware_at_least",
]

AutoSeat = const.AutoSeat
CabinOverheatProtectionTemp = const.CabinOverheatProtectionTemp
ClimateKeeperMode = const.ClimateKeeperMode
Seat = const.Seat
SunRoofCommand = const.SunRoofCommand
TeslaFleetError = exceptions.TeslaFleetError
Trunk = const.Trunk
VehicleRouter = router.VehicleRouter
WindowCommand = const.WindowCommand
