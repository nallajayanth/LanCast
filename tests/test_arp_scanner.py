"""Tests for ARP scanner and Scapy packet parsing."""

import pytest
from unittest.mock import MagicMock, patch
from discovery.arp_scanner import ArpScanner, ArpRecord
from core.exceptions import NpcapUnavailableError


def test_arp_scanner_stop():
    scanner = ArpScanner()
    scanner.stop()
    assert scanner._stop_requested.is_set()
    scanner.reset()
    assert not scanner._stop_requested.is_set()


def test_arp_scanner_parsing_mock():
    scanner = ArpScanner()

    mock_resp1 = MagicMock()
    mock_resp1.psrc = "192.168.1.15"
    mock_resp1.hwsrc = "aa:bb:cc:dd:ee:ff"

    mock_resp2 = MagicMock()
    mock_resp2.psrc = "192.168.1.25"
    mock_resp2.hwsrc = "11-22-33-44-55-66"

    mock_answered = [(MagicMock(), mock_resp1), (MagicMock(), mock_resp2)]

    with patch("scapy.all.srp", return_value=(mock_answered, [])):
        with patch("discovery.arp_scanner.is_npcap_installed", return_value=True):
            results = scanner.scan("192.168.1.0/24")
            assert len(results) == 2
            assert results[0].ip_address == "192.168.1.15"
            assert results[0].mac_address == "AA:BB:CC:DD:EE:FF"
            assert results[1].ip_address == "192.168.1.25"
            assert results[1].mac_address == "11:22:33:44:55:66"


def test_arp_scanner_handles_missing_npcap():
    scanner = ArpScanner()
    with patch("discovery.arp_scanner.is_npcap_installed", return_value=False):
        with patch("scapy.all.srp", side_effect=RuntimeError("winpcap is not installed")):
            with pytest.raises(NpcapUnavailableError):
                scanner.scan("192.168.1.0/24")


def test_windows_sendarp_sweep_mock():
    scanner = ArpScanner()

    def fake_send_arp(ip: str, src_val: int):
        if ip == "10.115.190.1":
            return ArpRecord(ip_address=ip, mac_address="AA:BB:CC:DD:EE:01", response_time_ms=1.2)
        if ip == "10.115.190.45":
            return ArpRecord(ip_address=ip, mac_address="AA:BB:CC:DD:EE:02", response_time_ms=2.4)
        return None

    with patch("sys.platform", "win32"):
        with patch.object(scanner, "_send_arp_single", side_effect=fake_send_arp):
            results = scanner.scan_windows_sendarp("10.115.190.0/24", src_ip="10.115.190.222")
            ips = {r.ip_address: r.mac_address for r in results}
            assert ips == {
                "10.115.190.1": "AA:BB:CC:DD:EE:01",
                "10.115.190.45": "AA:BB:CC:DD:EE:02",
            }
