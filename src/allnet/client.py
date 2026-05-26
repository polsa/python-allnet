"""Async client for ALLNET JSON API devices."""
from __future__ import annotations

import asyncio
from types import TracebackType
from typing import Any, Self

import aiohttp
from aiohttp import BasicAuth, ClientSession, ClientTimeout

from .exceptions import (
    AllnetAuthenticationError,
    AllnetCommandError,
    AllnetConnectionError,
    AllnetInvalidResponseError,
    AllnetUnsupportedFirmwareError,
)
from .models import Channel, ChannelState, DeviceInfo, DeviceProfile
from .parser import parse_channel_state, parse_channels, parse_device_info

READ_ENDPOINT = "/xml/json.php"
SWITCH_ENDPOINT = "/xml/jsonswitch.php"


class AllnetClient:
    """Async client for an ALLNET JSON API device."""

    def __init__(
        self,
        host: str,
        *,
        username: str | None = None,
        password: str | None = None,
        use_ssl: bool = False,
        profile: DeviceProfile = DeviceProfile.AUTO,
        session: ClientSession | None = None,
        timeout: float = 10.0,
    ) -> None:
        """Initialize the client."""
        self.host = host
        self.username = username
        self.password = password
        self.use_ssl = use_ssl
        self.profile = profile
        self.timeout = timeout
        self._session = session
        self._owns_session = session is None
        self._auth = BasicAuth(username, password or "") if username else None

    @property
    def base_url(self) -> str:
        """Return the normalized base URL for the device."""
        scheme = "https" if self.use_ssl else "http"
        return f"{scheme}://{self.host}"

    def _get_session(self) -> ClientSession:
        """Return (or create) the underlying aiohttp session."""
        if self._session is None:
            self._session = ClientSession()
        return self._session

    async def _request(self, path: str, params: dict[str, str] | None = None) -> Any:
        """Perform a GET request and return the parsed JSON body."""
        session = self._get_session()
        url = f"{self.base_url}{path}"
        timeout = ClientTimeout(total=self.timeout)
        try:
            async with session.get(url, params=params, auth=self._auth, timeout=timeout) as resp:
                if resp.status == 401:
                    raise AllnetAuthenticationError("HTTP 401 Unauthorized")
                if resp.status == 403:
                    raise AllnetAuthenticationError("HTTP 403 Forbidden")
                if resp.status == 404:
                    raise AllnetUnsupportedFirmwareError("JSON API not found (HTTP 404)")
                resp.raise_for_status()
                try:
                    return await resp.json(content_type=None)
                except Exception as err:
                    raise AllnetInvalidResponseError(f"Invalid JSON: {err}") from err
        except (
            AllnetAuthenticationError,
            AllnetUnsupportedFirmwareError,
            AllnetInvalidResponseError,
        ):
            raise
        except aiohttp.ClientConnectionError as err:
            raise AllnetConnectionError(f"Cannot connect to {self.host}: {err}") from err
        except asyncio.TimeoutError as err:
            raise AllnetConnectionError(f"Timeout connecting to {self.host}") from err
        except aiohttp.ClientError as err:
            raise AllnetConnectionError(f"HTTP error: {err}") from err

    async def async_get_device_info(self) -> DeviceInfo:
        """Return device information from the JSON API."""
        data = await self._request(READ_ENDPOINT, {"mode": "info"})
        return parse_device_info(data)

    async def async_get_channels(self) -> tuple[Channel, ...]:
        """Return discovered channels from the JSON API."""
        data = await self._request(READ_ENDPOINT, {"mode": "all"})
        return parse_channels(data)

    async def async_get_channel_state(self, channel_id: str) -> ChannelState:
        """Return one channel state."""
        data = await self._request(SWITCH_ENDPOINT, {"id": channel_id})
        return parse_channel_state(data, channel_id)

    async def async_set_channel_state(
        self,
        channel_id: str,
        state: bool | float,
    ) -> ChannelState:
        """Set one channel state and return the command response."""
        if state is True or state == 1.0:
            set_value = "1"
        elif state is False or state == 0.0:
            set_value = "0"
        else:
            set_value = str(state)
        try:
            data = await self._request(SWITCH_ENDPOINT, {"id": channel_id, "set": set_value})
        except AllnetConnectionError as err:
            raise AllnetCommandError(f"Command failed for channel {channel_id}: {err}") from err
        return parse_channel_state(data, channel_id)

    async def async_close(self) -> None:
        """Close owned resources."""
        if self._session is not None and self._owns_session:
            await self._session.close()
            self._session = None

    async def __aenter__(self) -> Self:
        """Return the client as an async context manager."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close owned resources when leaving the async context manager."""
        await self.async_close()
