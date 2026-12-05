"""High-level Android wireless debugging pairing workflow."""

from typing import Tuple, Optional
from core.device_model import NetworkDevice, PairingStatus
from core.device_registry import DeviceRegistry
from services.adb_service import ADBService
from utils.logger import get_logger

logger = get_logger("PairingService")


class PairingService:
    """Orchestrates Android 11+ wireless pairing."""

    def __init__(self, adb_service: ADBService, registry: DeviceRegistry):
        self.adb = adb_service
        self.registry = registry

    def pair_device(
        self,
        device: NetworkDevice,
        port: int,
        pairing_code: str
    ) -> Tuple[bool, str]:
        """
        Execute pairing against an identified or manual port with 6-digit code.
        Updates device state in registry.
        """
        if not pairing_code or len(pairing_code.strip()) < 6:
            return False, "Pairing code must be at least 6 digits."

        if not port or port <= 0 or port > 65535:
            return False, "Invalid pairing port."

        device.android_pairing_status = PairingStatus.PAIRING_IN_PROGRESS
        self.registry.add_or_update(device)

        success, msg = self.adb.pair_device(
            host=device.ip_address,
            port=port,
            pairing_code=pairing_code
        )

        if success:
            device.android_pairing_status = PairingStatus.PAIRED
            device.is_android = True
            device.android_debugging_available = True
            device.adb_pairing_port = port
            logger.info(f"Device {device.display_name} successfully paired.")
        else:
            device.android_pairing_status = PairingStatus.PAIRING_FAILED
            logger.warning(f"Device {device.display_name} pairing failed: {msg}")

        self.registry.add_or_update(device)
        return success, msg
