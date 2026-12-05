"""Subnet calculation and validation for safe local network scanning."""

import ipaddress
from dataclasses import dataclass
from typing import Optional, List
from core.exceptions import SubnetError
from utils.logger import get_logger

logger = get_logger("SubnetDetector")


@dataclass
class SubnetInfo:
    """Represents IPv4 network subnet parameters."""
    ip_address: str
    netmask: str
    network_cidr: str
    network_address: str
    broadcast_address: str
    prefixlen: int
    total_hosts: int
    is_private: bool


class SubnetDetector:
    """Computes and validates subnet ranges for ARP and ping scanning."""

    MAX_SAFE_HOSTS = 1024  # Avoid scanning subnets larger than /22 without explicit override

    @staticmethod
    def calculate_subnet(ip: str, netmask: str) -> SubnetInfo:
        """
        Calculate subnet information from IP and Netmask strings.
        Raises SubnetError on invalid values.
        """
        try:
            # Combine into interface network
            network = ipaddress.IPv4Network(f"{ip}/{netmask}", strict=False)
            total = network.num_addresses - 2 if network.num_addresses > 2 else network.num_addresses
            
            return SubnetInfo(
                ip_address=ip,
                netmask=netmask,
                network_cidr=str(network),
                network_address=str(network.network_address),
                broadcast_address=str(network.broadcast_address),
                prefixlen=network.prefixlen,
                total_hosts=max(0, total),
                is_private=network.is_private,
            )
        except Exception as e:
            raise SubnetError(f"Failed to calculate subnet for {ip}/{netmask}: {e}") from e

    @classmethod
    def validate_for_scanning(cls, subnet_info: SubnetInfo) -> bool:
        """
        Ensure subnet is safe to scan (private network, reasonable host count).
        """
        if not subnet_info.is_private:
            logger.warning(f"Subnet {subnet_info.network_cidr} is not RFC1918 private! Scanning disallowed for safety.")
            return False

        if subnet_info.total_hosts > cls.MAX_SAFE_HOSTS:
            logger.warning(
                f"Subnet {subnet_info.network_cidr} has {subnet_info.total_hosts} hosts (exceeds {cls.MAX_SAFE_HOSTS}). "
                "Limiting scan scope is recommended."
            )
            return False

        return True
