"""Client for the Ford Connect Query API."""

from typing import Any

from mashumaro import DataClassDictMixin
from mashumaro.exceptions import MissingField

from .auth import AbstractAuth
from .exceptions import FordConnectError
from .models import Telemetry, Vehicle


class FordConnect:
    """Client for the vehicle the access token is bound to."""

    def __init__(self, auth: AbstractAuth) -> None:
        """Initialize the client."""
        self._auth = auth

    async def async_get_vehicle(self) -> Vehicle:
        """Return the vehicle's identity."""
        return _parse(Vehicle, await self._auth.get_json("garage"))

    async def async_get_telemetry(self) -> Telemetry:
        """Return the vehicle's latest telemetry."""
        return _parse(Telemetry, await self._auth.get_json("telemetry"))


def _parse[T: DataClassDictMixin](model: type[T], data: Any) -> T:
    """Turn a response the models cannot read into a library error."""
    try:
        return model.from_dict(data)
    except (MissingField, ValueError) as err:
        raise FordConnectError(f"Unexpected response: {err}") from err
