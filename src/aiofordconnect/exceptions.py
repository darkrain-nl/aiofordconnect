"""Exceptions for the Ford Connect Query API."""


class FordConnectError(Exception):
    """Base exception for aiofordconnect."""


class FordConnectConnectionError(FordConnectError):
    """Raised when the API cannot be reached."""


class FordConnectAuthenticationError(FordConnectError):
    """Raised when the API rejects the access token."""


class FordConnectRateLimitError(FordConnectError):
    """Raised when the API rate limit is exceeded."""


class FordConnectServerError(FordConnectError):
    """Raised when the API fails on its side."""
