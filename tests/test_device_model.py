"""Tests for device model and data structures."""

import pytest
from datetime import datetime
from core.device_model import (
    NetworkDevice, DeviceCategory, OnlineStatus, ServiceInfo,
    PairingStatus, ConnectionStatus
)


def test_device_model_creation():
    dev = NetworkDevice(
        device_id="mac_112233445566",
        ip_address="192.168.1.50",
        mac_address="11:22:33:44:55:66",
        hostname="MyPhone.local",
        manufacturer="Samsung",
        device_category=DeviceCategory.MOBILE,
        online_status=OnlineStatus.ONLINE,
    )
    assert dev.device_id == "mac_112233445566"
    assert dev.ip_address == "192.168.1.50"
    assert dev.mac_address == "11:22:33:44:55:66"
    assert dev.display_name == "MyPhone"
    assert dev.device_category == DeviceCategory.MOBILE
    assert not dev.is_mirror_eligible


def test_mirror_eligibility():
    dev = NetworkDevice(
        device_id="mac_aabbccddeeff",
        ip_address="192.168.1.60",
        is_android=True,
        android_connection_status=ConnectionStatus.CONNECTED,
        adb_serial="192.168.1.60:5555"
    )
    assert dev.is_mirror_eligible is True

    # If disconnected, must not be eligible
    dev.android_connection_status = ConnectionStatus.DISCONNECTED
    assert dev.is_mirror_eligible is False


def test_device_to_dict():
    service = ServiceInfo(
        service_type="_adb-tls-connect._tcp.local.",
        name="adb-1234",
        port=44555,
        properties={"v": "1"}
    )
    dev = NetworkDevice(
        device_id="mac_111111111111",
        ip_address="10.0.0.5",
        advertised_services=[service],
    )
    d = dev.to_dict()
    assert d["device_id"] == "mac_111111111111"
    assert d["ip_address"] == "10.0.0.5"
    assert len(d["advertised_services"]) == 1
    assert d["advertised_services"][0]["port"] == 44555
