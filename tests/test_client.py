"""Tests for the ALLNET client scaffold."""

from __future__ import annotations

from allnet import AllnetClient, DeviceProfile


def test_base_url_defaults_to_http() -> None:
    """Test base URL normalization defaults."""
    client = AllnetClient("192.0.2.10")

    assert client.base_url == "http://192.0.2.10"
    assert client.profile is DeviceProfile.AUTO


def test_base_url_supports_https() -> None:
    """Test HTTPS base URL normalization."""
    client = AllnetClient("example.local", use_ssl=True)

    assert client.base_url == "https://example.local"

