"""Lifetime of the owner's consent to share the vehicle's data."""

import base64
import binascii
import json
from datetime import UTC, datetime, timedelta

from .exceptions import FordConnectError

CONSENT_LIFETIME = timedelta(days=365)


def consent_expires(id_token: str) -> datetime | None:
    """Return when the consent runs out, None if the token has no auth_time."""
    try:
        segment = id_token.split(".")[1]
        payload = json.loads(
            base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))
        )
    except (IndexError, binascii.Error, ValueError) as err:
        raise FordConnectError(f"Unreadable id_token: {err}") from err
    if not isinstance(payload, dict):
        raise FordConnectError("Unreadable id_token: payload is not an object")
    if (auth_time := payload.get("auth_time")) is None:
        return None
    if not isinstance(auth_time, int | float):
        raise FordConnectError(f"Unreadable id_token: auth_time {auth_time!r}")
    return datetime.fromtimestamp(auth_time, UTC) + CONSENT_LIFETIME
