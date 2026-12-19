import pytest

from aiofordconnect import (
    Feature,
    Powertrain,
    Telemetry,
    Vehicle,
    VehicleWheel,
    supported_features,
    supported_wheels,
)
from aiofordconnect.features import REPORTED

from .conftest import load_fixture

COMMON = {
    Feature.LOW_VOLTAGE_BATTERY,
    Feature.ODOMETER,
    Feature.OUTSIDE_TEMPERATURE,
    Feature.DOOR_LOCK,
    Feature.DOORS,
    Feature.HOOD,
    Feature.WINDOWS,
    Feature.TIRE_PRESSURE,
    Feature.POSITION,
    Feature.IGNITION,
    Feature.GEAR_LEVER,
}


def _vehicle(engine_type: str) -> Vehicle:
    return Vehicle.from_dict({**load_fixture("garage.json"), "engineType": engine_type})


@pytest.mark.parametrize(
    ("engine_type", "powertrain"),
    [("BEV", Powertrain.ELECTRIC), ("PHEV", Powertrain.UNKNOWN)],
)
def test_powertrain(engine_type: str, powertrain: Powertrain) -> None:
    assert _vehicle(engine_type).powertrain is powertrain


def test_puma_supports_everything() -> None:
    assert supported_features(
        _vehicle("BEV"), Telemetry.from_dict(load_fixture("telemetry.json"))
    ) == COMMON | {
        Feature.EV_BATTERY,
        Feature.EV_BATTERY_TEMPERATURE,
        Feature.EV_BATTERY_ACTUAL_STATE_OF_CHARGE,
        Feature.EV_BATTERY_MAXIMUM_RANGE,
        Feature.EV_BATTERY_POWER,
        Feature.EV_BATTERY_ENERGY_REMAINING,
        Feature.CHARGING,
        Feature.CHARGE_STATION_POWER_TYPE,
        Feature.CHARGE_STATION_COMMUNICATION,
        Feature.TRIP_DISTANCE,
        Feature.TRIP_RANGE_REGENERATED,
        Feature.DEPARTURE_SCHEDULE,
        Feature.DEPARTURE_PRECONDITIONING,
        Feature.VEHICLE_CONDITIONING,
        Feature.CABIN_TEMPERATURE,
    }


def test_unknown_powertrain_gets_common_features_only() -> None:
    assert (
        supported_features(
            _vehicle("GASOLINE"),
            Telemetry.from_dict(load_fixture("telemetry.json")),
        )
        == COMMON
    )


def test_nothing_reported() -> None:
    assert (
        supported_features(
            _vehicle("BEV"),
            Telemetry.from_dict({"updateTime": "2026-12-16T17:01:42Z", "metrics": {}}),
        )
        == set()
    )


@pytest.mark.parametrize(
    ("removed", "feature"),
    [
        ("xevBatteryStateOfCharge", Feature.EV_BATTERY),
        ("xevBatteryRange", Feature.EV_BATTERY),
        ("xevBatteryChargeDisplayStatus", Feature.CHARGING),
        ("xevPlugChargerStatus", Feature.CHARGING),
        ("batteryStateOfCharge", Feature.LOW_VOLTAGE_BATTERY),
        ("batteryVoltage", Feature.LOW_VOLTAGE_BATTERY),
        ("tirePressureSystemStatus", Feature.TIRE_PRESSURE),
        ("tirePressure", Feature.TIRE_PRESSURE),
    ],
)
def test_either_metric_is_enough(removed: str, feature: Feature) -> None:
    telemetry = load_fixture("telemetry.json")
    del telemetry["metrics"][removed]

    assert feature in supported_features(
        _vehicle("BEV"), Telemetry.from_dict(telemetry)
    )


@pytest.mark.parametrize(
    ("removed", "feature"),
    [
        ("xevBatteryTemperature", Feature.EV_BATTERY_TEMPERATURE),
        ("xevBatteryActualStateOfCharge", Feature.EV_BATTERY_ACTUAL_STATE_OF_CHARGE),
        ("xevBatteryMaximumRange", Feature.EV_BATTERY_MAXIMUM_RANGE),
        ("xevBatteryVoltage", Feature.EV_BATTERY_POWER),
        ("xevBatteryIoCurrent", Feature.EV_BATTERY_POWER),
        ("xevBatteryEnergyRemaining", Feature.EV_BATTERY_ENERGY_REMAINING),
        ("xevBatteryChargeDisplayStatus", Feature.VEHICLE_CONDITIONING),
        ("ambientTemp", Feature.CABIN_TEMPERATURE),
        ("xevChargeStationPowerType", Feature.CHARGE_STATION_POWER_TYPE),
        (
            "xevChargeStationCommunicationStatus",
            Feature.CHARGE_STATION_COMMUNICATION,
        ),
        ("tripXevBatteryDistanceAccumulated", Feature.TRIP_DISTANCE),
        ("tripXevBatteryRangeRegenerated", Feature.TRIP_RANGE_REGENERATED),
        ("ignitionStatus", Feature.IGNITION),
        ("gearLeverPosition", Feature.GEAR_LEVER),
    ],
)
def test_feature_needs_its_metric(removed: str, feature: Feature) -> None:
    telemetry = load_fixture("telemetry.json")
    del telemetry["metrics"][removed]

    assert feature not in supported_features(
        _vehicle("BEV"), Telemetry.from_dict(telemetry)
    )


def test_every_feature_has_a_reported_check() -> None:
    assert REPORTED.keys() == set(Feature)


def test_supported_wheels() -> None:
    assert supported_wheels(Telemetry.from_dict(load_fixture("telemetry.json"))) == {
        VehicleWheel.FRONT_LEFT,
        VehicleWheel.FRONT_RIGHT,
        VehicleWheel.REAR_LEFT,
        VehicleWheel.REAR_RIGHT,
    }


def test_supported_wheels_skips_non_wheels() -> None:
    assert (
        supported_wheels(
            Telemetry.from_dict(
                {
                    "updateTime": "2026-12-16T17:01:42Z",
                    "metrics": {
                        "tirePressure": [
                            {
                                "updateTime": "2026-12-15T12:55:06Z",
                                "value": 250.0,
                                "vehicleWheel": wheel,
                            }
                            for wheel in ("UNKNOWN_WHEEL", "SYSTEM", "SPARE")
                        ]
                    },
                }
            )
        )
        == set()
    )


def test_departures_without_preconditioning_are_not_supported() -> None:
    telemetry = load_fixture("telemetry.json")
    for schedule in telemetry["metrics"]["configurations"][
        "xevDepartureSchedulesSetting"
    ]["value"]["departureLocations"][0]["departureSchedules"]:
        del schedule["oemData"]

    assert Feature.DEPARTURE_PRECONDITIONING not in supported_features(
        _vehicle("BEV"), Telemetry.from_dict(telemetry)
    )


def test_position_without_coordinates_is_not_supported() -> None:
    telemetry = load_fixture("telemetry.json")
    telemetry["metrics"]["position"]["value"] = {}

    assert Feature.POSITION not in supported_features(
        _vehicle("BEV"), Telemetry.from_dict(telemetry)
    )
