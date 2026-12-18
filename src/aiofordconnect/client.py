"""Client for the Ford Connect Query API."""

import logging
from datetime import datetime, timedelta
from typing import Any

from mashumaro import DataClassDictMixin
from mashumaro.exceptions import MissingField

from .auth import AbstractAuth
from .exceptions import FordConnectError
from .models import Metric, Telemetry, Vehicle

_LOGGER = logging.getLogger(__name__)

STALE_METRIC_AGE = timedelta(hours=1)


class FordConnect:
    """Client for the vehicle the access token is bound to."""

    def __init__(self, auth: AbstractAuth) -> None:
        """Initialize the client."""
        self._auth = auth

    async def async_get_garage_json(self) -> dict[str, Any]:
        """Return the unparsed garage response, for diagnostics."""
        return await self._get_object("garage")

    async def async_get_telemetry_json(self) -> dict[str, Any]:
        """Return the unparsed telemetry response, for diagnostics."""
        return await self._get_object("telemetry")

    async def async_get_vehicle(self) -> Vehicle:
        """Return the vehicle's identity."""
        return _parse(Vehicle, await self.async_get_garage_json())

    async def async_get_telemetry(self) -> Telemetry:
        """Return the vehicle's latest telemetry."""
        telemetry = _parse(Telemetry, await self.async_get_telemetry_json())
        _log_telemetry(telemetry)
        return telemetry

    async def _get_object(self, path: str) -> dict[str, Any]:
        """Return a response that must be a JSON object."""
        if not isinstance(data := await self._auth.get_json(path), dict):
            raise FordConnectError(f"Unexpected response: {type(data).__name__}")
        return data


def _parse[T: DataClassDictMixin](model: type[T], data: dict[str, Any]) -> T:
    """Turn a response the models cannot read into a library error."""
    try:
        return model.from_dict(data)
    except (MissingField, ValueError) as err:
        raise FordConnectError(f"Unexpected response: {err}") from err


def _log_telemetry(telemetry: Telemetry) -> None:
    """Log which metrics are missing or lag the telemetry's update time."""
    if not _LOGGER.isEnabledFor(logging.DEBUG):
        return
    _LOGGER.debug("Telemetry updated at %s", telemetry.update_time.isoformat())
    if missing := [
        name for name, value in vars(telemetry.metrics).items() if not value
    ]:
        _LOGGER.debug("Missing metrics: %s", ", ".join(missing))
    if stale := [
        f"{name} at {oldest.isoformat()}"
        for name, value in vars(telemetry.metrics).items()
        if (oldest := _oldest_report(value))
        and oldest < telemetry.update_time - STALE_METRIC_AGE
    ]:
        _LOGGER.debug(
            "Metrics over %s behind the telemetry: %s",
            STALE_METRIC_AGE,
            ", ".join(stale),
        )


def _oldest_report(value: object) -> datetime | None:
    """Return the oldest update time of a metric or list of metrics."""
    return min(
        (
            report.update_time
            for report in (value if isinstance(value, list) else [value])
            if isinstance(report, Metric)
        ),
        default=None,
    )
