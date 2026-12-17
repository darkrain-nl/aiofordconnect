"""Features a vehicle supports, from its powertrain and telemetry."""

from collections.abc import Callable
from enum import StrEnum

from .models import Metrics, Powertrain, Telemetry, Vehicle, VehicleWheel


class Feature(StrEnum):
    """Group of values a vehicle can report."""

    EV_BATTERY = "ev_battery"
    CHARGING = "charging"
    DEPARTURE_SCHEDULE = "departure_schedule"
    LOW_VOLTAGE_BATTERY = "low_voltage_battery"
    ODOMETER = "odometer"
    OUTSIDE_TEMPERATURE = "outside_temperature"
    DOOR_LOCK = "door_lock"
    DOORS = "doors"
    HOOD = "hood"
    WINDOWS = "windows"
    TIRE_PRESSURE = "tire_pressure"
    POSITION = "position"


ELECTRIC_FEATURES = {
    Feature.EV_BATTERY,
    Feature.CHARGING,
    Feature.DEPARTURE_SCHEDULE,
}

REPORTED: dict[Feature, Callable[[Metrics], bool]] = {
    Feature.EV_BATTERY: lambda metrics: (
        metrics.xev_battery_state_of_charge is not None
        or metrics.xev_battery_range is not None
    ),
    Feature.CHARGING: lambda metrics: (
        metrics.xev_battery_charge_display_status is not None
        or metrics.xev_plug_charger_status is not None
    ),
    Feature.DEPARTURE_SCHEDULE: lambda metrics: (
        metrics.configurations is not None
        and metrics.configurations.xev_departure_schedules_setting is not None
    ),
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
    Feature.POSITION: lambda metrics: metrics.position is not None,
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
