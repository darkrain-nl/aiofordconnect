import base64
import json
from datetime import UTC, datetime

import pytest

from aiofordconnect import FordConnectError, consent_expires


def _token(payload: object) -> str:
    return ".".join(
        (
            "eyJhbGciOiJSUzI1NiJ9",
            base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("="),
            "signature",
        )
    )


def test_consent_expires_a_year_after_auth_time() -> None:
    assert consent_expires(
        _token({"auth_time": int(datetime(2026, 12, 17, tzinfo=UTC).timestamp())})
    ) == datetime(2027, 12, 17, tzinfo=UTC)


def test_no_auth_time() -> None:
    assert consent_expires(_token({"sub": "owner"})) is None


@pytest.mark.parametrize(
    "token",
    [
        "no-dots",
        "header.%%%.signature",
        "header.bm90IGpzb24.signature",
        _token(["not", "an", "object"]),
        _token({"auth_time": "yesterday"}),
    ],
    ids=["one_segment", "bad_base64", "not_json", "not_object", "bad_auth_time"],
)
def test_unreadable_token(token: str) -> None:
    with pytest.raises(FordConnectError, match="Unreadable id_token"):
        consent_expires(token)
