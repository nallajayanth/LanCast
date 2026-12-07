"""Thread-safe device registry storing all discovered devices."""

import threading
from typing import Dict, List, Optional, Callable
from core.device_model import NetworkDevice, DeviceCategory, OnlineStatus
from core.device_classifier import DeviceClassifier
from core.device_merger import DeviceMerger
from utils.logger import get_logger

logger = get_logger("DeviceRegistry")


class DeviceRegistry:
    """In-memory thread-safe registry of network devices."""

    def __init__(self):
        self._devices: Dict[str, NetworkDevice] = {}
        self._lock = threading.RLock()
        self._merger = DeviceMerger()
        self.listeners: List[Callable[[NetworkDevice], None]] = []

    def register_listener(self, callback: Callable[[NetworkDevice], None]) -> None:
        """Register listener invoked when a device is added or updated."""
        with self._lock:
            if callback not in self.listeners:
                self.listeners.append(callback)

    def unregister_listener(self, callback: Callable[[NetworkDevice], None]) -> None:
        with self._lock:
            if callback in self.listeners:
                self.listeners.remove(callback)

    def _notify(self, device: NetworkDevice) -> None:
        for cb in self.listeners:
            try:
                cb(device)
            except Exception as e:
                logger.error(f"Error in device registry listener: {e}")

    def add_or_update(self, new_device: NetworkDevice) -> NetworkDevice:
        """Add a new device or merge with an existing record."""
        with self._lock:
            match_id = self._merger.find_match(new_device, self._devices)
            if match_id:
                target = self._devices[match_id]
                self._merger.merge_device(target, new_device)
                if target.device_id != match_id:
                    self._devices.pop(match_id, None)
                    self._devices[target.device_id] = target
                device_to_notify = target
            else:
                # Classify and enrich newly added device immediately
                if (not new_device.manufacturer or new_device.manufacturer == "Unknown") and new_device.mac_address:
                    new_device.manufacturer = self._merger.vendor_lookup.lookup(new_device.mac_address) or new_device.manufacturer
                DeviceClassifier.apply_classification(new_device)
                self._devices[new_device.device_id] = new_device
                device_to_notify = new_device

        self._notify(device_to_notify)
        return device_to_notify

    def get_by_id(self, device_id: str) -> Optional[NetworkDevice]:
        with self._lock:
            return self._devices.get(device_id)

    def get_all(self) -> List[NetworkDevice]:
        with self._lock:
            return list(self._devices.values())

    def get_online(self) -> List[NetworkDevice]:
        with self._lock:
            return [d for d in self._devices.values() if d.online_status == OnlineStatus.ONLINE]

    def get_android_devices(self) -> List[NetworkDevice]:
        with self._lock:
            return [d for d in self._devices.values() if d.is_android]

    def clear(self) -> None:
        with self._lock:
            self._devices.clear()

    def filter(
        self,
        category: Optional[DeviceCategory] = None,
        online_only: bool = False,
        query: Optional[str] = None
    ) -> List[NetworkDevice]:
        """Query and filter devices."""
        with self._lock:
            results = list(self._devices.values())

        if category and category != DeviceCategory.UNKNOWN:
            results = [d for d in results if d.device_category == category]

        if online_only:
            results = [d for d in results if d.online_status == OnlineStatus.ONLINE]

        if query:
            q = query.lower().strip()
            filtered = []
            for d in results:
                match = (
                    q in d.ip_address.lower()
                    or (d.mac_address and q in d.mac_address.lower())
                    or (d.hostname and q in d.hostname.lower())
                    or (d.manufacturer and q in d.manufacturer.lower())
                    or (d.device_category.value and q in d.device_category.value.lower())
                )
                if match:
                    filtered.append(d)
            results = filtered

        return results
