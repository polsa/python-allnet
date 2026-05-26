"""JSON response parsers for ALLNET MSR API."""
from __future__ import annotations

from typing import Any

from .exceptions import AllnetInvalidResponseError
from .models import Channel, ChannelCapability, ChannelKind, ChannelState, DeviceInfo, DeviceProfile


def parse_device_info(data: dict[str, Any]) -> DeviceInfo:
    """Parse device info from the JSON API response."""
    try:
        mac_info = data.get("mac", {})
        mac_address = mac_info.get("eth2") or mac_info.get("ra0") or None
        if mac_address:
            unique_id = mac_address.replace(":", "").lower()
        else:
            unique_id = (
                f"{data.get('devicetype', '')}{data.get('softversion', '')}"
                .lower()
                .replace(".", "_")
                .replace(" ", "_")
            )
        return DeviceInfo(
            profile=DeviceProfile.MSR,
            unique_id=unique_id,
            name=data.get("devicename") or data.get("devicetype"),
            model=data.get("devicetype"),
            sw_version=data.get("softversion"),
            hw_version=data.get("revision"),
            mac_address=mac_address,
            raw=data,
        )
    except (KeyError, TypeError, AttributeError) as err:
        raise AllnetInvalidResponseError(f"Cannot parse device info: {err}") from err


def parse_channels(data: list[dict[str, Any]]) -> tuple[Channel, ...]:
    """Parse channel list from the JSON API response."""
    if not isinstance(data, list):
        raise AllnetInvalidResponseError(
            f"Expected list for channels, got {type(data).__name__}"
        )
    channels: list[Channel] = []
    for item in data:
        try:
            channel = _parse_channel(item)
        except Exception:
            continue
        if channel is not None:
            channels.append(channel)
    return tuple(channels)


def _parse_channel(item: dict[str, Any]) -> Channel | None:
    """Parse a single channel item. Returns None if the channel should be skipped."""
    info = item.get("info", {})

    if info.get("enabled") != "1" or info.get("activ") != "1":
        return None

    channel_id = str(item["id"])
    info_type = str(info.get("type", "1"))
    unit = info.get("unit", "") or ""
    digital_to_text = item.get("digitalToText") or "0::"

    # Determine channel kind
    if info_type == "1":
        if digital_to_text.startswith("1:") and unit == "":
            kind = ChannelKind.BINARY_SENSOR
        else:
            kind = ChannelKind.SENSOR
    elif info_type == "2":
        kind = ChannelKind.SWITCH
    elif info_type == "4":
        kind = ChannelKind.NUMBER
    else:
        kind = ChannelKind.UNKNOWN

    # Parse value
    error = item.get("error", 0)
    raw_value = item.get("value")
    if error != 0 or raw_value == "error":
        value: str | int | float | None = None
    elif isinstance(raw_value, bool):
        value = raw_value
    elif isinstance(raw_value, float):
        value = int(raw_value) if raw_value == int(raw_value) else raw_value
    elif isinstance(raw_value, int):
        value = raw_value
    else:
        try:
            float_val = float(raw_value)
            if float_val == int(float_val):
                value = int(float_val)
            else:
                value = float_val
        except (ValueError, TypeError):
            value = raw_value  # keep as string

    # Determine capabilities
    if kind == ChannelKind.SWITCH:
        capabilities: frozenset[ChannelCapability] = frozenset(
            {ChannelCapability.READ, ChannelCapability.WRITE, ChannelCapability.TOGGLE}
        )
    elif kind == ChannelKind.NUMBER:
        capabilities = frozenset({ChannelCapability.READ, ChannelCapability.ANALOG_WRITE})
    else:
        capabilities = frozenset({ChannelCapability.READ})

    # Build connection path
    connection = item.get("connection", {})
    parts: list[str] = []
    if connection.get("port") and connection["port"] != "0":
        parts.append(f"port:{connection['port']}")
    if connection.get("multiplexer") and connection["multiplexer"] != "0":
        parts.append(f"mux:{connection['multiplexer']}")
    connection_path = "/".join(parts) or None

    device_identifier = str(info.get("chipid", "")) or None

    return Channel(
        id=channel_id,
        kind=kind,
        name=item.get("name", channel_id),
        value=value,
        unit=unit or None,
        description=item.get("description") or None,
        capabilities=capabilities,
        enabled=True,
        device_identifier=device_identifier,
        connection_path=connection_path,
        raw=item,
    )


def parse_channel_state(data: dict[str, Any], channel_id: str) -> ChannelState:
    """Parse channel state from the JSON API response."""
    try:
        result = data.get("result", {})
        error = result.get("error", 0)
        status = result.get("status")
        value: int | None = None if (error != 0 or status is None) else int(status)
        return ChannelState(channel_id=channel_id, value=value, raw=data)
    except (KeyError, TypeError, AttributeError) as err:
        raise AllnetInvalidResponseError(f"Cannot parse channel state: {err}") from err
