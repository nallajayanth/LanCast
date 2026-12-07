"""Tests for device classification and Android detection."""

import pytest
from core.device_model import NetworkDevice, DeviceCategory, ServiceInfo
from core.device_classifier import DeviceClassifier


def test_classify_android_adb_mdns():
    dev = NetworkDevice(
        device_id="dev1",
        ip_address="192.168.1.30",
        advertised_services=[
            ServiceInfo(
                service_type="_adb-tls-pairing._tcp.local.",
                name="adb-pair-test",
                port=41234
            )
        ]
    )
    cat, conf, is_android, adb_avail = DeviceClassifier.classify(dev)
    assert cat == DeviceCategory.MOBILE
    assert conf >= 0.95
    assert is_android is True
    assert adb_avail is True


def test_classify_printer():
    dev = NetworkDevice(
        device_id="dev2",
        ip_address="192.168.1.40",
        hostname="HP-LaserJet-Pro",
        advertised_services=[
            ServiceInfo(
                service_type="_ipp._tcp.local.",
                name="hp_printer",
                port=631
            )
        ]
    )
    cat, conf, is_android, _ = DeviceClassifier.classify(dev)
    assert cat == DeviceCategory.PRINTER
    assert is_android is False


def test_classify_smart_tv():
    dev = NetworkDevice(
        device_id="dev3",
        ip_address="192.168.1.55",
        hostname="Sony-Bravia-4K",
        advertised_services=[
            ServiceInfo(
                service_type="_googlecast._tcp.local.",
                name="sony_cast",
                port=8009
            )
        ]
    )
    cat, conf, _, _ = DeviceClassifier.classify(dev)
    assert cat == DeviceCategory.SMART_TV


def test_classify_iot_espressif():
    dev = NetworkDevice(
        device_id="dev4",
        ip_address="192.168.1.80",
        manufacturer="Espressif (ESP32/ESP8266)"
    )
    cat, conf, is_android, _ = DeviceClassifier.classify(dev)
    assert cat == DeviceCategory.IOT
    assert is_android is False


def test_classify_computer():
    dev = NetworkDevice(
        device_id="dev5",
        ip_address="192.168.1.95",
        hostname="DESKTOP-WIN11-PC",
        manufacturer="Dell"
    )
    cat, conf, is_android, _ = DeviceClassifier.classify(dev)
    assert cat == DeviceCategory.COMPUTER
    assert is_android is False


def test_classify_android_hotspot_gateway():
    dev = NetworkDevice(
        device_id="dev6",
        ip_address="10.254.230.145",
        hostname="Gateway / Hotspot (realme 12x 5G)",
        manufacturer="Randomized MAC (Privacy)",
        discovery_sources={"Gateway", "WindowsARP"},
    )
    cat, conf, is_android, _ = DeviceClassifier.classify(dev)
    assert cat == DeviceCategory.MOBILE
    assert is_android is True
