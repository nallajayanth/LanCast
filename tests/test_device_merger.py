"""Tests for device merging, deduplication, and identity preservation."""

import pytest
from datetime import datetime, timedelta
from core.device_model import NetworkDevice, OnlineStatus, ServiceInfo, DeviceCategory
from core.device_merger import DeviceMerger


def test_find_match_by_mac():
    merger = DeviceMerger()
    existing = {
        "mac_112233445566": NetworkDevice(
            device_id="mac_112233445566",
            ip_address="192.168.1.10",
            mac_address="11:22:33:44:55:66"
        )
    }

    # Candidate with same MAC but different IP (e.g. DHCP renewed)
    candidate = NetworkDevice(
        device_id="mac_112233445566",
        ip_address="192.168.1.15",
        mac_address="11:22:33:44:55:66"
    )

    match = merger.find_match(candidate, existing)
    assert match == "mac_112233445566"


def test_no_match_on_conflicting_mac():
    merger = DeviceMerger()
    existing = {
        "mac_112233445566": NetworkDevice(
            device_id="mac_112233445566",
            ip_address="192.168.1.10",
            mac_address="11:22:33:44:55:66"
        )
    }

    # Candidate with SAME IP but DIFFERENT MAC (two different physical devices)
    candidate = NetworkDevice(
        device_id="mac_998877665544",
        ip_address="192.168.1.10",
        mac_address="99:88:77:66:55:44"
    )

    match = merger.find_match(candidate, existing)
    assert match is None  # Must NOT merge conflicting hardware MACs!


def test_merge_device_attributes():
    merger = DeviceMerger()
    target = NetworkDevice(
        device_id="host_1234",
        ip_address="192.168.1.20",
        discovery_sources={"NeighborTable"},
        online_status=OnlineStatus.UNKNOWN
    )

    update = NetworkDevice(
        device_id="mac_aabbccddeeff",
        ip_address="192.168.1.20",
        mac_address="AA:BB:CC:DD:EE:FF",
        hostname="Pixel-7.local",
        manufacturer="Google",
        discovery_sources={"mDNS", "ARP"},
        online_status=OnlineStatus.ONLINE,
        advertised_services=[
            ServiceInfo(
                service_type="_adb-tls-connect._tcp.local.",
                name="adb-xyz",
                port=38000
            )
        ]
    )

    merged = merger.merge_device(target, update)
    assert merged.mac_address == "AA:BB:CC:DD:EE:FF"
    assert merged.hostname == "Pixel-7.local"
    assert merged.manufacturer == "Google"
    assert "NeighborTable" in merged.discovery_sources
    assert "mDNS" in merged.discovery_sources
    assert "ARP" in merged.discovery_sources
    assert merged.online_status == OnlineStatus.ONLINE
    assert len(merged.advertised_services) == 1
    assert merged.is_android is True


def test_merge_adb_connection_status_and_local_host_preservation():
    from core.device_model import ConnectionStatus, PairingStatus

    merger = DeviceMerger()
    target = NetworkDevice(
        device_id="mac_112233445566",
        ip_address="10.10.26.50",
        mac_address="11:22:33:44:55:66",
        is_android=True,
        android_pairing_status=PairingStatus.PAIRED,
    )
    update = NetworkDevice(
        device_id="host_abc",
        ip_address="10.10.26.50",
        is_android=True,
        android_debugging_available=True,
        android_connection_status=ConnectionStatus.CONNECTED,
        adb_connect_port=38421,
        adb_serial="10.10.26.50:38421",
    )
    merged = merger.merge_device(target, update)
    assert merged.android_connection_status == ConnectionStatus.CONNECTED
    assert merged.android_pairing_status == PairingStatus.PAIRED
    assert merged.adb_serial == "10.10.26.50:38421"
    assert merged.is_mirror_eligible is True
