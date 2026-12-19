"""Authentication for the Ford Connect Query API."""

import logging
import time
from abc import ABC, abstractmethod
from http import HTTPStatus
from typing import Any

from aiohttp import ClientError, ClientResponse, ClientSession, ClientTimeout

from .exceptions import (
    FordConnectAuthenticationError,
    FordConnectConnectionError,
    FordConnectError,
    FordConnectRateLimitError,
    FordConnectServerError,
)

_LOGGER = logging.getLogger(__name__)

API_URL = "https://api.vehicle.ford.com/fcon-query/v1"
REQUEST_TIMEOUT = ClientTimeout(total=30)
RATE_LIMIT_HEADER_PREFIXES = ("retry-after", "ratelimit", "x-ratelimit")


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
        started = time.monotonic()
        try:
            async with self._websession.get(
                f"{self._host}/{path}",
                headers={
                    "Authorization": (f"Bearer {await self.async_get_access_token()}")
                },
                timeout=REQUEST_TIMEOUT,
            ) as response:
                _LOGGER.debug(
                    "GET %s: HTTP %s in %.3f s",
                    path,
                    response.status,
                    time.monotonic() - started,
                )
                if response.status in {
                    HTTPStatus.UNAUTHORIZED,
                    HTTPStatus.FORBIDDEN,
                }:
                    raise FordConnectAuthenticationError(await response.text())
                if response.status == HTTPStatus.TOO_MANY_REQUESTS:
                    raise FordConnectRateLimitError(await _log_rate_limit(response))
                if response.status >= HTTPStatus.INTERNAL_SERVER_ERROR:
                    raise FordConnectServerError(
                        f"{response.status}: {await response.text()}"
                    )
                if not response.ok:
                    raise FordConnectError(
                        f"{response.status}: {await response.text()}"
                    )
                return await response.json(content_type=None)
        except (ClientError, TimeoutError) as err:
            _LOGGER.debug(
                "GET %s: %r after %.3f s", path, err, time.monotonic() - started
            )
            raise FordConnectConnectionError(str(err)) from err


async def _log_rate_limit(response: ClientResponse) -> str:
    """Log a rate limit response's body and its rate limit headers."""
    body = await response.text()
    _LOGGER.debug(
        "Rate limited, body: %s, headers: %s",
        body,
        {
            name: value
            for name, value in response.headers.items()
            if name.lower().startswith(RATE_LIMIT_HEADER_PREFIXES)
        },
    )
    return body
