"""Models for the Ford Connect Query API."""

import logging
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from enum import StrEnum
from typing import Annotated, Self

from mashumaro import DataClassDictMixin
from mashumaro.types import Alias

_LOGGER = logging.getLogger(__name__)


class FordEnum(StrEnum):
    """Enum that maps values unknown to this library to UNRECOGNIZED."""

    @classmethod
    def _missing_(cls, value: object) -> Self:
        """Return Ford's own sentinel for a value newer than this library."""
        _LOGGER.debug("Unknown %s value: %s", cls.__name__, value)
        return cls("UNRECOGNIZED")


class OnOffStatus(FordEnum):
    """On or off state of a feature or setting."""

    UNKNOWN = "UNKNOWN"
    OFF = "OFF"
    ON = "ON"
    UNRECOGNIZED = "UNRECOGNIZED"


class ChargeDisplayStatus(FordEnum):
    """Charging state as the vehicle displays it."""

    UNKNOWN = "UNKNOWN"
    NOT_PLUGGED_IN = "NOT_PLUGGED_IN"
    FAULT = "FAULT"
    STATION_NOT_COMPATIBLE = "STATION_NOT_COMPATIBLE"
    STATION_NOT_DETECTED = "STATION_NOT_DETECTED"
    IN_PROGRESS = "IN_PROGRESS"
    SCHEDULED = "SCHEDULED"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"
    COMPLETED = "COMPLETED"
    DISCHARGING = "DISCHARGING"
    NOT_READY = "NOT_READY"
    UNRECOGNIZED = "UNRECOGNIZED"


class PlugStatus(FordEnum):
    """Whether a charging cable is plugged in."""

    UNKNOWN = "UNKNOWN"
    DISCONNECTED = "DISCONNECTED"
    CONNECTED = "CONNECTED"
    UNRECOGNIZED = "UNRECOGNIZED"


class LockStatus(FordEnum):
    """Lock state of a door."""

    UNKNOWN = "UNKNOWN"
    LOCKED = "LOCKED"
    UNLOCKED = "UNLOCKED"
    DOUBLE_LOCKED = "DOUBLE_LOCKED"
    NO_LOCKABLE_DEVICE = "NO_LOCKABLE_DEVICE"
    UNRECOGNIZED = "UNRECOGNIZED"


class OpenStatus(FordEnum):
    """Open state of a door or the hood."""

    UNKNOWN = "UNKNOWN"
    CLOSED = "CLOSED"
    AJAR = "AJAR"
    UNRECOGNIZED = "UNRECOGNIZED"


class VehicleDoor(FordEnum):
    """Door a door or lock status refers to."""

    UNKNOWN_DOOR = "UNKNOWN_DOOR"
    FRONT_LEFT = "FRONT_LEFT"
    FRONT_RIGHT = "FRONT_RIGHT"
    REAR_LEFT = "REAR_LEFT"
    REAR_RIGHT = "REAR_RIGHT"
    SLIDING_LEFT = "SLIDING_LEFT"
    SLIDING_RIGHT = "SLIDING_RIGHT"
    REAR_CARGO_LEFT = "REAR_CARGO_LEFT"
    REAR_CARGO_RIGHT = "REAR_CARGO_RIGHT"
    TAILGATE = "TAILGATE"
    INNER_TAILGATE = "INNER_TAILGATE"
    UNSPECIFIED_DOOR = "UNSPECIFIED_DOOR"
    ALL_DOORS = "ALL_DOORS"
    UNSPECIFIED_FRONT = "UNSPECIFIED_FRONT"
    UNSPECIFIED_REAR = "UNSPECIFIED_REAR"
    FRUNK = "FRUNK"
    UNRECOGNIZED = "UNRECOGNIZED"


class VehicleWheel(FordEnum):
    """Wheel a tire pressure refers to."""

    UNKNOWN_WHEEL = "UNKNOWN_WHEEL"
    FRONT_LEFT = "FRONT_LEFT"
    FRONT_RIGHT = "FRONT_RIGHT"
    REAR_LEFT = "REAR_LEFT"
    REAR_RIGHT = "REAR_RIGHT"
    REAR_LEFT_INNER = "REAR_LEFT_INNER"
    REAR_LEFT_OUTER = "REAR_LEFT_OUTER"
    REAR_RIGHT_INNER = "REAR_RIGHT_INNER"
    REAR_RIGHT_OUTER = "REAR_RIGHT_OUTER"
    SYSTEM = "SYSTEM"
    UNRECOGNIZED = "UNRECOGNIZED"


class TirePressureSystemStatus(FordEnum):
    """State of the tire pressure monitoring system."""

    UNKNOWN = "UNKNOWN"
    UNSUPPORTED = "UNSUPPORTED"
    NORMAL_OPERATION = "NORMAL_OPERATION"
    NOT_TRAINED = "NOT_TRAINED"
    SYSTEM_FAULT = "SYSTEM_FAULT"
    SENSOR_FAULT = "SENSOR_FAULT"
    LOW_TIRE_PRESSURE = "LOW_TIRE_PRESSURE"
    UNRECOGNIZED = "UNRECOGNIZED"


class Powertrain(StrEnum):
    """What drives the vehicle, as far as this library knows."""

    ELECTRIC = "electric"
    UNKNOWN = "unknown"


ENGINE_TYPES = {"BEV": Powertrain.ELECTRIC}


class DayOfWeek(StrEnum):
    """Day of the week, in ISO order."""

    MONDAY = "MONDAY"
    TUESDAY = "TUESDAY"
    WEDNESDAY = "WEDNESDAY"
    THURSDAY = "THURSDAY"
    FRIDAY = "FRIDAY"
    SATURDAY = "SATURDAY"
    SUNDAY = "SUNDAY"

    @property
    def weekday(self) -> int:
        """Return the day as datetime.weekday() counts it."""
        return WEEKDAYS[self]


WEEKDAYS = {
    DayOfWeek.MONDAY: 0,
    DayOfWeek.TUESDAY: 1,
    DayOfWeek.WEDNESDAY: 2,
    DayOfWeek.THURSDAY: 3,
    DayOfWeek.FRIDAY: 4,
    DayOfWeek.SATURDAY: 5,
    DayOfWeek.SUNDAY: 6,
}


@dataclass
class Metric[T](DataClassDictMixin):
    """A value the vehicle reported, with the time it reported it."""

    update_time: Annotated[datetime, Alias("updateTime")]
    value: T


@dataclass
class DoorLock(Metric[LockStatus]):
    """Lock state of one door, or of all doors together."""

    vehicle_door: Annotated[VehicleDoor, Alias("vehicleDoor")] = (
        VehicleDoor.UNKNOWN_DOOR
    )


@dataclass
class Door(Metric[OpenStatus]):
    """Open state of one door."""

    vehicle_door: Annotated[VehicleDoor, Alias("vehicleDoor")] = (
        VehicleDoor.UNKNOWN_DOOR
    )


@dataclass
class DoubleRange(DataClassDictMixin):
    """Range between two floats."""

    lower_bound: Annotated[float, Alias("lowerBound")] = 0.0
    upper_bound: Annotated[float, Alias("upperBound")] = 0.0


@dataclass
class WindowRange(DataClassDictMixin):
    """How far a window is open."""

    double_range: Annotated[DoubleRange | None, Alias("doubleRange")] = None


@dataclass
class Window(Metric[WindowRange]):
    """Position of one window."""

    @property
    def is_open(self) -> bool | None:
        """Return whether the window is open, None if it is not reported."""
        if (double_range := self.value.double_range) is None:
            return None
        return double_range.lower_bound != 0 or double_range.upper_bound != 0


@dataclass
class TirePressure(Metric[float]):
    """Pressure of one tire in kPa."""

    vehicle_wheel: Annotated[VehicleWheel, Alias("vehicleWheel")] = (
        VehicleWheel.UNKNOWN_WHEEL
    )
    wheel_placard_front: Annotated[float | None, Alias("wheelPlacardFront")] = None
    wheel_placard_rear: Annotated[float | None, Alias("wheelPlacardRear")] = None


@dataclass
class Location(DataClassDictMixin):
    """GPS coordinates."""

    lat: float
    lon: float
    alt: float | None = None


@dataclass
class PositionValue(DataClassDictMixin):
    """GPS fix of the vehicle."""

    location: Location | None = None


@dataclass
class WeeklySchedule(DataClassDictMixin):
    """A time on one day of the week."""

    day_of_week: Annotated[DayOfWeek, Alias("dayOfWeek")]
    time_of_day: Annotated[time, Alias("timeOfDay")]

    def next_occurrence(self, now: datetime) -> datetime:
        """Return the first occurrence after now, in now's time zone."""
        occurrence = datetime.combine(
            now.date() + timedelta(days=(self.day_of_week.weekday - now.weekday()) % 7),
            self.time_of_day,
            now.tzinfo,
        )
        if occurrence <= now:
            occurrence += timedelta(days=7)
        return occurrence


@dataclass
class Schedule(DataClassDictMixin):
    """When a scheduled action runs."""

    weekly_schedule: Annotated[WeeklySchedule | None, Alias("weeklySchedule")] = None


@dataclass
class DepartureSchedule(DataClassDictMixin):
    """One departure slot set in the FordPass app."""

    schedule_id: Annotated[str, Alias("scheduleId")]
    schedule_status: Annotated[OnOffStatus, Alias("scheduleStatus")]
    schedule: Schedule

    def next_departure(self, now: datetime) -> datetime | None:
        """Return this slot's next departure, None if it is off."""
        if (
            self.schedule_status is not OnOffStatus.ON
            or self.schedule.weekly_schedule is None
        ):
            return None
        return self.schedule.weekly_schedule.next_occurrence(now)


@dataclass
class DepartureLocation(DataClassDictMixin):
    """Departure slots for one charging location."""

    departure_schedules: Annotated[
        list[DepartureSchedule], Alias("departureSchedules")
    ] = field(default_factory=list)


@dataclass
class DepartureSchedules(DataClassDictMixin):
    """Departure times set in the FordPass app."""

    feature_status: Annotated[OnOffStatus, Alias("departureScheduleFeatureStatus")] = (
        OnOffStatus.UNKNOWN
    )
    departure_locations: Annotated[
        list[DepartureLocation], Alias("departureLocations")
    ] = field(default_factory=list)

    def next_departure(self, now: datetime) -> datetime | None:
        """Return the next departure; now must be in the car's time zone."""
        if self.feature_status is not OnOffStatus.ON:
            return None
        return min(
            (
                departure
                for schedule in self._schedules()
                if (departure := schedule.next_departure(now)) is not None
            ),
            default=None,
        )

    def _schedules(self) -> Iterator[DepartureSchedule]:
        """Yield the slots of every departure location."""
        for location in self.departure_locations:
            yield from location.departure_schedules


@dataclass
class Configurations(DataClassDictMixin):
    """Settings the vehicle reports."""

    xev_departure_schedules_setting: Annotated[
        Metric[DepartureSchedules] | None, Alias("xevDepartureSchedulesSetting")
    ] = None


@dataclass
class Metrics(DataClassDictMixin):
    """Values the vehicle reported, each with its own update time."""

    xev_battery_state_of_charge: Annotated[
        Metric[float] | None, Alias("xevBatteryStateOfCharge")
    ] = None
    xev_battery_range: Annotated[Metric[float] | None, Alias("xevBatteryRange")] = None
    xev_battery_charge_display_status: Annotated[
        Metric[ChargeDisplayStatus] | None, Alias("xevBatteryChargeDisplayStatus")
    ] = None
    xev_plug_charger_status: Annotated[
        Metric[PlugStatus] | None, Alias("xevPlugChargerStatus")
    ] = None
    xev_battery_charger_voltage_output: Annotated[
        Metric[float] | None, Alias("xevBatteryChargerVoltageOutput")
    ] = None
    xev_battery_charger_current_output: Annotated[
        Metric[float] | None, Alias("xevBatteryChargerCurrentOutput")
    ] = None
    xev_battery_time_to_full_charge: Annotated[
        Metric[float] | None, Alias("xevBatteryTimeToFullCharge")
    ] = None
    battery_state_of_charge: Annotated[
        Metric[float] | None, Alias("batteryStateOfCharge")
    ] = None
    battery_voltage: Annotated[Metric[float] | None, Alias("batteryVoltage")] = None
    odometer: Metric[float] | None = None
    outside_temperature: Annotated[
        Metric[float] | None, Alias("outsideTemperature")
    ] = None
    door_lock_status: Annotated[list[DoorLock], Alias("doorLockStatus")] = field(
        default_factory=list
    )
    door_status: Annotated[list[Door], Alias("doorStatus")] = field(
        default_factory=list
    )
    hood_status: Annotated[Metric[OpenStatus] | None, Alias("hoodStatus")] = None
    window_status: Annotated[list[Window], Alias("windowStatus")] = field(
        default_factory=list
    )
    tire_pressure_system_status: Annotated[
        list[Metric[TirePressureSystemStatus]], Alias("tirePressureSystemStatus")
    ] = field(default_factory=list)
    tire_pressure: Annotated[list[TirePressure], Alias("tirePressure")] = field(
        default_factory=list
    )
    position: Metric[PositionValue] | None = None
    configurations: Configurations | None = None


@dataclass
class Telemetry(DataClassDictMixin):
    """Latest telemetry of the vehicle."""

    update_time: Annotated[datetime, Alias("updateTime")]
    metrics: Metrics


@dataclass
class Vehicle(DataClassDictMixin):
    """Vehicle the access token is bound to."""

    vin: str
    make: str
    model_name: Annotated[str, Alias("modelName")]
    model_year: Annotated[str, Alias("modelYear")]
    engine_type: Annotated[str, Alias("engineType")]
    color: str
    nick_name: Annotated[str | None, Alias("nickName")] = None

    @property
    def powertrain(self) -> Powertrain:
        """Return the powertrain, UNKNOWN for an engine type not seen yet."""
        return ENGINE_TYPES.get(self.engine_type, Powertrain.UNKNOWN)
