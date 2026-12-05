"""Network interface detection and selection for Windows and multi-platform."""

import os
import re
import socket
import subprocess
from dataclasses import dataclass
from typing import List, Optional, Dict, Tuple
import psutil

from discovery.subnet_detector import SubnetDetector, SubnetInfo
from utils.logger import get_logger

logger = get_logger("InterfaceDetector")


@dataclass
class NetworkInterfaceInfo:
    """Detailed information for a network interface."""
    name: str
    display_name: str
    ip_address: str
    netmask: str
    mac_address: Optional[str]
    subnet: SubnetInfo
    is_wifi: bool = False
    wifi_ssid: Optional[str] = None
    gateway: Optional[str] = None
    is_up: bool = True
    is_loopback: bool = False
    is_virtual: bool = False
    is_default: bool = False

    @property
    def summary_label(self) -> str:
        wifi_tag = f" [Wi-Fi: {self.wifi_ssid}]" if self.is_wifi and self.wifi_ssid else (" [Wi-Fi]" if self.is_wifi else "")
        return f"{self.display_name} - {self.ip_address} ({self.subnet.network_cidr}){wifi_tag}"


class InterfaceDetector:
    """Discovers, filters, and inspects local system network interfaces."""

    VIRTUAL_KEYWORDS = [
        "vmware", "virtualbox", "vbox", "wsl", "hyper-v", "vethernet",
        "tap", "tun", "loopback", "docker", "nordvpn", "wireguard", "tailscale",
        "zerotier", "bluetooth"
    ]

    @classmethod
    def get_default_gateway_and_ip(cls) -> Tuple[Optional[str], Optional[str]]:
        """Find the local IP address and default gateway using a dummy UDP socket."""
        local_ip = None
        gateway = None
        try:
            # Query Windows default route via route print or PowerShell
            cmd = ["powershell", "-NoProfile", "-Command", 
                   "(Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Select-Object -First 1).NextHop"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
            if proc.returncode == 0 and proc.stdout.strip():
                gateway = proc.stdout.strip()
        except Exception:
            pass

        # Try socket connect probe (does not actually send packets)
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                local_ip = s.getsockname()[0]
        except Exception:
            pass

        return local_ip, gateway

    @classmethod
    def get_wifi_status(cls) -> Dict[str, str]:
        """Query active Wi-Fi interface and SSID on Windows using netsh."""
        wifi_info = {}
        try:
            proc = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False
            )
            if proc.returncode == 0:
                name_match = re.search(r"^\s*Name\s*:\s*(.+)$", proc.stdout, re.M)
                ssid_match = re.search(r"^\s*SSID\s*:\s*(.+)$", proc.stdout, re.M)
                state_match = re.search(r"^\s*State\s*:\s*(.+)$", proc.stdout, re.M)
                
                if name_match:
                    wifi_info["name"] = name_match.group(1).strip()
                if ssid_match:
                    wifi_info["ssid"] = ssid_match.group(1).strip()
                if state_match:
                    wifi_info["state"] = state_match.group(1).strip()
        except Exception as e:
            logger.debug(f"Could not query netsh wlan: {e}")
        return wifi_info

    @classmethod
    def get_all_interfaces(cls) -> List[NetworkInterfaceInfo]:
        """Enumerate all valid active IPv4 network interfaces."""
        interfaces: List[NetworkInterfaceInfo] = []
        default_ip, default_gw = cls.get_default_gateway_and_ip()
        wifi_details = cls.get_wifi_status()
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()

        for iface_name, addr_list in addrs.items():
            iface_stat = stats.get(iface_name)
            is_up = iface_stat.isup if iface_stat else True

            # Extract MAC and IPv4
            mac_addr = None
            ipv4_addr = None
            netmask = None

            for addr in addr_list:
                if addr.family == psutil.AF_LINK or addr.family == getattr(socket, "AF_LINK", -1):
                    mac_addr = addr.address
                elif addr.family == socket.AF_INET:
                    ipv4_addr = addr.address
                    netmask = addr.netmask

            if not ipv4_addr or not netmask:
                continue

            # Skip loopback
            is_loopback = ipv4_addr.startswith("127.") or iface_name.lower() in ("lo", "loopback")
            if is_loopback:
                continue

            # Check virtual/VPN
            name_lower = iface_name.lower()
            is_virtual = any(k in name_lower for k in cls.VIRTUAL_KEYWORDS)

            # Check Wi-Fi
            is_wifi = (
                "wi-fi" in name_lower
                or "wlan" in name_lower
                or "wireless" in name_lower
                or (wifi_details.get("name") and wifi_details.get("name").lower() in name_lower)
            )
            ssid = wifi_details.get("ssid") if is_wifi else None

            # Calculate Subnet
            try:
                subnet = SubnetDetector.calculate_subnet(ipv4_addr, netmask)
            except Exception as e:
                logger.debug(f"Skipping {iface_name}: cannot calculate subnet ({e})")
                continue

            is_default = (ipv4_addr == default_ip)

            info = NetworkInterfaceInfo(
                name=iface_name,
                display_name=iface_name,
                ip_address=ipv4_addr,
                netmask=netmask,
                mac_address=mac_addr,
                subnet=subnet,
                is_wifi=is_wifi,
                wifi_ssid=ssid,
                gateway=default_gw if is_default else None,
                is_up=is_up,
                is_loopback=is_loopback,
                is_virtual=is_virtual,
                is_default=is_default,
            )
            interfaces.append(info)

        # Sort with default and Wi-Fi first, then non-virtual, then virtual
        def sort_key(item: NetworkInterfaceInfo):
            score = 0
            if item.is_default:
                score -= 100
            if item.is_wifi and item.wifi_ssid:
                score -= 50
            elif item.is_wifi:
                score -= 30
            if not item.is_virtual:
                score -= 20
            if item.is_up:
                score -= 10
            return score

        interfaces.sort(key=sort_key)
        return interfaces

    @classmethod
    def get_best_active_interface(cls) -> Optional[NetworkInterfaceInfo]:
        """Select the most suitable active local interface (prefers active Wi-Fi or default route)."""
        interfaces = cls.get_all_interfaces()
        if not interfaces:
            return None
        # Return the highest-ranked non-virtual active interface
        for iface in interfaces:
            if iface.is_up and not iface.is_virtual and iface.subnet.is_private:
                return iface
        return interfaces[0]
