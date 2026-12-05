"""Configuration model and defaults for WiFi Screen Cast."""

from dataclasses import dataclass, asdict, field
from typing import Dict, Any, Optional


@dataclass
class AppConfig:
    """Application user and runtime settings."""
    selected_interface: Optional[str] = None
    auto_scan_interval_sec: int = 0  # 0 = disabled, e.g. 60s
    arp_discovery_enabled: bool = True
    mdns_discovery_enabled: bool = True
    neighbor_discovery_enabled: bool = True
    scan_timeout_sec: int = 8
    
    # Executable paths
    adb_path: str = ""
    scrcpy_path: str = ""
    
    # Scrcpy options
    scrcpy_bitrate: str = "8M"
    scrcpy_max_fps: int = 60
    scrcpy_max_size: int = 1920
    scrcpy_stay_awake: bool = True
    scrcpy_turn_screen_off: bool = False
    scrcpy_fullscreen: bool = False
    
    # UI and Logging
    theme: str = "dark"
    log_level: str = "INFO"
    keep_offline_devices: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AppConfig":
        valid_keys = cls.__dataclass_fields__.keys()
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)
