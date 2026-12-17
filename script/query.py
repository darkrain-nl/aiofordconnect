"""Print a vehicle's identity and telemetry from a live access token."""

import asyncio
import os
from datetime import datetime
from pprint import pprint

from aiohttp import ClientSession

from aiofordconnect import AbstractAuth, FordConnect


class TokenAuth(AbstractAuth):
    """Auth that uses the token from FORD_ACCESS_TOKEN."""

    async def async_get_access_token(self) -> str:
        """Return the token from the environment."""
        return os.environ["FORD_ACCESS_TOKEN"]


async def main() -> None:
    """Query the API once and print the parsed models."""
    async with ClientSession() as session:
        client = FordConnect(TokenAuth(session))
        pprint(await client.async_get_vehicle())
        telemetry = await client.async_get_telemetry()
        pprint(telemetry)
        if (configurations := telemetry.metrics.configurations) and (
            setting := configurations.xev_departure_schedules_setting
        ):
            print(
                "Next departure:",
                setting.value.next_departure(datetime.now().astimezone()),
            )


asyncio.run(main())
