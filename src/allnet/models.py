"""Data models for ALLNET JSON API devices."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class DeviceProfile(StrEnum):
    """Supported ALLNET JSON API profiles."""

    AUTO = "auto"
    MSR = "msr"
    MANAGED_SWITCH = "managed_switch"


class ChannelKind(StrEnum):
    """High-level channel kind."""

    SENSOR = "sensor"
    BINARY_SENSOR = "binary_sensor"
    SWITCH = "switch"
    NUMBER = "number"
    UNKNOWN = "unknown"


class ChannelCapability(StrEnum):
    """Channel capability exposed by a device."""

    READ = "read"
    WRITE = "write"
    TOGGLE = "toggle"
    ANALOG_WRITE = "analog_write"


@dataclass(frozen=True, slots=True)
class DeviceInfo:
    """Information that identifies one ALLNET JSON API endpoint."""

    profile: DeviceProfile
    unique_id: str
    name: str | None = None
    model: str | None = None
    manufacturer: str = "ALLNET"
    sw_version: str | None = None
    hw_version: str | None = None
    serial_number: str | None = None
    mac_address: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Channel:
    """A discovered ALLNET channel."""

    id: str
    kind: ChannelKind
    name: str
    value: str | int | float | bool | None = None
    unit: str | None = None
    description: str | None = None
    capabilities: frozenset[ChannelCapability] = frozenset()
    enabled: bool = True
    device_identifier: str | None = None
    connection_path: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ChannelState:
    """Current or command-response state for one channel."""

    channel_id: str
    value: str | int | float | bool | None
    raw: dict[str, Any] = field(default_factory=dict)

