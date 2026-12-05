"""Tests for connection service workflows and status transitions."""

import pytest
from unittest.mock import MagicMock
from core.device_model import NetworkDevice, ConnectionStatus
from core.device_registry import DeviceRegistry
from services.adb_service import ConnectedADBDevice
from services.connection_service import ConnectionService


def test_connection_workflow_authorized():
    registry = DeviceRegistry()
    mock_adb = MagicMock()
    mock_adb.connect_device.return_value = (True, "connected to 192.168.1.55:5555")
    mock_adb.list_devices.return_value = [
        ConnectedADBDevice(
            serial="192.168.1.55:5555",
            state="device",
            model="Pixel_8"
        )
    ]

    service = ConnectionService(mock_adb, registry)
    dev = NetworkDevice(
        device_id="dev1",
        ip_address="192.168.1.55",
        adb_connect_port=5555
    )
    registry.add_or_update(dev)

    success, msg = service.connect(dev, 5555)
    assert success is True
    assert dev.android_connection_status == ConnectionStatus.CONNECTED
    assert dev.adb_serial == "192.168.1.55:5555"
    assert dev.is_mirror_eligible is True


def test_connection_workflow_unauthorized():
    registry = DeviceRegistry()
    mock_adb = MagicMock()
    mock_adb.connect_device.return_value = (True, "connected to 192.168.1.55:5555")
    mock_adb.list_devices.return_value = [
        ConnectedADBDevice(
            serial="192.168.1.55:5555",
            state="unauthorized"
        )
    ]

    service = ConnectionService(mock_adb, registry)
    dev = NetworkDevice(
        device_id="dev1",
        ip_address="192.168.1.55",
        adb_connect_port=5555
    )
    registry.add_or_update(dev)

    success, msg = service.connect(dev, 5555)
    assert success is False
    assert dev.android_connection_status == ConnectionStatus.CONNECTION_FAILED
    assert "unauthorized" in msg.lower()
    assert dev.is_mirror_eligible is False


def test_disconnect_workflow():
    registry = DeviceRegistry()
    mock_adb = MagicMock()
    mock_adb.disconnect_device.return_value = (True, "disconnected 192.168.1.55:5555")

    service = ConnectionService(mock_adb, registry)
    dev = NetworkDevice(
        device_id="dev1",
        ip_address="192.168.1.55",
        adb_serial="192.168.1.55:5555",
        android_connection_status=ConnectionStatus.CONNECTED
    )
    registry.add_or_update(dev)

    success, msg = service.disconnect(dev)
    assert success is True
    assert dev.android_connection_status == ConnectionStatus.DISCONNECTED
    assert dev.adb_serial is None
