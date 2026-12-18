"""Client for the Ford Connect Query API."""

import logging
from datetime import timedelta
from typing import Any

from mashumaro import DataClassDictMixin
from mashumaro.exceptions import MissingField

from .auth import AbstractAuth
from .exceptions import FordConnectError
from .models import Telemetry, Vehicle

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
        """Return the unparsed telemetry response."""
        return await self._get_object("telemetry")

    async def async_get_vehicle(self) -> Vehicle:
        """Return the vehicle's identity."""
        return _parse(Vehicle, await self.async_get_garage_json())

    async def async_get_telemetry(self) -> Telemetry:
        """Return the vehicle's latest telemetry."""
        return parse_telemetry(await self.async_get_telemetry_json())

    async def _get_object(self, path: str) -> dict[str, Any]:
        """Return a response that must be a JSON object."""
        if not isinstance(data := await self._auth.get_json(path), dict):
            raise FordConnectError(f"Unexpected response: {type(data).__name__}")
        return data


def parse_telemetry(data: dict[str, Any]) -> Telemetry:
    """Parse a response from async_get_telemetry_json."""
    telemetry = _parse(Telemetry, data)
    _log_telemetry(telemetry)
    return telemetry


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
    reports = telemetry.metrics.reports()
    if missing := [name for name, metrics in reports.items() if not metrics]:
        _LOGGER.debug("Missing metrics: %s", ", ".join(missing))
    if stale := [
        f"{name} at {oldest.isoformat()}"
        for name, metrics in reports.items()
        if metrics
        and (oldest := min(metric.update_time for metric in metrics))
        < telemetry.update_time - STALE_METRIC_AGE
    ]:
        _LOGGER.debug(
            "Metrics over %s behind the telemetry: %s",
            STALE_METRIC_AGE,
            ", ".join(stale),
        )
