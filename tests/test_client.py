import logging
from datetime import UTC, datetime

import pytest
from aiohttp import ClientSession, ClientTimeout

from aiofordconnect import (
    ChargeDisplayStatus,
    ChargeStationCommunicationStatus,
    ChargeStationPowerType,
    FordConnect,
    FordConnectAuthenticationError,
    FordConnectConnectionError,
    FordConnectError,
    FordConnectRateLimitError,
    FordConnectServerError,
    GearLeverPosition,
    IgnitionStatus,
    LockStatus,
    OnOffStatus,
    OpenStatus,
    PlugStatus,
    TirePressureSystemStatus,
    TripProgress,
    VehicleConditioningType,
    VehicleDoor,
    VehicleWheel,
    auth,
    parse_telemetry,
)

from .conftest import FakeApi, StaticAuth, load_fixture


async def test_vehicle(client: FordConnect, api: FakeApi) -> None:
    api.reply("garage", load_fixture("garage.json"))

    vehicle = await client.async_get_vehicle()

    assert vehicle.vin == "WF0FXXTESTVIN0001"
    assert vehicle.make == "Ford"
    assert vehicle.model_name == "Puma"
    assert vehicle.model_year == "2027"
    assert vehicle.engine_type == "BEV"
    assert vehicle.color == "ELECTRIC YELLOW 3C"
    assert vehicle.nick_name is None
    assert vehicle.display_name == "Ford Puma"
    assert api.authorization == ["Bearer test-token"]


async def test_telemetry(client: FordConnect, api: FakeApi) -> None:
    api.reply("telemetry", load_fixture("telemetry.json"))

    telemetry = await client.async_get_telemetry()
    metrics = telemetry.metrics

    assert telemetry.update_time == datetime(2026, 12, 16, 17, 1, 42, 535000, UTC)
    assert metrics.xev_battery_state_of_charge is not None
    assert metrics.xev_battery_state_of_charge.value == 76.0
    assert metrics.xev_battery_state_of_charge.update_time == datetime(
        2026, 12, 16, 16, 56, 49, tzinfo=UTC
    )
    assert metrics.xev_battery_range is not None
    assert metrics.xev_battery_range.value == 239.1
    assert metrics.xev_battery_charge_display_status is not None
    assert metrics.xev_battery_charge_display_status.value is ChargeDisplayStatus.PAUSED
    assert (
        metrics.xev_battery_charge_display_status.xev_vehicle_conditioning_type
        is VehicleConditioningType.OFF
    )
    assert metrics.xev_plug_charger_status is not None
    assert metrics.xev_plug_charger_status.value is PlugStatus.CONNECTED
    assert metrics.xev_battery_charger_voltage_output is not None
    assert metrics.xev_battery_charger_voltage_output.value == 6.0
    assert metrics.xev_battery_charger_current_output is not None
    assert metrics.xev_battery_charger_current_output.value == 0.0
    assert metrics.xev_battery_time_to_full_charge is not None
    assert metrics.xev_battery_time_to_full_charge.value == 228.0
    assert metrics.battery_state_of_charge is not None
    assert metrics.battery_state_of_charge.value == 93.0
    assert metrics.battery_voltage is not None
    assert metrics.battery_voltage.value == 13.0
    assert metrics.odometer is not None
    assert metrics.odometer.value == 779.0
    assert metrics.outside_temperature is not None
    assert metrics.outside_temperature.value == 9.0
    assert metrics.ambient_temp is not None
    assert metrics.ambient_temp.value == 0.0
    assert [(lock.vehicle_door, lock.value) for lock in metrics.door_lock_status] == [
        (VehicleDoor.ALL_DOORS, LockStatus.UNLOCKED),
        (VehicleDoor.UNSPECIFIED_FRONT, LockStatus.UNLOCKED),
    ]
    assert len(metrics.door_status) == 6
    assert all(door.value is OpenStatus.CLOSED for door in metrics.door_status)
    assert metrics.door_status[4].vehicle_door is VehicleDoor.TAILGATE
    assert metrics.hood_status is not None
    assert metrics.hood_status.value is OpenStatus.CLOSED
    assert [window.is_open for window in metrics.window_status] == [False] * 4
    assert [status.value for status in metrics.tire_pressure_system_status] == [
        TirePressureSystemStatus.NORMAL_OPERATION
    ]
    assert [(tire.vehicle_wheel, tire.value) for tire in metrics.tire_pressure] == [
        (VehicleWheel.FRONT_LEFT, 264.0),
        (VehicleWheel.FRONT_RIGHT, 261.0),
        (VehicleWheel.REAR_LEFT, 256.0),
        (VehicleWheel.REAR_RIGHT, 252.0),
    ]
    assert metrics.tire_pressure[0].wheel_placard_front == 206.8428
    assert metrics.tire_pressure[3].wheel_placard_rear == pytest.approx(179.26376)
    assert metrics.position is not None
    assert metrics.position.value.location is not None
    assert metrics.position.value.location.lat == 52.3731
    assert metrics.position.value.location.lon == 4.8922
    assert metrics.configurations is not None
    assert metrics.configurations.xev_departure_schedules_setting is not None
    schedules = metrics.configurations.xev_departure_schedules_setting.value
    assert schedules.feature_status is OnOffStatus.ON
    assert len(schedules.departure_locations[0].departure_schedules) == 14


def test_telemetry_battery_station_trip_and_drive() -> None:
    metrics = parse_telemetry(load_fixture("telemetry.json")).metrics

    assert metrics.xev_battery_temperature is not None
    assert metrics.xev_battery_temperature.value == 10.0
    assert metrics.xev_battery_actual_state_of_charge is not None
    assert metrics.xev_battery_actual_state_of_charge.value == 68.299995
    assert metrics.xev_battery_maximum_range is not None
    assert metrics.xev_battery_maximum_range.value == 350.1
    assert metrics.xev_battery_voltage is not None
    assert metrics.xev_battery_voltage.value == 351.0
    assert metrics.xev_battery_io_current is not None
    assert metrics.xev_battery_io_current.value == 0.080078125
    assert metrics.xev_battery_energy_remaining is not None
    assert metrics.xev_battery_energy_remaining.value == 31.9
    assert metrics.xev_charge_station_power_type is not None
    assert (
        metrics.xev_charge_station_power_type.value is ChargeStationPowerType.AC_BASIC
    )
    assert metrics.xev_charge_station_communication_status is not None
    assert (
        metrics.xev_charge_station_communication_status.value
        is ChargeStationCommunicationStatus.CHARGING_PAUSED
    )
    assert metrics.trip_xev_battery_distance_accumulated is not None
    assert metrics.trip_xev_battery_distance_accumulated.value == 0.0
    assert (
        metrics.trip_xev_battery_distance_accumulated.trip_progress
        is TripProgress.TRIP_IN_PROGRESS
    )
    assert metrics.trip_xev_battery_range_regenerated is not None
    assert metrics.trip_xev_battery_range_regenerated.value == 0.0
    assert (
        metrics.trip_xev_battery_range_regenerated.trip_progress
        is TripProgress.TRIP_IN_PROGRESS
    )
    assert metrics.ignition_status is not None
    assert metrics.ignition_status.value is IgnitionStatus.OFF
    assert metrics.gear_lever_position is not None
    assert metrics.gear_lever_position.value is GearLeverPosition.PARK


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, FordConnectAuthenticationError),
        (403, FordConnectAuthenticationError),
        (429, FordConnectRateLimitError),
        (404, FordConnectError),
        (500, FordConnectServerError),
        (503, FordConnectServerError),
    ],
)
async def test_http_errors(
    client: FordConnect,
    api: FakeApi,
    status: int,
    error: type[FordConnectError],
) -> None:
    api.reply("telemetry", '{"message": "nope"}', status)

    with pytest.raises(error, match="nope") as err:
        await client.async_get_telemetry()

    assert type(err.value) is error


@pytest.mark.parametrize("status", [404, 500, 503])
async def test_http_error_message(
    client: FordConnect, api: FakeApi, status: int
) -> None:
    api.reply("telemetry", '{"message": "nope"}', status)

    with pytest.raises(FordConnectError) as err:
        await client.async_get_telemetry()

    assert str(err.value) == f'{status}: {{"message": "nope"}}'


async def test_connection_error() -> None:
    async with ClientSession() as session:
        with pytest.raises(FordConnectConnectionError):
            await FordConnect(
                StaticAuth(session, "http://127.0.0.1:9")
            ).async_get_telemetry()


async def test_timeout(
    client: FordConnect,
    api: FakeApi,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, "aiofordconnect")
    monkeypatch.setattr(auth, "REQUEST_TIMEOUT", ClientTimeout(total=0.01))
    api.delay = 1
    api.reply("telemetry", {})

    with pytest.raises(FordConnectConnectionError):
        await client.async_get_telemetry()

    assert caplog.messages[0].startswith("GET telemetry: TimeoutError() after 0.0")


@pytest.mark.parametrize("payload", [{"vin": "X"}, [], {"updateTime": "never"}])
async def test_unexpected_response(
    client: FordConnect, api: FakeApi, payload: object
) -> None:
    api.reply("garage", payload)

    with pytest.raises(FordConnectError, match="Unexpected response"):
        await client.async_get_vehicle()


async def test_raw_json(client: FordConnect, api: FakeApi) -> None:
    api.reply("garage", load_fixture("garage.json"))
    api.reply("telemetry", load_fixture("telemetry.json"))

    assert await client.async_get_garage_json() == load_fixture("garage.json")
    assert await client.async_get_telemetry_json() == load_fixture("telemetry.json")


async def test_raw_json_not_an_object(client: FordConnect, api: FakeApi) -> None:
    api.reply("telemetry", [])

    with pytest.raises(FordConnectError, match="Unexpected response: list"):
        await client.async_get_telemetry_json()


async def test_debug_logging(
    client: FordConnect, api: FakeApi, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, "aiofordconnect")
    api.reply("garage", load_fixture("garage.json"))
    api.reply("telemetry", load_fixture("telemetry.json"))

    await client.async_get_vehicle()
    await client.async_get_telemetry()

    assert caplog.messages[0].startswith("GET garage: HTTP 200 in ")
    assert caplog.messages[1].startswith("GET telemetry: HTTP 200 in ")
    assert caplog.messages[2:] == [
        "Telemetry updated at 2026-12-16T17:01:42.535000+00:00",
        "Metrics over 1:00:00 behind the telemetry: "
        "battery_state_of_charge at 2026-12-15T12:55:06+00:00, "
        "door_lock_status at 2026-12-15T12:55:06+00:00, "
        "door_status at 2026-12-15T12:55:06+00:00, "
        "hood_status at 2026-12-15T12:55:06+00:00, "
        "window_status at 2026-12-15T12:55:06+00:00, "
        "tire_pressure_system_status at 2026-12-15T12:55:06+00:00, "
        "tire_pressure at 2026-12-15T12:55:06+00:00",
    ]
    for secret in (
        "test-token",
        "WF0FXXTESTVIN0001",
        "00000000-0000-4000-8000-000000000001",
        "52.3731",
        "4.8922",
    ):
        assert secret not in caplog.text


async def test_debug_logging_missing_metrics(
    client: FordConnect, api: FakeApi, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, "aiofordconnect.client")
    api.reply(
        "telemetry",
        {
            "updateTime": "2026-12-16T17:00:00Z",
            "metrics": {
                "odometer": {"updateTime": "2026-12-16T16:30:00Z", "value": 779},
                "doorStatus": [],
            },
        },
    )

    await client.async_get_telemetry()

    assert caplog.messages == [
        "Telemetry updated at 2026-12-16T17:00:00+00:00",
        "Missing metrics: xev_battery_state_of_charge, xev_battery_range, "
        "xev_battery_charge_display_status, xev_plug_charger_status, "
        "xev_battery_charger_voltage_output, xev_battery_charger_current_output, "
        "xev_battery_time_to_full_charge, xev_battery_temperature, "
        "xev_battery_actual_state_of_charge, xev_battery_maximum_range, "
        "xev_battery_voltage, xev_battery_io_current, "
        "xev_battery_energy_remaining, xev_charge_station_power_type, "
        "xev_charge_station_communication_status, "
        "trip_xev_battery_distance_accumulated, "
        "trip_xev_battery_range_regenerated, battery_state_of_charge, "
        "battery_voltage, outside_temperature, ambient_temp, door_lock_status, "
        "door_status, "
        "hood_status, window_status, tire_pressure_system_status, "
        "tire_pressure, position, ignition_status, gear_lever_position, "
        "xev_departure_schedules_setting",
    ]


async def test_no_telemetry_logging_above_debug(
    client: FordConnect, api: FakeApi, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "aiofordconnect")
    api.reply("telemetry", load_fixture("telemetry.json"))

    await client.async_get_telemetry()

    assert caplog.messages == []


async def test_rate_limit_logging(
    client: FordConnect, api: FakeApi, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, "aiofordconnect")
    api.reply(
        "telemetry",
        '{"message": "slow down"}',
        429,
        {
            "Retry-After": "60",
            "x-ratelimit-remaining": "0",
            "RateLimit-Policy": "100;w=86400",
            "Set-Cookie": "session=secret",
        },
    )

    with pytest.raises(FordConnectRateLimitError, match="slow down"):
        await client.async_get_telemetry()

    assert caplog.messages[1] == (
        'Rate limited, body: {"message": "slow down"}, headers: '
        "{'Retry-After': '60', 'X-RateLimit-Remaining': '0', "
        "'RateLimit-Policy': '100;w=86400'}"
    )
    assert "secret" not in caplog.text
    assert "test-token" not in caplog.text


async def test_parse_telemetry(
    client: FordConnect, api: FakeApi, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, "aiofordconnect.client")
    api.reply("telemetry", load_fixture("telemetry.json"))

    assert (
        parse_telemetry(load_fixture("telemetry.json"))
        == await client.async_get_telemetry()
    )
    assert caplog.messages[0] == (
        "Telemetry updated at 2026-12-16T17:01:42.535000+00:00"
    )
    assert caplog.messages[:2] == caplog.messages[2:]


@pytest.mark.parametrize("data", [{}, {"updateTime": "never", "metrics": {}}])
def test_parse_telemetry_unexpected(data: dict[str, object]) -> None:
    with pytest.raises(FordConnectError, match="Unexpected response"):
        parse_telemetry(data)
