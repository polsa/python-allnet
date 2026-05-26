"""Tests for ALLNET model defaults."""

from __future__ import annotations

from allnet import Channel, ChannelKind, DeviceInfo, DeviceProfile


def test_device_info_defaults_to_allnet_manufacturer() -> None:
    """Test device info defaults."""
    info = DeviceInfo(profile=DeviceProfile.MSR, unique_id="aabbccddeeff")

    assert info.manufacturer == "ALLNET"


def test_channel_defaults_to_enabled() -> None:
    """Test channel defaults."""
    channel = Channel(id="1", kind=ChannelKind.SENSOR, name="Temperature")

    assert channel.enabled is True

