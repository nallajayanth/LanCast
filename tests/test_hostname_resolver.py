"""Tests for Reverse DNS and NetBIOS (NBNS) hostname resolution."""

import struct
from unittest.mock import patch, MagicMock
from discovery.hostname_resolver import HostnameResolver, parse_nbstat_response


def _build_mock_nbstat_response(name: str, suffix: int = 0x00, flags: int = 0x0400) -> bytes:
    """Build a valid RFC 1002 NBSTAT UDP response payload."""
    header = struct.pack("!HHHHHH", 0x1337, 0x8400, 0, 1, 0, 0)
    qname = b"\x20" + b"CK" + (b"A" * 30) + b"\x00"
    rr_meta = struct.pack("!HHIH", 0x0021, 0x0001, 0, 1 + 18)
    num_names = struct.pack("!B", 1)
    padded = name.encode("ascii").ljust(15, b" ")[:15]
    entry = padded + struct.pack("!BH", suffix, flags)
    return header + qname + rr_meta + num_names + entry


def test_parse_nbstat_response_workstation():
    payload = _build_mock_nbstat_response("OFFICE-PC", suffix=0x00, flags=0x0400)
    assert parse_nbstat_response(payload) == "OFFICE-PC"


def test_parse_nbstat_ignores_group_names():
    header = struct.pack("!HHHHHH", 0x1337, 0x8400, 0, 1, 0, 0)
    qname = b"\x20" + b"CK" + (b"A" * 30) + b"\x00"
    rr_meta = struct.pack("!HHIH", 0x0021, 0x0001, 0, 1 + 36)
    num_names = struct.pack("!B", 2)
    # First entry is WORKGROUP (group flag 0x8000 set)
    entry1 = b"WORKGROUP".ljust(15, b" ") + struct.pack("!BH", 0x00, 0x8400)
    # Second entry is actual machine name
    entry2 = b"DEV-LAPTOP".ljust(15, b" ") + struct.pack("!BH", 0x20, 0x0400)
    payload = header + qname + rr_meta + num_names + entry1 + entry2
    assert parse_nbstat_response(payload) == "DEV-LAPTOP"


def test_hostname_resolver_falls_back_to_netbios():
    resolver = HostnameResolver()
    with patch("discovery.hostname_resolver.safe_resolve_hostname", return_value=None):
        with patch("discovery.hostname_resolver.query_netbios_name", return_value="WIN11-DESKTOP"):
            name, source = resolver.resolve_with_source("192.168.1.42")
            assert name == "WIN11-DESKTOP"
            assert source == "NetBIOS"
