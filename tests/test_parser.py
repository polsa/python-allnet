"""Tests for the ALLNET JSON parser module."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from allnet.exceptions import AllnetInvalidResponseError
from allnet.models import ChannelCapability, ChannelKind, DeviceProfile
from allnet.parser import parse_channel_state, parse_channels, parse_device_info

FIXTURES = Path(__file__).parent / "fixtures" / "msr"


def load_fixture(name: str) -> Any:
    """Load a JSON fixture from the fixtures directory."""
    return json.loads((FIXTURES / name).read_text())


# ---------------------------------------------------------------------------
# parse_device_info
# ---------------------------------------------------------------------------

class TestParseDeviceInfo:
    def test_full_info_unique_id(self) -> None:
        data = load_fixture("info.json")
        info = parse_device_info(data)
        assert info.unique_id == "000fc9aabbcc"

    def test_full_info_model(self) -> None:
        data = load_fixture("info.json")
        info = parse_device_info(data)
        assert info.model == "ALL3500"

    def test_full_info_mac_address(self) -> None:
        data = load_fixture("info.json")
        info = parse_device_info(data)
        assert info.mac_address == "00:0F:C9:AA:BB:CC"

    def test_full_info_sw_version(self) -> None:
        data = load_fixture("info.json")
        info = parse_device_info(data)
        assert info.sw_version == "335.1111"

    def test_full_info_hw_version(self) -> None:
        data = load_fixture("info.json")
        info = parse_device_info(data)
        assert info.hw_version == "0.02"

    def test_full_info_profile(self) -> None:
        data = load_fixture("info.json")
        info = parse_device_info(data)
        assert info.profile == DeviceProfile.MSR

    def test_fallback_no_mac_unique_id_not_empty(self) -> None:
        data = load_fixture("infomin.json")
        info = parse_device_info(data)
        assert isinstance(info.unique_id, str)
        assert info.unique_id != ""

    def test_fallback_no_mac_mac_address_is_none(self) -> None:
        data = load_fixture("infomin.json")
        info = parse_device_info(data)
        assert info.mac_address is None

    def test_wrong_input_type_raises(self) -> None:
        with pytest.raises(AllnetInvalidResponseError):
            parse_device_info("not a dict")  # type: ignore[arg-type]

    def test_none_input_raises(self) -> None:
        with pytest.raises(AllnetInvalidResponseError):
            parse_device_info(None)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# parse_channels — sensors
# ---------------------------------------------------------------------------

class TestParseChannelsSensors:
    def test_returns_four_channels(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        assert len(channels) == 4

    def test_temperature_kind(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        temp = channels[0]
        assert temp.kind == ChannelKind.SENSOR

    def test_temperature_unit(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        temp = channels[0]
        assert temp.unit == "°C"

    def test_temperature_value(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        temp = channels[0]
        # 22.50 — not a whole number, so float
        assert temp.value == 22.5
        assert isinstance(temp.value, float)

    def test_motion_kind(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        motion = channels[1]
        assert motion.kind == ChannelKind.BINARY_SENSOR

    def test_motion_unit_is_none(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        motion = channels[1]
        assert motion.unit is None

    def test_motion_value(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        motion = channels[1]
        assert motion.value == 0
        assert isinstance(motion.value, int)

    def test_motion_read_capability(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        motion = channels[1]
        assert ChannelCapability.READ in motion.capabilities

    def test_contact_kind(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        contact = channels[2]
        assert contact.kind == ChannelKind.BINARY_SENSOR

    def test_co2_kind(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        co2 = channels[3]
        assert co2.kind == ChannelKind.SENSOR

    def test_co2_value_is_none_on_error(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        co2 = channels[3]
        assert co2.value is None

    def test_co2_unit(self) -> None:
        data = load_fixture("sensor.json")
        channels = parse_channels(data)
        co2 = channels[3]
        assert co2.unit == "ppm"


# ---------------------------------------------------------------------------
# parse_channels — actors
# ---------------------------------------------------------------------------

class TestParseChannelsActors:
    def test_returns_two_channels(self) -> None:
        data = load_fixture("actor.json")
        channels = parse_channels(data)
        assert len(channels) == 2

    def test_both_are_switch(self) -> None:
        data = load_fixture("actor.json")
        channels = parse_channels(data)
        for ch in channels:
            assert ch.kind == ChannelKind.SWITCH

    def test_write_capability(self) -> None:
        data = load_fixture("actor.json")
        channels = parse_channels(data)
        for ch in channels:
            assert ChannelCapability.WRITE in ch.capabilities

    def test_toggle_capability(self) -> None:
        data = load_fixture("actor.json")
        channels = parse_channels(data)
        for ch in channels:
            assert ChannelCapability.TOGGLE in ch.capabilities

    def test_value_is_zero(self) -> None:
        data = load_fixture("actor.json")
        channels = parse_channels(data)
        for ch in channels:
            assert ch.value == 0

    def test_disabled_channel_skipped(self) -> None:
        data = load_fixture("actor.json")
        channels = parse_channels(data)
        ids = [ch.id for ch in channels]
        assert "8" not in ids


# ---------------------------------------------------------------------------
# parse_channels — edge cases
# ---------------------------------------------------------------------------

class TestParseChannelsEdgeCases:
    def test_empty_list_returns_empty_tuple(self) -> None:
        channels = parse_channels([])
        assert channels == ()

    def test_non_list_raises(self) -> None:
        with pytest.raises(AllnetInvalidResponseError):
            parse_channels({"channels": []})  # type: ignore[arg-type]

    def test_non_list_string_raises(self) -> None:
        with pytest.raises(AllnetInvalidResponseError):
            parse_channels("bad")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# parse_channel_state
# ---------------------------------------------------------------------------

class TestParseChannelState:
    def test_status_off(self) -> None:
        data = load_fixture("actor_status_6.json")
        state = parse_channel_state(data, "6")
        assert state.value == 0

    def test_channel_id(self) -> None:
        data = load_fixture("actor_status_6.json")
        state = parse_channel_state(data, "6")
        assert state.channel_id == "6"

    def test_status_on(self) -> None:
        data = load_fixture("actor_status_6_on.json")
        state = parse_channel_state(data, "6")
        assert state.value == 1

    def test_error_result_value_is_none(self) -> None:
        data = {"result": {"id": "6", "error": 1, "status": 0}}
        state = parse_channel_state(data, "6")
        assert state.value is None

    def test_missing_status_value_is_none(self) -> None:
        data = {"result": {"id": "6", "error": 0}}
        state = parse_channel_state(data, "6")
        assert state.value is None
