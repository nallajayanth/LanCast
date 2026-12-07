"""Tests for DeviceRegistry automatic classification and ID upgrades."""

from core.device_model import DeviceCategory, NetworkDevice
from core.device_registry import DeviceRegistry


def test_registry_classifies_on_first_insert():
    reg = DeviceRegistry()
    # Samsung OUI (F8:0F:41) added from a single source (e.g., ARP only)
    dev = NetworkDevice(
        device_id="mac_f80f41112233",
        ip_address="10.10.26.90",
        mac_address="F8:0F:41:11:22:33",
        discovery_sources={"WindowsARP"},
    )
    stored = reg.add_or_update(dev)
    assert stored.manufacturer == "Samsung"
    assert stored.device_category == DeviceCategory.MOBILE
    assert stored.is_android is True
    assert len(reg.get_android_devices()) == 1


def test_registry_rekeys_when_host_id_upgrades_to_mac():
    reg = DeviceRegistry()
    host_dev = NetworkDevice(
        device_id="host_abcdef123456",
        ip_address="10.10.26.77",
        hostname="Pixel-8",
        discovery_sources={"mDNS"},
    )
    reg.add_or_update(host_dev)

    arp_dev = NetworkDevice(
        device_id="mac_a47733112233",
        ip_address="10.10.26.77",
        mac_address="A4:77:33:11:22:33",
        discovery_sources={"WindowsARP"},
    )
    merged = reg.add_or_update(arp_dev)
    assert merged.device_id == "mac_a47733112233"
    assert reg.get_by_id("mac_a47733112233") is merged
    assert reg.get_by_id("host_abcdef123456") is None
