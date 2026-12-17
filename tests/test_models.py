from datetime import UTC, datetime, time
from zoneinfo import ZoneInfo

import pytest

from aiofordconnect import (
    DayOfWeek,
    DepartureSchedules,
    OnOffStatus,
    PlugStatus,
    Telemetry,
    Window,
)

from .conftest import load_fixture

AMSTERDAM = ZoneInfo("Europe/Amsterdam")


def _slot(
    day: str, time_of_day: str, status: str = "ON", time_zone: str = "LOCAL_TIME"
) -> dict[str, object]:
    return {
        "scheduleId": "1",
        "scheduleStatus": status,
        "schedule": {
            "scheduleType": "RECURRING",
            "timeZone": time_zone,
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


def test_unknown_enum_value_is_unrecognized() -> None:
    assert PlugStatus("SOMETHING_NEW") is PlugStatus.UNRECOGNIZED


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
    configurations = Telemetry.from_dict(
        load_fixture("telemetry.json")
    ).metrics.configurations
    assert configurations is not None
    assert (setting := configurations.xev_departure_schedules_setting) is not None

    assert setting.value.next_departure(
        datetime(2026, 12, 16, 18, 0, tzinfo=AMSTERDAM)
    ) == datetime(2026, 12, 17, 18, 50, tzinfo=AMSTERDAM)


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
    assert (
        _schedules(
            _slot("TUESDAY", "13:00"),
            _slot("FRIDAY", "11:00"),
            _slot("FRIDAY", "18:15"),
            _slot("SUNDAY", "09:00", status="OFF"),
        ).next_departure(now)
        == expected
    )


def test_next_departure_next_week_same_day() -> None:
    assert _schedules(_slot("FRIDAY", "11:00")).next_departure(
        datetime(2026, 12, 18, 12, 0, tzinfo=AMSTERDAM)
    ) == datetime(2026, 12, 25, 11, 0, tzinfo=AMSTERDAM)


def test_next_departure_keeps_wall_time_across_dst() -> None:
    departure = _schedules(_slot("MONDAY", "07:30")).next_departure(
        datetime(2027, 3, 24, 8, 0, tzinfo=AMSTERDAM)
    )

    assert departure == datetime(2027, 3, 29, 7, 30, tzinfo=AMSTERDAM)
    assert departure is not None
    assert departure.utcoffset() == datetime(2027, 3, 29, tzinfo=AMSTERDAM).utcoffset()
    assert departure.time() == time(7, 30)


def test_next_departure_utc_slot() -> None:
    assert _schedules(_slot("FRIDAY", "11:00", time_zone="UTC")).next_departure(
        datetime(2026, 12, 18, 11, 30, tzinfo=AMSTERDAM)
    ) == datetime(2026, 12, 18, 11, 0, tzinfo=UTC)


def test_next_departure_top_level_slots() -> None:
    assert DepartureSchedules.from_dict(
        {
            "departureScheduleFeatureStatus": "ON",
            "departureSchedules": [_slot("FRIDAY", "11:00")],
        }
    ).next_departure(datetime(2026, 12, 18, 10, 0, tzinfo=AMSTERDAM)) == datetime(
        2026, 12, 18, 11, 0, tzinfo=AMSTERDAM
    )


@pytest.mark.parametrize(
    "schedules",
    [
        _schedules(_slot("FRIDAY", "11:00"), feature="OFF"),
        _schedules(_slot("FRIDAY", "11:00", status="OFF")),
        _schedules(),
        DepartureSchedules.from_dict(
            {
                "departureScheduleFeatureStatus": "ON",
                "departureSchedules": [
                    {
                        "scheduleId": "1",
                        "scheduleStatus": "ON",
                        "schedule": {"scheduleType": "NONE"},
                    }
                ],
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


def test_feature_status_defaults_to_unknown() -> None:
    assert DepartureSchedules.from_dict({}).feature_status is OnOffStatus.UNKNOWN
