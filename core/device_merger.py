"""Device record merging and reconciliation across multiple discovery sources."""

from datetime import datetime
from typing import Dict, List, Optional
from core.device_model import NetworkDevice, OnlineStatus, ServiceInfo, PairingStatus, ConnectionStatus
from core.device_classifier import DeviceClassifier
from discovery.vendor_lookup import VendorLookup
from utils.logger import get_logger
from utils.network_utils import normalize_ip, normalize_mac, generate_device_id

logger = get_logger("DeviceMerger")


class DeviceMerger:
    """Merges new discovery information into existing device records accurately."""

    def __init__(self):
        self.vendor_lookup = VendorLookup.get_instance()

    def merge_device(self, target: NetworkDevice, update: NetworkDevice) -> NetworkDevice:
        """Merge incoming update into target device."""
        # 1. MAC Address
        if not target.mac_address and update.mac_address:
            target.mac_address = update.mac_address
            # If target had a synthetic host_ ID, upgrade it to mac_ ID
            if target.device_id.startswith("host_"):
                target.device_id = generate_device_id(target.mac_address, target.ip_address, target.hostname)

        # 2. IP Address (update to newest seen IP)
        if update.ip_address:
            target.ip_address = update.ip_address

        # 3. Hostname (preserve explicit local host label)
        if "LocalInterface" in target.discovery_sources and target.hostname == "This PC (Host)":
            pass
        elif not target.hostname and update.hostname:
            target.hostname = update.hostname
        elif update.hostname and not target.hostname.endswith(".local") and update.hostname.endswith(".local"):
            # Keep clean or update if more specific
            pass
        elif update.hostname and len(update.hostname) > len(target.hostname or ""):
            target.hostname = update.hostname

        # 4. Manufacturer
        if not target.manufacturer or target.manufacturer == "Unknown":
            if update.manufacturer and update.manufacturer != "Unknown":
                target.manufacturer = update.manufacturer
            elif target.mac_address:
                target.manufacturer = self.vendor_lookup.lookup(target.mac_address) or target.manufacturer

        # 5. Discovery Sources
        target.discovery_sources.update(update.discovery_sources)

        # 6. Advertised Services
        existing_keys = {f"{s.service_type}:{s.name}" for s in target.advertised_services}
        for s in update.advertised_services:
            key = f"{s.service_type}:{s.name}"
            if key not in existing_keys:
                target.advertised_services.append(s)
                existing_keys.add(key)

        # 7. Metadata
        target.open_service_metadata.update(update.open_service_metadata)

        # 8. Timestamps & Online Status
        if update.last_seen > target.last_seen:
            target.last_seen = update.last_seen
        if update.online_status == OnlineStatus.ONLINE:
            target.online_status = OnlineStatus.ONLINE

        # 9. Android & Debugging flags
        if update.is_android:
            target.is_android = True
        if update.android_debugging_available:
            target.android_debugging_available = True
        if update.adb_pairing_port:
            target.adb_pairing_port = update.adb_pairing_port
            if target.android_pairing_status == PairingStatus.UNPAIRED:
                target.android_pairing_status = PairingStatus.PAIRING_AVAILABLE
        if update.android_pairing_status == PairingStatus.PAIRED:
            target.android_pairing_status = PairingStatus.PAIRED
        if update.adb_connect_port:
            target.adb_connect_port = update.adb_connect_port
        if update.adb_serial:
            target.adb_serial = update.adb_serial
        if update.android_connection_status != ConnectionStatus.DISCONNECTED:
            target.android_connection_status = update.android_connection_status

        # 10. Re-evaluate classification
        DeviceClassifier.apply_classification(target)

        return target

    def find_match(self, candidate: NetworkDevice, existing_devices: Dict[str, NetworkDevice]) -> Optional[str]:
        """
        Find existing device_id that matches the candidate.
        Rules:
        - Exact device_id match
        - Exact MAC match
        - IP match ONLY if neither device has a conflicting MAC
        """
        # Exact ID match
        if candidate.device_id in existing_devices:
            return candidate.device_id

        # MAC address match
        cand_mac = normalize_mac(candidate.mac_address)
        if cand_mac:
            for dev_id, dev in existing_devices.items():
                if normalize_mac(dev.mac_address) == cand_mac:
                    return dev_id

        # IP address match (ensure no MAC conflict)
        cand_ip = normalize_ip(candidate.ip_address)
        if cand_ip:
            for dev_id, dev in existing_devices.items():
                if normalize_ip(dev.ip_address) == cand_ip:
                    # If both have different verified MACs, do not merge! (DHCP re-assignment)
                    dev_mac = normalize_mac(dev.mac_address)
                    if cand_mac and dev_mac and cand_mac != dev_mac:
                        continue
                    return dev_id

        return None
