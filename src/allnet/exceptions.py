"""Exceptions raised by the ALLNET client."""

from __future__ import annotations


class AllnetError(Exception):
    """Base class for ALLNET client exceptions."""


class AllnetConnectionError(AllnetError):
    """Raised when the device cannot be reached."""


class AllnetAuthenticationError(AllnetError):
    """Raised when the device rejects credentials."""


class AllnetUnsupportedFirmwareError(AllnetError):
    """Raised when the JSON API is missing or unsupported."""


class AllnetInvalidResponseError(AllnetError):
    """Raised when a device response cannot be parsed safely."""


class AllnetCommandError(AllnetError):
    """Raised when a device command fails."""

