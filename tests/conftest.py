import asyncio
import json
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer

from aiofordconnect import AbstractAuth, FordConnect

FIXTURES = Path(__file__).parent / "fixtures"


class StaticAuth(AbstractAuth):
    """Auth that hands out a fixed access token."""

    async def async_get_access_token(self) -> str:
        """Return the test token."""
        return "test-token"


class FakeApi:
    """Serves one canned response per path and records request headers."""

    def __init__(self) -> None:
        self.responses: dict[str, web.Response] = {}
        self.authorization: list[str | None] = []
        self.delay = 0.0

    async def handle(self, request: web.Request) -> web.Response:
        """Record the request and return the canned response."""
        self.authorization.append(request.headers.get("Authorization"))
        await asyncio.sleep(self.delay)
        return self.responses[request.match_info["path"]]

    def reply(
        self,
        path: str,
        payload: Any = None,
        status: int = 200,
        headers: dict[str, str] | None = None,
    ) -> None:
        """Set the response for a path."""
        self.responses[path] = web.Response(
            status=status,
            text=payload if isinstance(payload, str) else json.dumps(payload),
            headers=headers,
        )


def load_fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def api() -> FakeApi:
    return FakeApi()


@pytest.fixture
async def client(api: FakeApi) -> AsyncIterator[FordConnect]:
    app = web.Application()
    app.router.add_get("/{path:.+}", api.handle)
    async with TestServer(app) as server, ClientSession() as session:
        yield FordConnect(StaticAuth(session, str(server.make_url(""))))
