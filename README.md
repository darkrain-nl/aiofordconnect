# aiofordconnect

Asynchronous client for Ford's
[Connect Query API](https://developer.ford.com/apis/fordconnect-query), with
typed models. It was written to back a Home Assistant integration but works
from any asyncio code. Fully typed (`mypy --strict`, ships `py.typed`) and
tested to 100% branch coverage.

> [!NOTE]
> Checked against one vehicle: a 2027 Ford Puma Gen-E in the EU region.

## What it reads

The API is read-only and takes no VIN: an access token is bound to the one
vehicle its owner consented to.

- `async_get_vehicle()` reads `/garage`: VIN, make, model, model year, engine
  type, color and nickname.
- `async_get_telemetry()` reads `/telemetry`: state of charge (displayed and
  actual), range and maximum range, battery temperature, voltage and current,
  charging and plug state, charger output, charge station power type and
  communication status, trip distance and range regenerated, 12 V battery,
  odometer, outside temperature, ignition, gear lever, door locks, doors,
  hood, windows, tire pressures, position and the departure schedule. Every
  value carries the time the vehicle reported it.

Values newer than this library map to `UNRECOGNIZED` instead of failing the
whole response.

`async_get_garage_json()` and `async_get_telemetry_json()` return the same
responses unparsed, for diagnostics: the telemetry holds far more metrics than
the models read. They include the VIN, `vehicleId` and position, so redact
before sharing.

`parse_telemetry(data)` turns such a raw telemetry response into `Telemetry`,
exactly as `async_get_telemetry()` does. Poll the raw response and parse it
yourself to keep both without a second request: Ford rate limits repeated
telemetry reads.

## Authentication

The library does no OAuth itself. Subclass `AbstractAuth` and return a valid
access token; the caller owns token refresh.

```python
import asyncio

from aiohttp import ClientSession

from aiofordconnect import AbstractAuth, FordConnect


class MyAuth(AbstractAuth):
    async def async_get_access_token(self) -> str:
        return "..."


async def main() -> None:
    async with ClientSession() as session:
        client = FordConnect(MyAuth(session))
        telemetry = await client.async_get_telemetry()
        print(telemetry.metrics.xev_battery_state_of_charge)


asyncio.run(main())
```

Errors are `FordConnectAuthenticationError` (401 or 403),
`FordConnectRateLimitError` (429), `FordConnectServerError` (5xx),
`FordConnectConnectionError` (network or timeout) and `FordConnectError` for
anything else, including a response the models cannot read.

## Debug logging

At debug level the `aiofordconnect` logger records each request's path, HTTP
status (or connection error) and duration, a rate limit response's body and
rate limit headers, and for each telemetry read its update time, the metrics
it lacks and those over an hour (`STALE_METRIC_AGE`) behind it. It never logs
the access token, VIN, `vehicleId` or position.

## Derived values

`Metrics` turns raw reports into the values a caller shows, so every caller
computes them the same way:

- `charging_power`: charger output in W (voltage times current).
- `battery_power`: battery power in W, positive while charging; Ford reports
  the battery current negative while charging.
- `charge_end_time`: when charging ends, only while it is in progress; Ford
  keeps a time to full charge when it is not charging.
- `tire_pressures`: each reported wheel's pressure in kPa, with its placard.
- `is_locked`, `any_door_open`, `any_window_open`, `tire_pressure_problem`,
  `hood_open`, `is_plugged_in`: `True` or `False` from the values that are
  reported, `None` when none is.
- `departure_schedules` and `location`: shortcuts into the nested reports.
- `reports()`: every field's reports as a list, empty when not reported,
  each with its own `update_time`.

`Vehicle.display_name` is the owner's nickname, else make and model.
`supported_wheels(telemetry)` lists the wheels with a tire pressure.
`consent_expires(id_token)` returns when the owner's consent runs out, one
year after the token's `auth_time`; an unreadable token raises
`FordConnectError`.

## Next departure

`DepartureSchedules.next_departure(now)` returns the next departure from the
slots switched on in the FordPass app, or `None` while departure times are off.
`departures(start, end)` lists every departure in a range, for a calendar.
Ford stores the slots in the vehicle's local time, so pass times in the
vehicle's time zone.

Slots are read from `departureLocations[].departureSchedules`, where the
Puma reports them; the spec's top-level `departureSchedules` and UTC slots
have not been seen on a real vehicle and are not read.

## Supported features

`supported_features(vehicle, telemetry)` returns the `Feature`s a vehicle
supports: those its telemetry reports and its `Powertrain` allows. The
powertrain comes from the garage's `engineType`; only `BEV` (`ELECTRIC`) has
been seen so far. Any other engine type is `UNKNOWN` and gets the features
every Ford shares (odometer, doors, locks, windows, tires, position, ...), not
the electric ones. Own a Ford with another engine type? Please
[open an issue](https://github.com/darkrain-nl/aiofordconnect/issues) with its
`engineType` and a redacted telemetry response.

## Checking a real vehicle

```bash
FORD_ACCESS_TOKEN=... uv run script/query.py
```

It only reads, and prints the parsed vehicle, telemetry and next departure.

## Development

```bash
uv sync
uv run ruff format --check . && uv run ruff check . && uv run mypy
uv run pytest
```

See [RELEASING.md](RELEASING.md) for releases.
