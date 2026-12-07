"""Tests for ADB service commands and device list parsing."""

import pytest
from unittest.mock import patch, MagicMock
from services.adb_service import ADBService, ConnectedADBDevice
from core.exceptions import ADBNotFoundError


def test_parse_adb_devices_output():
    mock_stdout = """List of devices attached
192.168.1.55:5555      device product:husky model:Pixel_8_Pro device:husky transport_id:1
emulator-5554          device product:sdk_gphone64_x86_64 model:sdk_gphone64_x86_64 device:emu64x transport_id:2
192.168.1.66:41235     unauthorized transport_id:3
"""
    mock_proc = MagicMock()
    mock_proc.returncode = 0
    mock_proc.stdout = mock_stdout

    service = ADBService("/mock/adb.exe")
    with patch("subprocess.run", return_value=mock_proc):
        with patch.object(service, "get_executable", return_value="/mock/adb.exe"):
            devices = service.list_devices()
            assert len(devices) == 3

            assert devices[0].serial == "192.168.1.55:5555"
            assert devices[0].state == "device"
            assert devices[0].model == "Pixel_8_Pro"

            assert devices[1].serial == "emulator-5554"
            assert devices[1].state == "device"

            assert devices[2].serial == "192.168.1.66:41235"
            assert devices[2].state == "unauthorized"


def test_adb_pair_success():
    service = ADBService("/mock/adb.exe")
    mock_proc = MagicMock()
    mock_proc.returncode = 0
    mock_proc.stdout = "Successfully paired to 192.168.1.55:37123 [guid=adb-1234]"
    mock_proc.stderr = ""

    with patch("subprocess.run", return_value=mock_proc):
        with patch.object(service, "get_executable", return_value="/mock/adb.exe"):
            success, msg = service.pair_device("192.168.1.55", 37123, "123456")
            assert success is True
            assert "Successfully paired" in msg


def test_adb_pair_failure():
    service = ADBService("/mock/adb.exe")
    mock_proc = MagicMock()
    mock_proc.returncode = 1
    mock_proc.stdout = ""
    mock_proc.stderr = "Failed: Wrong password or connection was reset."

    with patch("subprocess.run", return_value=mock_proc):
        with patch.object(service, "get_executable", return_value="/mock/adb.exe"):
            success, msg = service.pair_device("192.168.1.55", 37123, "999999")
            assert success is False
            assert "Failed" in msg


def test_missing_adb_raises_exception():
    service = ADBService()
    with patch.object(service, "find_adb_executable", return_value=None):
        with pytest.raises(ADBNotFoundError):
            service.get_executable()


def test_parse_adb_mdns_services():
    mock_stdout = """List of discovered mdns services
adb-R58M1234-xyz\t_adb-tls-connect._tcp\t10.10.26.50:38421
adb-R58M1234-pair\t_adb-tls-pairing._tcp\t10.10.26.50:41992
"""
    mock_proc = MagicMock()
    mock_proc.returncode = 0
    mock_proc.stdout = mock_stdout

    service = ADBService("/mock/adb.exe")
    with patch("subprocess.run", return_value=mock_proc):
        with patch.object(service, "get_executable", return_value="/mock/adb.exe"):
            services = service.list_mdns_services()
            assert len(services) == 2
            assert services[0].service_type == "_adb-tls-connect._tcp"
            assert services[0].ip_address == "10.10.26.50"
            assert services[0].port == 38421
            assert services[1].service_type == "_adb-tls-pairing._tcp"
            assert services[1].port == 41992
