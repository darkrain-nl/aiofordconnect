from datetime import datetime, time
from enum import StrEnum
from zoneinfo import ZoneInfo

import pytest

from aiofordconnect import (
    ChargeStationCommunicationStatus,
    ChargeStationPowerType,
    DayOfWeek,
    Departure,
    DepartureSchedule,
    DepartureSchedules,
    GearLeverPosition,
    IgnitionStatus,
    OnOffStatus,
    PlugStatus,
    PreconditioningLevel,
    Telemetry,
    Trip,
    TripProgress,
    Vehicle,
    VehicleConditioningType,
    Window,
)

from .conftest import load_fixture

AMSTERDAM = ZoneInfo("Europe/Amsterdam")


def _slot(day: str, time_of_day: str, status: str = "ON") -> dict[str, object]:
    return {
        "scheduleId": "1",
        "scheduleStatus": status,
        "schedule": {
            "scheduleType": "RECURRING",
            "timeZone": "LOCAL_TIME",
            "weeklySchedule": {"dayOfWeek": day, "timeOfDay": time_of_day},
        },
    }


def _schedules(*slots: dict[str, object], feature: str = "ON") -> DepartureSchedules:
    return DepartureSchedules.from_dict(
        {
            "departureScheduleFeatureStatus": feature,
            "departureLocations": [{"locationId": "0", "departureSchedules": slots}],
        }
    )


@pytest.mark.parametrize(
    "enum",
    [
        PlugStatus,
        ChargeStationPowerType,
        ChargeStationCommunicationStatus,
        IgnitionStatus,
        GearLeverPosition,
        TripProgress,
        VehicleConditioningType,
        PreconditioningLevel,
    ],
)
def test_unknown_enum_value_is_unrecognized(enum: type[StrEnum]) -> None:
    assert enum("SOMETHING_NEW") is enum("UNRECOGNIZED")


def test_trip_progress_defaults_to_unknown() -> None:
    assert (
        Trip.from_dict({"updateTime": "2026-12-16T16:32:19Z", "value": 1.5})
    ).trip_progress is TripProgress.UNKNOWN


def test_day_of_week_matches_datetime_weekday() -> None:
    assert [day.weekday for day in DayOfWeek] == list(range(7))


@pytest.mark.parametrize(
    ("double_range", "expected"),
    [
        ({"lowerBound": 0.0, "upperBound": 0.0}, False),
        ({"lowerBound": 0.0, "upperBound": 12.5}, True),
        (None, None),
    ],
)
def test_window_is_open(
    double_range: dict[str, float] | None, expected: bool | None
) -> None:
    assert (
        Window.from_dict(
            {
                "updateTime": "2026-12-15T12:55:06Z",
                "value": {} if double_range is None else {"doubleRange": double_range},
            }
        ).is_open
        is expected
    )


def test_next_departure_from_sample() -> None:
    assert (
        schedules := Telemetry.from_dict(
            load_fixture("telemetry.json")
        ).metrics.departure_schedules
    ) is not None

    assert schedules.next_departure(
        datetime(2026, 12, 16, 18, 0, tzinfo=AMSTERDAM)
    ) == Departure(
        datetime(2026, 12, 17, 18, 50, tzinfo=AMSTERDAM), PreconditioningLevel.MEDIUM
    )


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (
            datetime(2026, 12, 18, 10, 0, tzinfo=AMSTERDAM),
            datetime(2026, 12, 18, 11, 0, tzinfo=AMSTERDAM),
        ),
        (
            datetime(2026, 12, 18, 11, 0, tzinfo=AMSTERDAM),
            datetime(2026, 12, 18, 18, 15, tzinfo=AMSTERDAM),
        ),
        (
            datetime(2026, 12, 18, 19, 0, tzinfo=AMSTERDAM),
            datetime(2026, 12, 22, 13, 0, tzinfo=AMSTERDAM),
        ),
    ],
    ids=["later_today", "slot_now_is_past", "wraps_past_sunday"],
)
def test_next_departure(now: datetime, expected: datetime) -> None:
    assert _schedules(
        _slot("TUESDAY", "13:00"),
        _slot("FRIDAY", "11:00"),
        _slot("FRIDAY", "18:15"),
        _slot("SUNDAY", "09:00", status="OFF"),
    ).next_departure(now) == Departure(expected, None)


def test_next_departure_next_week_same_day() -> None:
    assert _schedules(_slot("FRIDAY", "11:00")).next_departure(
        datetime(2026, 12, 18, 12, 0, tzinfo=AMSTERDAM)
    ) == Departure(datetime(2026, 12, 25, 11, 0, tzinfo=AMSTERDAM), None)


def test_next_departure_keeps_wall_time_across_dst() -> None:
    departure = _schedules(_slot("MONDAY", "07:30")).next_departure(
        datetime(2027, 3, 24, 8, 0, tzinfo=AMSTERDAM)
    )

    assert departure is not None
    assert departure.time == datetime(2027, 3, 29, 7, 30, tzinfo=AMSTERDAM)
    assert (
        departure.time.utcoffset()
        == datetime(2027, 3, 29, tzinfo=AMSTERDAM).utcoffset()
    )
    assert departure.time.time() == time(7, 30)


@pytest.mark.parametrize(
    "schedules",
    [
        _schedules(_slot("FRIDAY", "11:00"), feature="OFF"),
        _schedules(_slot("FRIDAY", "11:00", status="OFF")),
        _schedules(),
        _schedules(
            {
                "scheduleId": "1",
                "scheduleStatus": "ON",
                "schedule": {"scheduleType": "NONE"},
            }
        ),
    ],
    ids=["feature_off", "slot_off", "no_slots", "no_weekly_schedule"],
)
def test_no_next_departure(schedules: DepartureSchedules) -> None:
    assert (
        schedules.next_departure(datetime(2026, 12, 18, 10, 0, tzinfo=AMSTERDAM))
        is None
    )


@pytest.mark.parametrize(
    ("oem_data", "expected"),
    [
        (
            {"chrg_go_t_prcond_d_stat": {"stringValue": "High"}},
            PreconditioningLevel.HIGH,
        ),
        ({"chrg_go_t_prcond_d_stat": {"stringValue": "Off"}}, PreconditioningLevel.OFF),
        (
            {"chrg_go_t_prcond_d_stat": {"stringValue": "Turbo"}},
            PreconditioningLevel.UNRECOGNIZED,
        ),
        ({"other_key": {"stringValue": "x"}}, None),
        (None, None),
    ],
    ids=["high", "off", "unrecognized", "other_oem_data", "no_oem_data"],
)
def test_slot_preconditioning(
    oem_data: dict[str, object] | None, expected: PreconditioningLevel | None
) -> None:
    assert (
        DepartureSchedule.from_dict(
            _slot("MONDAY", "07:30")
            if oem_data is None
            else {**_slot("MONDAY", "07:30"), "oemData": oem_data}
        ).preconditioning
        is expected
    )


@pytest.mark.parametrize(
    ("schedules", "expected"),
    [
        (
            _schedules(
                _slot("MONDAY", "07:30"),
                {
                    **_slot("TUESDAY", "07:30", status="OFF"),
                    "oemData": {"chrg_go_t_prcond_d_stat": {"stringValue": "Low"}},
                },
            ),
            True,
        ),
        (_schedules(_slot("MONDAY", "07:30")), False),
        (_schedules(), False),
    ],
    ids=["one_slot_reports", "none_report", "no_slots"],
)
def test_reports_preconditioning(schedules: DepartureSchedules, expected: bool) -> None:
    assert schedules.reports_preconditioning is expected


def test_feature_status_defaults_to_unknown() -> None:
    assert DepartureSchedules.from_dict({}).feature_status is OnOffStatus.UNKNOWN


def test_display_name_prefers_nickname() -> None:
    assert (
        Vehicle.from_dict({**load_fixture("garage.json"), "nickName": "Geeltje"})
    ).display_name == "Geeltje"
