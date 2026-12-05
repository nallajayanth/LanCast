"""Tests for subnet detector and validation."""

import pytest
from core.exceptions import SubnetError
from discovery.subnet_detector import SubnetDetector


def test_calculate_standard_c_subnet():
    info = SubnetDetector.calculate_subnet("192.168.1.100", "255.255.255.0")
    assert info.network_cidr == "192.168.1.0/24"
    assert info.network_address == "192.168.1.0"
    assert info.broadcast_address == "192.168.1.255"
    assert info.prefixlen == 24
    assert info.total_hosts == 254
    assert info.is_private is True
    assert SubnetDetector.validate_for_scanning(info) is True


def test_calculate_large_subnet_validation():
    # /16 has 65534 hosts -> exceeds MAX_SAFE_HOSTS 1024
    info = SubnetDetector.calculate_subnet("172.16.0.10", "255.255.0.0")
    assert info.prefixlen == 16
    assert info.total_hosts == 65534
    assert SubnetDetector.validate_for_scanning(info) is False


def test_public_ip_rejected_for_scanning():
    # 8.8.8.8 public IP
    info = SubnetDetector.calculate_subnet("8.8.8.8", "255.255.255.0")
    assert info.is_private is False
    assert SubnetDetector.validate_for_scanning(info) is False


def test_invalid_netmask_raises():
    with pytest.raises(SubnetError):
        SubnetDetector.calculate_subnet("192.168.1.1", "999.999.999.999")
