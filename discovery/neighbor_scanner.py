"""Windows neighbor cache discovery using Get-NetNeighbor or arp -a."""

import json
import re
import subprocess
from dataclasses import dataclass
from typing import List, Optional
from utils.logger import get_logger
from utils.network_utils import normalize_ip, normalize_mac, is_private_ipv4

logger = get_logger("NeighborScanner")


@dataclass
class NeighborRecord:
    """Discovered neighbor entry from OS cache."""
    ip_address: str
    mac_address: Optional[str]
    state: str  # Reachable, Stale, Permanent, Delay, Probe, Unreachable
    interface_alias: Optional[str] = None
    is_online: bool = False


class NeighborScanner:
    """Reads the Windows ARP / Neighbor table."""

    @classmethod
    def scan_powershell(cls) -> List[NeighborRecord]:
        """Query Get-NetNeighbor via PowerShell for structured IPv4 records."""
        records: List[NeighborRecord] = []
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-NetNeighbor -AddressFamily IPv4 | Select-Object IPAddress, LinkLayerAddress, State, InterfaceAlias | ConvertTo-Json"
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
            if proc.returncode != 0 or not proc.stdout.strip():
                return cls.scan_arp_fallback()

            raw_data = json.loads(proc.stdout)
            if isinstance(raw_data, dict):
                raw_data = [raw_data]

            for entry in raw_data:
                ip = normalize_ip(str(entry.get("IPAddress", "")))
                mac = normalize_mac(str(entry.get("LinkLayerAddress", "")))
                state = str(entry.get("State", "")).strip()
                iface = str(entry.get("InterfaceAlias", "")).strip()

                if not ip or not is_private_ipv4(ip):
                    continue
                if not mac:
                    continue
                # Skip broadcast and multicast
                if ip.endswith(".255") or ip.startswith("224.") or ip.startswith("239."):
                    continue

                # Note: "Reachable" means recently verified. "Stale" is cached.
                is_online = (state.lower() in ("reachable", "permanent"))

                records.append(NeighborRecord(
                    ip_address=ip,
                    mac_address=mac,
                    state=state,
                    interface_alias=iface,
                    is_online=is_online
                ))
            return records
        except Exception as e:
            logger.debug(f"PowerShell Get-NetNeighbor failed: {e}. Falling back to arp -a.")
            return cls.scan_arp_fallback()

    @classmethod
    def scan_arp_fallback(cls) -> List[NeighborRecord]:
        """Fallback parsing standard Windows `arp -a` output."""
        records: List[NeighborRecord] = []
        try:
            proc = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=4, check=False)
            if proc.returncode != 0:
                return records

            lines = proc.stdout.splitlines()
            current_iface = None
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                if line.startswith("Interface:"):
                    current_iface = line
                    continue

                # Format: 192.168.1.1       00-11-22-33-44-55     dynamic
                parts = re.split(r"\s+", line)
                if len(parts) >= 3:
                    ip = normalize_ip(parts[0])
                    mac = normalize_mac(parts[1])
                    entry_type = parts[2].lower()

                    if not ip or not is_private_ipv4(ip):
                        continue
                    if not mac:
                        continue
                    if ip.endswith(".255") or ip.startswith("224."):
                        continue

                    records.append(NeighborRecord(
                        ip_address=ip,
                        mac_address=mac,
                        state=entry_type.capitalize(),
                        interface_alias=current_iface,
                        is_online=(entry_type == "dynamic")
                    ))
        except Exception as e:
            logger.error(f"arp -a command failed: {e}")
        return records

    @classmethod
    def get_neighbors(cls) -> List[NeighborRecord]:
        """Retrieve all neighbor table records."""
        return cls.scan_powershell()
