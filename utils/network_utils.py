"""Network helper utilities: MAC/IP formatting, DNS lookup, and Windows Npcap checks."""

import hashlib
import ipaddress
import os
import re
import socket
from pathlib import Path
from typing import Optional, Tuple


def normalize_mac(mac: Optional[str]) -> Optional[str]:
    """
    Standardize MAC address format to XX:XX:XX:XX:XX:XX uppercase.
    Handles formats like 00-11-22-33-44-55, 0011.2233.4455, 0:11:22:33:44:55.
    Returns None if invalid.
    """
    if not mac:
        return None
    cleaned = re.sub(r"[^0-9a-fA-F]", "", mac)
    if len(cleaned) != 12:
        return None
    pairs = [cleaned[i:i+2].upper() for i in range(0, 12, 2)]
    # Filter out dummy or broadcast MACs if needed
    formatted = ":".join(pairs)
    if formatted in ("00:00:00:00:00:00", "FF:FF:FF:FF:FF:FF"):
        return None
    return formatted


def normalize_ip(ip: str) -> Optional[str]:
    """Validate and normalize IPv4 address."""
    try:
        addr = ipaddress.IPv4Address(ip.strip())
        return str(addr)
    except (ValueError, AttributeError):
        return None


def generate_device_id(mac: Optional[str], ip: str, hostname: Optional[str] = None) -> str:
    """
    Create a unique, stable device identifier.
    Prefers standardized MAC. If absent, creates a synthetic hash from IP and hostname.
    """
    norm_mac = normalize_mac(mac)
    if norm_mac:
        return f"mac_{norm_mac.replace(':', '').lower()}"
    
    # Fallback to hashed IP + hostname
    payload = f"{ip.strip()}:{hostname or ''}"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
    return f"host_{digest}"


def safe_resolve_hostname(ip: str, timeout: float = 1.0) -> Optional[str]:
    """
    Reverse DNS resolve IP address with timeout to avoid blocking threads.
    Returns None if resolution fails or times out.
    """
    old_timeout = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(timeout)
        hostname, _, _ = socket.gethostbyaddr(ip)
        return hostname.strip()
    except (socket.herror, socket.gaierror, socket.timeout, OSError):
        return None
    finally:
        socket.setdefaulttimeout(old_timeout)


def is_npcap_installed() -> bool:
    """
    Check if Npcap or WinPcap is installed on Windows.
    Scapy requires npcap.dll or wpcap.dll in System32 / SysWOW64 / Npcap directory.
    """
    system_root = os.getenv("SystemRoot", r"C:\Windows")
    possible_paths = [
        Path(system_root) / "System32" / "Npcap" / "wpcap.dll",
        Path(system_root) / "System32" / "wpcap.dll",
        Path(system_root) / "SysWOW64" / "Npcap" / "wpcap.dll",
        Path(system_root) / "SysWOW64" / "wpcap.dll",
        Path(r"C:\Program Files\Npcap\wpcap.dll"),
        Path(r"C:\Program Files (x86)\Npcap\wpcap.dll"),
    ]
    return any(p.exists() for p in possible_paths)


def is_private_ipv4(ip: str) -> bool:
    """Return True if IP is in private IPv4 RFC 1918 space."""
    try:
        addr = ipaddress.IPv4Address(ip)
        return addr.is_private
    except ValueError:
        return False


def is_randomized_mac(mac: Optional[str]) -> bool:
    """
    Detect IEEE 802 locally administered unicast MAC addresses.
    Modern iOS, Android, and Windows devices use randomized MACs on Wi-Fi,
    which have bit 1 (0x02) of the first octet set and multicast bit 0 (0x01) clear.
    """
    norm = normalize_mac(mac)
    if not norm:
        return False
    first_octet = int(norm.split(":")[0], 16)
    return (first_octet & 0x02) != 0 and (first_octet & 0x01) == 0
