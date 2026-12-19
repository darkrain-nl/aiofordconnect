from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from aiofordconnect import (
    Departure,
    DepartureSchedules,
    Location,
    LockStatus,
    Metrics,
    OpenStatus,
    PlugStatus,
    PreconditioningLevel,
    Telemetry,
    TirePressureSystemStatus,
    VehicleConditioningType,
    VehicleWheel,
)
from aiofordconnect.models import AJAR, LOCKED, PLUGGED_IN, TIRE_PRESSURE_PROBLEM

from .conftest import load_fixture

AMSTERDAM = ZoneInfo("Europe/Amsterdam")


def _metrics(**changes: Any) -> Metrics:
    telemetry = load_fixture("telemetry.json")
    for key, value in changes.items():
        if value is None:
            del telemetry["metrics"][key]
        else:
            telemetry["metrics"][key] = value
    return Telemetry.from_dict(telemetry).metrics


def _schedules(**changes: Any) -> DepartureSchedules:
    assert (schedules := _metrics(**changes).departure_schedules) is not None
    return schedules


def _status(value: str, **extra: str) -> dict[str, str]:
    return {"updateTime": "2026-12-16T16:32:19Z", "value": value, **extra}


def test_charging_power() -> None:
    assert _metrics().charging_power == 0.0
    assert (
        _metrics(
            xevBatteryChargerCurrentOutput={
                "updateTime": "2026-12-16T16:56:49Z",
                "value": 16.0,
            },
            xevBatteryChargerVoltageOutput={
                "updateTime": "2026-12-16T16:56:49Z",
                "value": 690.0,
            },
        ).charging_power
        == 11040.0
    )
    assert _metrics(xevBatteryChargerCurrentOutput=None).charging_power is None


@pytest.mark.parametrize(
    ("current", "expected"),
    [(0.080078125, -28.107421875), (-16.0, 5616.0)],
    ids=["discharging", "charging"],
)
def test_battery_power(current: float, expected: float) -> None:
    assert (
        _metrics(
            xevBatteryIoCurrent={"updateTime": "2026-12-16T16:56:49Z", "value": current}
        ).battery_power
        == expected
    )


@pytest.mark.parametrize("removed", ["xevBatteryVoltage", "xevBatteryIoCurrent"])
def test_battery_power_not_reported(removed: str) -> None:
    assert _metrics(**{removed: None}).battery_power is None


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        (
            {"xevBatteryChargeDisplayStatus": _status("IN_PROGRESS")},
            datetime(2026, 12, 16, 20, 20, 19, tzinfo=UTC),
        ),
        ({}, None),
        (
            {
                "xevBatteryChargeDisplayStatus": _status("IN_PROGRESS"),
                "xevBatteryTimeToFullCharge": None,
            },
            None,
        ),
        ({"xevBatteryChargeDisplayStatus": None}, None),
    ],
    ids=["charging", "paused", "no_time_to_full", "no_status"],
)
def test_charge_end_time(changes: dict[str, Any], expected: datetime | None) -> None:
    assert _metrics(**changes).charge_end_time == expected


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (
            _status("PAUSED", xevChargeStatusOrigin="STATION"),
            VehicleConditioningType.OFF,
        ),
        (
            _status("IN_PROGRESS", xevVehicleConditioningType="CABIN_CONDITIONING"),
            VehicleConditioningType.CABIN_CONDITIONING,
        ),
        (
            _status("IN_PROGRESS", xevVehicleConditioningType="BATTERY_CONDITIONING"),
            VehicleConditioningType.BATTERY_CONDITIONING,
        ),
        (
            _status("IN_PROGRESS", xevVehicleConditioningType="UNKNOWN"),
            VehicleConditioningType.UNKNOWN,
        ),
        (None, None),
    ],
    ids=["no_tag_is_off", "cabin", "battery", "unknown", "no_status"],
)
def test_vehicle_conditioning(
    status: dict[str, str] | None, expected: VehicleConditioningType | None
) -> None:
    assert (
        _metrics(xevBatteryChargeDisplayStatus=status).vehicle_conditioning is expected
    )


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        (
            {
                "xevBatteryChargeDisplayStatus": _status(
                    "IN_PROGRESS",
                    xevChargerPowerType="UNKNOWN",
                    xevVehicleConditioningType="CABIN_CONDITIONING",
                ),
                "ambientTemp": {"updateTime": "2026-12-18T17:09:55Z", "value": 21.5},
            },
            21.5,
        ),
        (
            {
                "xevBatteryChargeDisplayStatus": _status(
                    "IN_PROGRESS", xevVehicleConditioningType="BATTERY_CONDITIONING"
                ),
                "ambientTemp": {"updateTime": "2026-12-18T17:09:55Z", "value": 18.0},
            },
            18.0,
        ),
        ({}, None),
        (
            {
                "xevBatteryChargeDisplayStatus": _status(
                    "IN_PROGRESS", xevVehicleConditioningType="UNRECOGNIZED"
                ),
            },
            None,
        ),
        (
            {
                "xevBatteryChargeDisplayStatus": _status(
                    "IN_PROGRESS", xevVehicleConditioningType="CABIN_CONDITIONING"
                ),
                "ambientTemp": None,
            },
            None,
        ),
        ({"xevBatteryChargeDisplayStatus": None}, None),
    ],
    ids=[
        "cabin",
        "battery",
        "sample_zero_while_off",
        "unrecognized",
        "no_ambient_temp",
        "no_status",
    ],
)
def test_cabin_temperature(changes: dict[str, Any], expected: float | None) -> None:
    assert _metrics(**changes).cabin_temperature == expected


def test_tire_pressures() -> None:
    assert {wheel: tire.value for wheel, tire in _metrics().tire_pressures.items()} == {
        VehicleWheel.FRONT_LEFT: 264.0,
        VehicleWheel.FRONT_RIGHT: 261.0,
        VehicleWheel.REAR_LEFT: 256.0,
        VehicleWheel.REAR_RIGHT: 252.0,
    }


@pytest.mark.parametrize(
    ("locks", "expected"),
    [
        (None, False),
        ([_status("LOCKED", vehicleDoor="ALL_DOORS")], True),
        ([_status("DOUBLE_LOCKED", vehicleDoor="ALL_DOORS")], True),
        ([_status("UNKNOWN", vehicleDoor="ALL_DOORS")], None),
        ([_status("LOCKED", vehicleDoor="FRONT_LEFT")], None),
    ],
    ids=["sample_unlocked", "locked", "double_locked", "unknown", "no_all_doors"],
)
def test_is_locked(locks: list[dict[str, str]] | None, expected: bool | None) -> None:
    assert (
        _metrics() if locks is None else _metrics(doorLockStatus=locks)
    ).is_locked is expected


@pytest.mark.parametrize(
    ("doors", "expected"),
    [
        (None, False),
        ([_status("CLOSED"), _status("AJAR")], True),
        ([_status("UNKNOWN"), _status("CLOSED")], False),
        ([_status("UNKNOWN")], None),
        ([], None),
    ],
    ids=["sample_closed", "one_ajar", "unknown_skipped", "only_unknown", "none"],
)
def test_any_door_open(
    doors: list[dict[str, str]] | None, expected: bool | None
) -> None:
    assert (
        _metrics() if doors is None else _metrics(doorStatus=doors)
    ).any_door_open is expected


@pytest.mark.parametrize(
    ("windows", "expected"),
    [
        (None, False),
        (
            [
                {
                    "updateTime": "2026-12-15T12:55:06Z",
                    "value": {"doubleRange": {"lowerBound": 0.0, "upperBound": 5.0}},
                }
            ],
            True,
        ),
        ([{"updateTime": "2026-12-15T12:55:06Z", "value": {}}], None),
        ([], None),
    ],
    ids=["sample_closed", "one_open", "unreported", "none"],
)
def test_any_window_open(
    windows: list[dict[str, Any]] | None, expected: bool | None
) -> None:
    assert (
        _metrics() if windows is None else _metrics(windowStatus=windows)
    ).any_window_open is expected


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        (None, False),
        ([_status("LOW_TIRE_PRESSURE")], True),
        ([_status("SENSOR_FAULT")], True),
        ([_status("NOT_TRAINED")], None),
        ([], None),
    ],
    ids=["sample_normal", "low", "sensor_fault", "not_trained", "none"],
)
def test_tire_pressure_problem(
    statuses: list[dict[str, str]] | None, expected: bool | None
) -> None:
    assert (
        _metrics() if statuses is None else _metrics(tirePressureSystemStatus=statuses)
    ).tire_pressure_problem is expected


def test_departures_from_sample() -> None:
    assert _schedules().departures(
        datetime(2026, 12, 17, 0, 0, tzinfo=AMSTERDAM),
        datetime(2026, 12, 24, 0, 0, tzinfo=AMSTERDAM),
    ) == [
        Departure(moment, PreconditioningLevel.MEDIUM)
        for moment in (
            datetime(2026, 12, 17, 18, 50, tzinfo=AMSTERDAM),
            datetime(2026, 12, 18, 11, 0, tzinfo=AMSTERDAM),
            datetime(2026, 12, 18, 18, 15, tzinfo=AMSTERDAM),
            datetime(2026, 12, 22, 13, 0, tzinfo=AMSTERDAM),
        )
    ]


def test_departures_start_inclusive_end_exclusive() -> None:
    assert _schedules().departures(
        datetime(2026, 12, 17, 18, 50, tzinfo=AMSTERDAM),
        datetime(2026, 12, 18, 11, 0, tzinfo=AMSTERDAM),
    ) == [
        Departure(
            datetime(2026, 12, 17, 18, 50, tzinfo=AMSTERDAM),
            PreconditioningLevel.MEDIUM,
        )
    ]


def test_departures_repeat_weekly() -> None:
    assert (
        len(
            _schedules().departures(
                datetime(2026, 12, 17, 0, 0, tzinfo=AMSTERDAM),
                datetime(2026, 12, 31, 0, 0, tzinfo=AMSTERDAM),
            )
        )
        == 8
    )


def test_no_departures_while_feature_off() -> None:
    telemetry = load_fixture("telemetry.json")
    telemetry["metrics"]["configurations"]["xevDepartureSchedulesSetting"]["value"][
        "departureScheduleFeatureStatus"
    ] = "OFF"
    assert (
        schedules := Telemetry.from_dict(telemetry).metrics.departure_schedules
    ) is not None

    assert (
        schedules.departures(
            datetime(2026, 12, 17, tzinfo=AMSTERDAM),
            datetime(2026, 12, 24, tzinfo=AMSTERDAM),
        )
        == []
    )


def test_duplicate_slots_give_the_first_slots_departure() -> None:
    assert DepartureSchedules.from_dict(
        {
            "departureScheduleFeatureStatus": "ON",
            "departureLocations": [
                {
                    "departureSchedules": [
                        {
                            "scheduleId": schedule_id,
                            "scheduleStatus": "ON",
                            "schedule": {
                                "weeklySchedule": {
                                    "dayOfWeek": "MONDAY",
                                    "timeOfDay": "13:15",
                                }
                            },
                            "oemData": {
                                "chrg_go_t_prcond_d_stat": {"stringValue": level}
                            },
                        }
                        for schedule_id, level in (("1", "Low"), ("2", "High"))
                    ]
                }
            ],
        }
    ).departures(
        datetime(2026, 12, 21, tzinfo=AMSTERDAM),
        datetime(2026, 12, 22, tzinfo=AMSTERDAM),
    ) == [
        Departure(
            datetime(2026, 12, 21, 13, 15, tzinfo=AMSTERDAM), PreconditioningLevel.LOW
        )
    ]


@pytest.mark.parametrize(
    "now",
    [
        datetime(2026, 12, 17, 9, 0, tzinfo=AMSTERDAM),
        datetime(2026, 12, 17, 18, 50, tzinfo=AMSTERDAM),
        datetime(2026, 12, 18, 18, 15, tzinfo=AMSTERDAM),
        datetime(2026, 12, 20, 23, 59, tzinfo=AMSTERDAM),
    ],
)
def test_departures_agree_with_next_departure(now: datetime) -> None:
    assert _schedules().next_departure(now) == next(
        departure
        for departure in _schedules().departures(now, now + timedelta(days=8))
        if departure.time > now
    )


@pytest.mark.parametrize(
    ("table", "statuses"),
    [
        (LOCKED, LockStatus),
        (AJAR, OpenStatus),
        (PLUGGED_IN, PlugStatus),
        (TIRE_PRESSURE_PROBLEM, TirePressureSystemStatus),
    ],
)
def test_state_tables_cover_every_status(
    table: dict[StrEnum, bool | None], statuses: type[StrEnum]
) -> None:
    assert table.keys() == set(statuses)


@pytest.mark.parametrize(
    ("hood", "expected"),
    [(None, False), (_status("AJAR"), True), (_status("UNKNOWN"), None)],
    ids=["sample_closed", "ajar", "unknown"],
)
def test_hood_open(hood: dict[str, str] | None, expected: bool | None) -> None:
    assert (_metrics() if hood is None else _metrics(hoodStatus=hood)).hood_open is (
        expected
    )


def test_hood_not_reported() -> None:
    assert _metrics(hoodStatus=None).hood_open is None


@pytest.mark.parametrize(
    ("plug", "expected"),
    [
        (None, True),
        (_status("DISCONNECTED"), False),
        (_status("UNRECOGNIZED"), None),
    ],
    ids=["sample_connected", "disconnected", "unrecognized"],
)
def test_is_plugged_in(plug: dict[str, str] | None, expected: bool | None) -> None:
    assert (
        _metrics() if plug is None else _metrics(xevPlugChargerStatus=plug)
    ).is_plugged_in is expected


def test_plug_not_reported() -> None:
    assert _metrics(xevPlugChargerStatus=None).is_plugged_in is None


def test_departure_schedules_and_location() -> None:
    assert _metrics().departure_schedules == _schedules()
    assert _metrics().location == Location(lat=52.3731, lon=4.8922, alt=2.0)


def test_departure_schedules_and_location_not_reported() -> None:
    assert _metrics(configurations=None).departure_schedules is None
    assert (
        _metrics(configurations={"remoteStartRunDurationSetting": {}})
    ).departure_schedules is None
    assert _metrics(position=None).location is None


def test_reports() -> None:
    assert {name: len(reports) for name, reports in _metrics().reports().items()} == {
        "xev_battery_state_of_charge": 1,
        "xev_battery_range": 1,
        "xev_battery_charge_display_status": 1,
        "xev_plug_charger_status": 1,
        "xev_battery_charger_voltage_output": 1,
        "xev_battery_charger_current_output": 1,
        "xev_battery_time_to_full_charge": 1,
        "xev_battery_temperature": 1,
        "xev_battery_actual_state_of_charge": 1,
        "xev_battery_maximum_range": 1,
        "xev_battery_voltage": 1,
        "xev_battery_io_current": 1,
        "xev_battery_energy_remaining": 1,
        "xev_charge_station_power_type": 1,
        "xev_charge_station_communication_status": 1,
        "trip_xev_battery_distance_accumulated": 1,
        "trip_xev_battery_range_regenerated": 1,
        "battery_state_of_charge": 1,
        "battery_voltage": 1,
        "odometer": 1,
        "outside_temperature": 1,
        "ambient_temp": 1,
        "door_lock_status": 2,
        "door_status": 6,
        "hood_status": 1,
        "window_status": 4,
        "tire_pressure_system_status": 1,
        "tire_pressure": 4,
        "position": 1,
        "ignition_status": 1,
        "gear_lever_position": 1,
        "xev_departure_schedules_setting": 1,
    }
