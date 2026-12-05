"""Tests for mDNS service discovery and listener records."""

import socket
from unittest.mock import MagicMock, patch
from discovery.mdns_scanner import MdnsListener, MdnsScanner
from core.device_model import ServiceInfo


def test_mdns_listener_add_service():
    discovered = []
    listener = MdnsListener(on_service_discovered=lambda s: discovered.append(s))

    mock_zc = MagicMock()
    mock_info = MagicMock()
    mock_info.port = 8009
    mock_info.server = "chromecast.local."
    mock_info.addresses = [socket.inet_aton("192.168.1.75")]
    mock_info.parsed_scoped_addresses.return_value = ["192.168.1.75"]
    mock_info.properties = {b"fn": b"Living Room TV", b"md": b"Chromecast"}

    mock_zc.get_service_info.return_value = mock_info

    listener.add_service(mock_zc, "_googlecast._tcp.local.", "GoogleCast-1234._googlecast._tcp.local.")

    assert len(discovered) == 1
    svc = discovered[0]
    assert svc.service_type == "_googlecast._tcp.local."
    assert svc.port == 8009
    assert svc.ip_address == "192.168.1.75"
    assert svc.properties.get("fn") == "Living Room TV"
    assert svc.properties.get("md") == "Chromecast"


def test_mdns_scanner_stop():
    scanner = MdnsScanner()
    scanner._stop_event.clear()
    scanner.stop()
    assert scanner._stop_event.is_set()
