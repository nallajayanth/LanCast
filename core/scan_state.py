"""Scan state and progress reporting representations."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ScanPhase(str, Enum):
    IDLE = "Idle"
    INITIALIZING = "Initializing scan..."
    DETECTING_INTERFACE = "Detecting network interface..."
    SCANNING_ARP = "Scanning network with ARP..."
    SCANNING_NEIGHBOR = "Querying Windows neighbor cache..."
    SCANNING_MDNS = "Discovering mDNS network services..."
    RESOLVING_HOSTNAMES = "Resolving device hostnames..."
    COMPLETED = "Scan completed"
    CANCELLED = "Scan stopped"
    FAILED = "Scan failed"


@dataclass
class ScanProgress:
    """Carries progress info across thread boundaries."""
    phase: ScanPhase = ScanPhase.IDLE
    progress_percent: int = 0  # 0 to 100
    message: str = "Ready"
    devices_count: int = 0
    error_message: Optional[str] = None
