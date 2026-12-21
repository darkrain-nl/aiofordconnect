"""Models for the Ford Connect Query API."""

import logging
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from enum import StrEnum
from typing import Annotated, Any, Self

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


class VehicleConditioningType(FordEnum):
    """What the vehicle conditions; OFF is ours, for Ford's missing tag."""

    UNKNOWN = "UNKNOWN"
    OFF = "OFF"
    CABIN_CONDITIONING = "CABIN_CONDITIONING"
    BATTERY_CONDITIONING = "BATTERY_CONDITIONING"
    UNRECOGNIZED = "UNRECOGNIZED"


class PreconditioningLevel(FordEnum):
    """How strongly the vehicle preconditions before a departure."""

    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    OFF = "Off"
    UNRECOGNIZED = "UNRECOGNIZED"


class PlugStatus(FordEnum):
    """Whether a charging cable is plugged in."""

    UNKNOWN = "UNKNOWN"
    DISCONNECTED = "DISCONNECTED"
    CONNECTED = "CONNECTED"
    UNRECOGNIZED = "UNRECOGNIZED"


class ChargeStationPowerType(FordEnum):
    """Kind of power the charge station supplies."""

    UNKNOWN = "UNKNOWN"
    AC_BASIC = "AC_BASIC"
    AC_SMART = "AC_SMART"
    DC_FAST = "DC_FAST"
    WIRELESS = "WIRELESS"
    UNRECOGNIZED = "UNRECOGNIZED"


class ChargeStationCommunicationStatus(FordEnum):
    """State of the link between vehicle and charge station."""

    UNKNOWN = "UNKNOWN"
    FAULT = "FAULT"
    NOT_COMPATIBLE = "NOT_COMPATIBLE"
    NOT_DETECTED = "NOT_DETECTED"
    DIGITAL_COMMUNICATION_ESTABLISHED = "DIGITAL_COMMUNICATION_ESTABLISHED"
    DIGITAL_COMMUNICATION_ENDED = "DIGITAL_COMMUNICATION_ENDED"
    STATION_READY = "STATION_READY"
    CHARGING = "CHARGING"
    CHARGING_PAUSED = "CHARGING_PAUSED"
    UNRECOGNIZED = "UNRECOGNIZED"


class IgnitionStatus(FordEnum):
    """Position of the ignition."""

    UNKNOWN = "UNKNOWN"
    OFF = "OFF"
    ACCESSORY = "ACCESSORY"
    ON = "ON"
    UNRECOGNIZED = "UNRECOGNIZED"


class GearLeverPosition(FordEnum):
    """Position of the gear lever."""

    UNKNOWN = "UNKNOWN"
    PARK = "PARK"
    REVERSE = "REVERSE"
    NEUTRAL = "NEUTRAL"
    DRIVE = "DRIVE"
    SPORT = "SPORT"
    LOW = "LOW"
    NOT_GEAR_1 = "NOT_GEAR_1"
    NOT_GEAR_2 = "NOT_GEAR_2"
    NOT_GEAR_3 = "NOT_GEAR_3"
    NOT_GEAR_4 = "NOT_GEAR_4"
    NOT_GEAR_5 = "NOT_GEAR_5"
    NOT_GEAR_6 = "NOT_GEAR_6"
    GEAR_1 = "GEAR_1"
    GEAR_2 = "GEAR_2"
    GEAR_3 = "GEAR_3"
    GEAR_4 = "GEAR_4"
    GEAR_5 = "GEAR_5"
    GEAR_6 = "GEAR_6"
    GEAR_7 = "GEAR_7"
    GEAR_8 = "GEAR_8"
    GEAR_9 = "GEAR_9"
    GEAR_10 = "GEAR_10"
    GEAR_11 = "GEAR_11"
    GEAR_12 = "GEAR_12"
    GEAR_13 = "GEAR_13"
    GEAR_14 = "GEAR_14"
    GEAR_15 = "GEAR_15"
    GEAR_16 = "GEAR_16"
    GEAR_17 = "GEAR_17"
    GEAR_18 = "GEAR_18"
    GEAR_19 = "GEAR_19"
    GEAR_20 = "GEAR_20"
    GEAR_21 = "GEAR_21"
    GEAR_22 = "GEAR_22"
    GEAR_23 = "GEAR_23"
    GEAR_24 = "GEAR_24"
    UNRECOGNIZED = "UNRECOGNIZED"


class TripProgress(FordEnum):
    """Whether a trip value belongs to a running or ended trip."""

    UNKNOWN = "UNKNOWN"
    TRIP_IN_PROGRESS = "TRIP_IN_PROGRESS"
    TRIP_END = "TRIP_END"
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
class ChargeDisplay(Metric[ChargeDisplayStatus]):
    """Charging state; Ford tags it only while the vehicle conditions."""

    xev_vehicle_conditioning_type: Annotated[
        VehicleConditioningType, Alias("xevVehicleConditioningType")
    ] = VehicleConditioningType.OFF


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
class Trip(Metric[float]):
    """Value accumulated over the current or last trip."""

    trip_progress: Annotated[TripProgress, Alias("tripProgress")] = TripProgress.UNKNOWN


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
        occurrence = self._first_from(now)
        if occurrence == now:
            occurrence += timedelta(days=7)
        return occurrence

    def occurrences(self, start: datetime, end: datetime) -> Iterator[datetime]:
        """Yield occurrences from start up to end, in start's time zone."""
        occurrence = self._first_from(start)
        while occurrence < end:
            yield occurrence
            occurrence += timedelta(days=7)

    def _first_from(self, moment: datetime) -> datetime:
        """Return the first occurrence at or after moment."""
        occurrence = datetime.combine(
            moment.date()
            + timedelta(days=(self.day_of_week.weekday - moment.weekday()) % 7),
            self.time_of_day,
            moment.tzinfo,
        )
        if occurrence < moment:
            occurrence += timedelta(days=7)
        return occurrence


@dataclass
class Schedule(DataClassDictMixin):
    """When a scheduled action runs."""

    weekly_schedule: Annotated[WeeklySchedule | None, Alias("weeklySchedule")] = None


@dataclass
class PreconditioningSetting(DataClassDictMixin):
    """Preconditioning level as Ford wraps it in OEM data."""

    string_value: Annotated[PreconditioningLevel, Alias("stringValue")]


@dataclass
class DepartureOemData(DataClassDictMixin):
    """Ford's vehicle specific settings of a departure slot."""

    preconditioning: Annotated[
        PreconditioningSetting | None, Alias("chrg_go_t_prcond_d_stat")
    ] = None


@dataclass(frozen=True)
class Departure:
    """A departure with the preconditioning set for it."""

    time: datetime
    preconditioning: PreconditioningLevel | None


@dataclass
class DepartureSchedule(DataClassDictMixin):
    """One departure slot set in the FordPass app."""

    schedule_id: Annotated[str, Alias("scheduleId")]
    schedule_status: Annotated[OnOffStatus, Alias("scheduleStatus")]
    schedule: Schedule
    oem_data: Annotated[DepartureOemData, Alias("oemData")] = field(
        default_factory=DepartureOemData
    )

    @property
    def preconditioning(self) -> PreconditioningLevel | None:
        """Return the slot's preconditioning level, None if not reported."""
        if (setting := self.oem_data.preconditioning) is None:
            return None
        return setting.string_value

    def next_departure(self, now: datetime) -> Departure | None:
        """Return this slot's next departure, None if it is off."""
        if (
            self.schedule_status is not OnOffStatus.ON
            or self.schedule.weekly_schedule is None
        ):
            return None
        return Departure(
            self.schedule.weekly_schedule.next_occurrence(now), self.preconditioning
        )

    def _departures(self, start: datetime, end: datetime) -> Iterator[Departure]:
        """Yield this slot's departures from start up to end."""
        if (
            self.schedule_status is not OnOffStatus.ON
            or self.schedule.weekly_schedule is None
        ):
            return
        for occurrence in self.schedule.weekly_schedule.occurrences(start, end):
            yield Departure(occurrence, self.preconditioning)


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

    @property
    def reports_preconditioning(self) -> bool:
        """Return whether any slot reports a preconditioning level."""
        return any(
            schedule.preconditioning is not None for schedule in self._schedules()
        )

    def next_departure(self, now: datetime) -> Departure | None:
        """Return the next departure; now must be in the car's time zone."""
        if self.feature_status is not OnOffStatus.ON:
            return None
        return min(
            (
                departure
                for schedule in self._schedules()
                if (departure := schedule.next_departure(now)) is not None
            ),
            key=_departure_time,
            default=None,
        )

    def departures(self, start: datetime, end: datetime) -> list[Departure]:
        """Return departures from start up to end; first slot wins a tie."""
        if self.feature_status is not OnOffStatus.ON:
            return []
        by_time: dict[datetime, Departure] = {}
        for schedule in self._schedules():
            for departure in schedule._departures(start, end):
                by_time.setdefault(departure.time, departure)
        return sorted(by_time.values(), key=_departure_time)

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
        ChargeDisplay | None, Alias("xevBatteryChargeDisplayStatus")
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
    xev_battery_temperature: Annotated[
        Metric[float] | None, Alias("xevBatteryTemperature")
    ] = None
    xev_battery_actual_state_of_charge: Annotated[
        Metric[float] | None, Alias("xevBatteryActualStateOfCharge")
    ] = None
    xev_battery_maximum_range: Annotated[
        Metric[float] | None, Alias("xevBatteryMaximumRange")
    ] = None
    xev_battery_voltage: Annotated[Metric[float] | None, Alias("xevBatteryVoltage")] = (
        None
    )
    xev_battery_io_current: Annotated[
        Metric[float] | None, Alias("xevBatteryIoCurrent")
    ] = None
    xev_battery_energy_remaining: Annotated[
        Metric[float] | None, Alias("xevBatteryEnergyRemaining")
    ] = None
    xev_charge_station_power_type: Annotated[
        Metric[ChargeStationPowerType] | None, Alias("xevChargeStationPowerType")
    ] = None
    xev_charge_station_communication_status: Annotated[
        Metric[ChargeStationCommunicationStatus] | None,
        Alias("xevChargeStationCommunicationStatus"),
    ] = None
    trip_xev_battery_distance_accumulated: Annotated[
        Trip | None, Alias("tripXevBatteryDistanceAccumulated")
    ] = None
    trip_xev_battery_range_regenerated: Annotated[
        Trip | None, Alias("tripXevBatteryRangeRegenerated")
    ] = None
    battery_state_of_charge: Annotated[
        Metric[float] | None, Alias("batteryStateOfCharge")
    ] = None
    battery_voltage: Annotated[Metric[float] | None, Alias("batteryVoltage")] = None
    odometer: Metric[float] | None = None
    outside_temperature: Annotated[
        Metric[float] | None, Alias("outsideTemperature")
    ] = None
    ambient_temp: Annotated[Metric[float] | None, Alias("ambientTemp")] = None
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
    ignition_status: Annotated[
        Metric[IgnitionStatus] | None, Alias("ignitionStatus")
    ] = None
    gear_lever_position: Annotated[
        Metric[GearLeverPosition] | None, Alias("gearLeverPosition")
    ] = None
    configurations: Configurations | None = None

    def reports(self) -> dict[str, list[Metric[Any]]]:
        """Return each field's reports, an empty list when not reported."""
        return {
            "xev_battery_state_of_charge": _listed(self.xev_battery_state_of_charge),
            "xev_battery_range": _listed(self.xev_battery_range),
            "xev_battery_charge_display_status": _listed(
                self.xev_battery_charge_display_status
            ),
            "xev_plug_charger_status": _listed(self.xev_plug_charger_status),
            "xev_battery_charger_voltage_output": _listed(
                self.xev_battery_charger_voltage_output
            ),
            "xev_battery_charger_current_output": _listed(
                self.xev_battery_charger_current_output
            ),
            "xev_battery_time_to_full_charge": _listed(
                self.xev_battery_time_to_full_charge
            ),
            "xev_battery_temperature": _listed(self.xev_battery_temperature),
            "xev_battery_actual_state_of_charge": _listed(
                self.xev_battery_actual_state_of_charge
            ),
            "xev_battery_maximum_range": _listed(self.xev_battery_maximum_range),
            "xev_battery_voltage": _listed(self.xev_battery_voltage),
            "xev_battery_io_current": _listed(self.xev_battery_io_current),
            "xev_battery_energy_remaining": _listed(self.xev_battery_energy_remaining),
            "xev_charge_station_power_type": _listed(
                self.xev_charge_station_power_type
            ),
            "xev_charge_station_communication_status": _listed(
                self.xev_charge_station_communication_status
            ),
            "trip_xev_battery_distance_accumulated": _listed(
                self.trip_xev_battery_distance_accumulated
            ),
            "trip_xev_battery_range_regenerated": _listed(
                self.trip_xev_battery_range_regenerated
            ),
            "battery_state_of_charge": _listed(self.battery_state_of_charge),
            "battery_voltage": _listed(self.battery_voltage),
            "odometer": _listed(self.odometer),
            "outside_temperature": _listed(self.outside_temperature),
            "ambient_temp": _listed(self.ambient_temp),
            "door_lock_status": list(self.door_lock_status),
            "door_status": list(self.door_status),
            "hood_status": _listed(self.hood_status),
            "window_status": list(self.window_status),
            "tire_pressure_system_status": list(self.tire_pressure_system_status),
            "tire_pressure": list(self.tire_pressure),
            "position": _listed(self.position),
            "ignition_status": _listed(self.ignition_status),
            "gear_lever_position": _listed(self.gear_lever_position),
            "xev_departure_schedules_setting": _listed(
                self.configurations.xev_departure_schedules_setting
                if self.configurations
                else None
            ),
        }

    @property
    def charging_power(self) -> float | None:
        """Return the charger's output in W, from its voltage and current."""
        if (voltage := self.xev_battery_charger_voltage_output) is None or (
            current := self.xev_battery_charger_current_output
        ) is None:
            return None
        return voltage.value * current.value

    @property
    def battery_power(self) -> float | None:
        """Return battery power in W, positive charging, unlike Ford's current."""
        if (voltage := self.xev_battery_voltage) is None or (
            current := self.xev_battery_io_current
        ) is None:
            return None
        return -(voltage.value * current.value)

    @property
    def charge_end_time(self) -> datetime | None:
        """Return when charging ends; Ford reports a time when not charging."""
        if (
            (status := self.xev_battery_charge_display_status) is None
            or status.value is not ChargeDisplayStatus.IN_PROGRESS
            or (remaining := self.xev_battery_time_to_full_charge) is None
        ):
            return None
        return remaining.update_time + timedelta(minutes=remaining.value)

    @property
    def vehicle_conditioning(self) -> VehicleConditioningType | None:
        """Return what the vehicle conditions, None if not reported."""
        if (status := self.xev_battery_charge_display_status) is None:
            return None
        return status.xev_vehicle_conditioning_type

    @property
    def cabin_temperature(self) -> float | None:
        """Return the cabin temperature; Ford reports 0.0 when not in use."""
        if (
            self.vehicle_conditioning not in CONDITIONING
            or (temperature := self.ambient_temp) is None
        ):
            return None
        return temperature.value

    @property
    def hood_open(self) -> bool | None:
        """Return whether the hood is ajar, None if not reported."""
        if (hood := self.hood_status) is None:
            return None
        return AJAR[hood.value]

    @property
    def is_plugged_in(self) -> bool | None:
        """Return whether a charging cable is plugged in."""
        if (plug := self.xev_plug_charger_status) is None:
            return None
        return PLUGGED_IN[plug.value]

    @property
    def departure_schedules(self) -> DepartureSchedules | None:
        """Return the departure times set in the FordPass app."""
        if (configurations := self.configurations) is None or (
            setting := configurations.xev_departure_schedules_setting
        ) is None:
            return None
        return setting.value

    @property
    def location(self) -> Location | None:
        """Return the vehicle's last GPS coordinates."""
        if (position := self.position) is None:
            return None
        return position.value.location

    @property
    def tire_pressures(self) -> dict[VehicleWheel, TirePressure]:
        """Return the tire pressure of each reported wheel."""
        return {tire.vehicle_wheel: tire for tire in self.tire_pressure}

    @property
    def is_locked(self) -> bool | None:
        """Return whether all doors are locked, None if not reported."""
        return next(
            (
                LOCKED[lock.value]
                for lock in self.door_lock_status
                if lock.vehicle_door is VehicleDoor.ALL_DOORS
            ),
            None,
        )

    @property
    def any_door_open(self) -> bool | None:
        """Return whether any door is ajar, None if none is reported."""
        return _any(AJAR[door.value] for door in self.door_status)

    @property
    def any_window_open(self) -> bool | None:
        """Return whether any window is open, None if none is reported."""
        return _any(window.is_open for window in self.window_status)

    @property
    def tire_pressure_problem(self) -> bool | None:
        """Return whether the tire monitor reports a problem."""
        return _any(
            TIRE_PRESSURE_PROBLEM[status.value]
            for status in self.tire_pressure_system_status
        )


CONDITIONING = {
    VehicleConditioningType.CABIN_CONDITIONING,
    VehicleConditioningType.BATTERY_CONDITIONING,
}
LOCKED: dict[LockStatus, bool | None] = {
    LockStatus.UNKNOWN: None,
    LockStatus.LOCKED: True,
    LockStatus.UNLOCKED: False,
    LockStatus.DOUBLE_LOCKED: True,
    LockStatus.NO_LOCKABLE_DEVICE: None,
    LockStatus.UNRECOGNIZED: None,
}
AJAR: dict[OpenStatus, bool | None] = {
    OpenStatus.UNKNOWN: None,
    OpenStatus.CLOSED: False,
    OpenStatus.AJAR: True,
    OpenStatus.UNRECOGNIZED: None,
}
PLUGGED_IN: dict[PlugStatus, bool | None] = {
    PlugStatus.UNKNOWN: None,
    PlugStatus.DISCONNECTED: False,
    PlugStatus.CONNECTED: True,
    PlugStatus.UNRECOGNIZED: None,
}
TIRE_PRESSURE_PROBLEM: dict[TirePressureSystemStatus, bool | None] = {
    TirePressureSystemStatus.UNKNOWN: None,
    TirePressureSystemStatus.UNSUPPORTED: None,
    TirePressureSystemStatus.NORMAL_OPERATION: False,
    TirePressureSystemStatus.NOT_TRAINED: None,
    TirePressureSystemStatus.SYSTEM_FAULT: True,
    TirePressureSystemStatus.SENSOR_FAULT: True,
    TirePressureSystemStatus.LOW_TIRE_PRESSURE: True,
    TirePressureSystemStatus.UNRECOGNIZED: None,
}


def _listed(metric: Metric[Any] | None) -> list[Metric[Any]]:
    """Return a single optional metric as a list of reports."""
    return [] if metric is None else [metric]


def _departure_time(departure: Departure) -> datetime:
    """Return the time to order departures by."""
    return departure.time


def _any(states: Iterable[bool | None]) -> bool | None:
    """Return whether any reported state is true, None if none is."""
    if not (reported := [state for state in states if state is not None]):
        return None
    return any(reported)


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

    @property
    def display_name(self) -> str:
        """Return the owner's nickname, else make and model."""
        return self.nick_name or f"{self.make} {self.model_name}"
