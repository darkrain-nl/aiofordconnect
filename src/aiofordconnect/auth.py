"""Authentication for the Ford Connect Query API."""

from abc import ABC, abstractmethod
from http import HTTPStatus
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .exceptions import (
    FordConnectAuthenticationError,
    FordConnectConnectionError,
    FordConnectError,
    FordConnectRateLimitError,
)

API_URL = "https://api.vehicle.ford.com/fcon-query/v1"
REQUEST_TIMEOUT = ClientTimeout(total=30)


class AbstractAuth(ABC):
    """Abstract class to make authenticated requests."""

    def __init__(self, websession: ClientSession, host: str = API_URL) -> None:
        """Initialize the auth."""
        self._websession = websession
        self._host = host

    @abstractmethod
    async def async_get_access_token(self) -> str:
        """Return a valid access token."""

    async def get_json(self, path: str) -> Any:
        """Make an authenticated GET request and return the JSON body."""
        try:
            async with self._websession.get(
                f"{self._host}/{path}",
                headers={
                    "Authorization": (f"Bearer {await self.async_get_access_token()}")
                },
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status in {
                    HTTPStatus.UNAUTHORIZED,
                    HTTPStatus.FORBIDDEN,
                }:
                    raise FordConnectAuthenticationError(await response.text())
                if response.status == HTTPStatus.TOO_MANY_REQUESTS:
                    raise FordConnectRateLimitError(await response.text())
                if not response.ok:
                    raise FordConnectError(
                        f"{response.status}: {await response.text()}"
                    )
                return await response.json(content_type=None)
        except (ClientError, TimeoutError) as err:
            raise FordConnectConnectionError(str(err)) from err
