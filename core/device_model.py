"""Device data model and status enums for WiFi Screen Cast."""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set


class DeviceCategory(str, Enum):
    MOBILE = "Mobile"
    COMPUTER = "Computer"
    SMART_TV = "Smart TV"
    PRINTER = "Printer"
    IOT = "IoT"
    NETWORK_DEVICE = "Network Device"
    UNKNOWN = "Unknown"


class OnlineStatus(str, Enum):
    ONLINE = "Online"
    OFFLINE = "Offline"
    UNKNOWN = "Unknown"


class PairingStatus(str, Enum):
    UNPAIRED = "Unpaired"
    PAIRING_AVAILABLE = "Pairing Available"
    PAIRING_IN_PROGRESS = "Pairing..."
    PAIRED = "Paired"
    PAIRING_FAILED = "Pairing Failed"


class ConnectionStatus(str, Enum):
    DISCONNECTED = "Disconnected"
    CONNECTING = "Connecting..."
    CONNECTED = "Connected"
    CONNECTION_FAILED = "Connection Failed"


@dataclass
class ServiceInfo:
    """Represents an advertised mDNS or network service."""
    service_type: str
    name: str
    port: int
    properties: Dict[str, Any] = field(default_factory=dict)
    hostname: Optional[str] = None
    ip_address: Optional[str] = None


@dataclass
class NetworkDevice:
    """Comprehensive network device representation."""
    device_id: str  # Unique identifier (MAC if present, or stable hash)
    ip_address: str
    mac_address: Optional[str] = None
    hostname: Optional[str] = None
    manufacturer: Optional[str] = None
    device_category: DeviceCategory = DeviceCategory.UNKNOWN
    operating_system: Optional[str] = None
    discovery_sources: Set[str] = field(default_factory=set)
    advertised_services: List[ServiceInfo] = field(default_factory=list)
    open_service_metadata: Dict[str, Any] = field(default_factory=dict)
    online_status: OnlineStatus = OnlineStatus.ONLINE
    first_discovered: datetime = field(default_factory=datetime.now)
    last_seen: datetime = field(default_factory=datetime.now)
    confidence: float = 0.5  # 0.0 - 1.0 confidence score in categorization/identification
    
    # Android specific attributes
    is_android: bool = False
    android_debugging_available: bool = False
    android_pairing_status: PairingStatus = PairingStatus.UNPAIRED
    android_connection_status: ConnectionStatus = ConnectionStatus.DISCONNECTED
    adb_pairing_port: Optional[int] = None
    adb_connect_port: Optional[int] = None
    adb_serial: Optional[str] = None
    mirroring_active: bool = False
    mirroring_session_id: Optional[str] = None

    @property
    def display_name(self) -> str:
        """Best human-readable label for UI."""
        if self.hostname and self.hostname != self.ip_address:
            # Clean .local if present
            clean = self.hostname.removesuffix(".local").removesuffix(".")
            if clean:
                return clean
        if self.manufacturer and self.manufacturer != "Unknown":
            return f"{self.manufacturer} ({self.ip_address})"
        return self.ip_address

    @property
    def is_mirror_eligible(self) -> bool:
        """Check if device is connected via ADB and eligible for screen mirroring."""
        return (
            self.is_android
            and self.android_connection_status == ConnectionStatus.CONNECTED
            and bool(self.adb_serial)
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert device to dictionary representation for serialization or display."""
        return {
            "device_id": self.device_id,
            "ip_address": self.ip_address,
            "mac_address": self.mac_address,
            "hostname": self.hostname,
            "manufacturer": self.manufacturer,
            "device_category": self.device_category.value,
            "operating_system": self.operating_system,
            "discovery_sources": list(self.discovery_sources),
            "advertised_services": [
                {
                    "service_type": s.service_type,
                    "name": s.name,
                    "port": s.port,
                    "properties": {k: str(v) for k, v in s.properties.items()}
                }
                for s in self.advertised_services
            ],
            "open_service_metadata": self.open_service_metadata,
            "online_status": self.online_status.value,
            "first_discovered": self.first_discovered.isoformat(),
            "last_seen": self.last_seen.isoformat(),
            "confidence": self.confidence,
            "is_android": self.is_android,
            "android_debugging_available": self.android_debugging_available,
            "android_pairing_status": self.android_pairing_status.value,
            "android_connection_status": self.android_connection_status.value,
            "adb_pairing_port": self.adb_pairing_port,
            "adb_connect_port": self.adb_connect_port,
            "adb_serial": self.adb_serial,
            "mirroring_active": self.mirroring_active,
            "is_mirror_eligible": self.is_mirror_eligible,
        }
