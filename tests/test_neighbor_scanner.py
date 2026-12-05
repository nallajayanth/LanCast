"""Tests for Windows neighbor cache and arp parsing."""

import json
from unittest.mock import patch, MagicMock
from discovery.neighbor_scanner import NeighborScanner, NeighborRecord


def test_parse_powershell_neighbor_output():
    mock_ps_json = json.dumps([
        {
            "IPAddress": "192.168.1.1",
            "LinkLayerAddress": "00-11-22-33-44-55",
            "State": "Reachable",
            "InterfaceAlias": "Wi-Fi"
        },
        {
            "IPAddress": "192.168.1.100",
            "LinkLayerAddress": "AA-BB-CC-DD-EE-FF",
            "State": "Stale",
            "InterfaceAlias": "Wi-Fi"
        }
    ])

    mock_proc = MagicMock()
    mock_proc.returncode = 0
    mock_proc.stdout = mock_ps_json

    with patch("subprocess.run", return_value=mock_proc):
        records = NeighborScanner.scan_powershell()
        assert len(records) == 2
        assert records[0].ip_address == "192.168.1.1"
        assert records[0].mac_address == "00:11:22:33:44:55"
        assert records[0].is_online is True

        assert records[1].ip_address == "192.168.1.100"
        assert records[1].mac_address == "AA:BB:CC:DD:EE:FF"
        assert records[1].is_online is False  # Stale is cached


def test_parse_arp_fallback_output():
    mock_arp_stdout = """
Interface: 192.168.1.50 --- 0x12
  Internet Address      Physical Address      Type
  192.168.1.1           00-50-56-c0-00-08     dynamic
  192.168.1.254         ff-ff-ff-ff-ff-ff     static
  192.168.1.255         ff-ff-ff-ff-ff-ff     static
  224.0.0.22            01-00-5e-00-00-16     static
"""
    mock_proc = MagicMock()
    mock_proc.returncode = 0
    mock_proc.stdout = mock_arp_stdout

    with patch("subprocess.run", return_value=mock_proc):
        records = NeighborScanner.scan_arp_fallback()
        assert len(records) == 1
        assert records[0].ip_address == "192.168.1.1"
        assert records[0].mac_address == "00:50:56:C0:00:08"
        assert records[0].is_online is True
