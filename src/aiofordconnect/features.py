"""Features a vehicle supports, from its powertrain and telemetry."""

from collections.abc import Callable
from enum import StrEnum

from .models import Metrics, Powertrain, Telemetry, Vehicle, VehicleWheel


class Feature(StrEnum):
    """Group of values a vehicle can report."""

    EV_BATTERY = "ev_battery"
    EV_BATTERY_TEMPERATURE = "ev_battery_temperature"
    EV_BATTERY_ACTUAL_STATE_OF_CHARGE = "ev_battery_actual_state_of_charge"
    EV_BATTERY_MAXIMUM_RANGE = "ev_battery_maximum_range"
    EV_BATTERY_POWER = "ev_battery_power"
    EV_BATTERY_ENERGY_REMAINING = "ev_battery_energy_remaining"
    CHARGING = "charging"
    CHARGE_STATION_POWER_TYPE = "charge_station_power_type"
    CHARGE_STATION_COMMUNICATION = "charge_station_communication"
    TRIP_DISTANCE = "trip_distance"
    TRIP_RANGE_REGENERATED = "trip_range_regenerated"
    DEPARTURE_SCHEDULE = "departure_schedule"
    DEPARTURE_PRECONDITIONING = "departure_preconditioning"
    VEHICLE_CONDITIONING = "vehicle_conditioning"
    CABIN_TEMPERATURE = "cabin_temperature"
    LOW_VOLTAGE_BATTERY = "low_voltage_battery"
    ODOMETER = "odometer"
    OUTSIDE_TEMPERATURE = "outside_temperature"
    DOOR_LOCK = "door_lock"
    DOORS = "doors"
    HOOD = "hood"
    WINDOWS = "windows"
    TIRE_PRESSURE = "tire_pressure"
    POSITION = "position"
    IGNITION = "ignition"
    GEAR_LEVER = "gear_lever"


ELECTRIC_FEATURES = {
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

REPORTED: dict[Feature, Callable[[Metrics], bool]] = {
    Feature.EV_BATTERY: lambda metrics: (
        metrics.xev_battery_state_of_charge is not None
        or metrics.xev_battery_range is not None
    ),
    Feature.EV_BATTERY_TEMPERATURE: lambda metrics: (
        metrics.xev_battery_temperature is not None
    ),
    Feature.EV_BATTERY_ACTUAL_STATE_OF_CHARGE: lambda metrics: (
        metrics.xev_battery_actual_state_of_charge is not None
    ),
    Feature.EV_BATTERY_MAXIMUM_RANGE: lambda metrics: (
        metrics.xev_battery_maximum_range is not None
    ),
    Feature.EV_BATTERY_POWER: lambda metrics: metrics.battery_power is not None,
    Feature.EV_BATTERY_ENERGY_REMAINING: lambda metrics: (
        metrics.xev_battery_energy_remaining is not None
    ),
    Feature.CHARGING: lambda metrics: (
        metrics.xev_battery_charge_display_status is not None
        or metrics.xev_plug_charger_status is not None
    ),
    Feature.CHARGE_STATION_POWER_TYPE: lambda metrics: (
        metrics.xev_charge_station_power_type is not None
    ),
    Feature.CHARGE_STATION_COMMUNICATION: lambda metrics: (
        metrics.xev_charge_station_communication_status is not None
    ),
    Feature.TRIP_DISTANCE: lambda metrics: (
        metrics.trip_xev_battery_distance_accumulated is not None
    ),
    Feature.TRIP_RANGE_REGENERATED: lambda metrics: (
        metrics.trip_xev_battery_range_regenerated is not None
    ),
    Feature.DEPARTURE_SCHEDULE: lambda metrics: metrics.departure_schedules is not None,
    Feature.DEPARTURE_PRECONDITIONING: lambda metrics: (
        metrics.departure_schedules is not None
        and metrics.departure_schedules.reports_preconditioning
    ),
    Feature.VEHICLE_CONDITIONING: lambda metrics: (
        metrics.xev_battery_charge_display_status is not None
    ),
    Feature.CABIN_TEMPERATURE: lambda metrics: metrics.ambient_temp is not None,
    Feature.LOW_VOLTAGE_BATTERY: lambda metrics: (
        metrics.battery_state_of_charge is not None
        or metrics.battery_voltage is not None
    ),
    Feature.ODOMETER: lambda metrics: metrics.odometer is not None,
    Feature.OUTSIDE_TEMPERATURE: lambda metrics: (
        metrics.outside_temperature is not None
    ),
    Feature.DOOR_LOCK: lambda metrics: bool(metrics.door_lock_status),
    Feature.DOORS: lambda metrics: bool(metrics.door_status),
    Feature.HOOD: lambda metrics: metrics.hood_status is not None,
    Feature.WINDOWS: lambda metrics: bool(metrics.window_status),
    Feature.TIRE_PRESSURE: lambda metrics: bool(
        metrics.tire_pressure_system_status or metrics.tire_pressure
    ),
    Feature.POSITION: lambda metrics: metrics.location is not None,
    Feature.IGNITION: lambda metrics: metrics.ignition_status is not None,
    Feature.GEAR_LEVER: lambda metrics: metrics.gear_lever_position is not None,
}


NOT_WHEELS = {
    VehicleWheel.UNKNOWN_WHEEL,
    VehicleWheel.SYSTEM,
    VehicleWheel.UNRECOGNIZED,
}


def supported_wheels(telemetry: Telemetry) -> set[VehicleWheel]:
    """Return the wheels the vehicle reports a tire pressure for."""
    return {
        tire.vehicle_wheel
        for tire in telemetry.metrics.tire_pressure
        if tire.vehicle_wheel not in NOT_WHEELS
    }


def supported_features(vehicle: Vehicle, telemetry: Telemetry) -> set[Feature]:
    """Return the features the vehicle reports and its powertrain allows."""
    return {
        feature
        for feature, reported in REPORTED.items()
        if reported(telemetry.metrics)
        and (
            feature not in ELECTRIC_FEATURES
            or vehicle.powertrain is Powertrain.ELECTRIC
        )
    }
