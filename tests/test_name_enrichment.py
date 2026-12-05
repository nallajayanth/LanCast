"""Tests for randomized MAC detection, vendor lookup, and mDNS friendly names."""

from core.device_model import ServiceInfo
from discovery.mdns_scanner import extract_friendly_name_from_service
from discovery.vendor_lookup import VendorLookup
from utils.network_utils import is_randomized_mac


def test_randomized_mac_detection():
    # Second hex digit in 2, 6, A, E -> locally administered unicast
    assert is_randomized_mac("DA:A1:19:12:34:56") is True
    assert is_randomized_mac("02:11:22:33:44:55") is True
    # Standard globally unique unicast MAC (bit 1 = 0)
    assert is_randomized_mac("00:1A:11:12:34:56") is False
    assert is_randomized_mac("F0:18:98:11:22:33") is False


def test_vendor_lookup_randomized_fallback():
    vl = VendorLookup.get_instance()
    assert vl.lookup("F0:18:98:11:22:33") == "Apple"
    assert vl.lookup("DA:A1:19:12:34:56") == "Randomized MAC (Privacy)"


def test_extract_friendly_name_from_mdns():
    svc = ServiceInfo(
        service_type="_googlecast._tcp.local.",
        name="Chromecast-abcd._googlecast._tcp.local.",
        port=8009,
        properties={"fn": "Bedroom TV", "md": "Chromecast"},
        hostname="abcd-1234.local",
        ip_address="192.168.1.99",
    )
    assert extract_friendly_name_from_service(svc) == "Bedroom TV"

    svc2 = ServiceInfo(
        service_type="_companion-link._tcp.local.",
        name="Jayanth's iPhone._companion-link._tcp.local.",
        port=49152,
        properties={},
        hostname="12345678-1234-1234-1234-1234567890ab.local",
        ip_address="192.168.1.88",
    )
    assert extract_friendly_name_from_service(svc2) == "Jayanth's iPhone"
