"""Android wireless connection management."""

from typing import Tuple, Optional
from core.device_model import NetworkDevice, ConnectionStatus
from core.device_registry import DeviceRegistry
from services.adb_service import ADBService
from utils.logger import get_logger

logger = get_logger("ConnectionService")


class ConnectionService:
    """Manages wireless ADB connection sessions."""

    def __init__(self, adb_service: ADBService, registry: DeviceRegistry):
        self.adb = adb_service
        self.registry = registry

    def connect(self, device: NetworkDevice, port: Optional[int] = None) -> Tuple[bool, str]:
        """
        Connect to device at given or auto-detected connection port.
        Default wireless connect port is 5555 if not specified by mDNS.
        """
        connect_port = port or device.adb_connect_port or 5555
        target_serial = f"{device.ip_address}:{connect_port}"

        device.android_connection_status = ConnectionStatus.CONNECTING
        self.registry.add_or_update(device)

        success, msg = self.adb.connect_device(device.ip_address, connect_port)
        if not success:
            device.android_connection_status = ConnectionStatus.CONNECTION_FAILED
            self.registry.add_or_update(device)
            return False, msg

        # Verify device authorization state in ADB
        active_devices = self.adb.list_devices()
        matched = next((d for d in active_devices if d.serial == target_serial), None)

        if matched:
            if matched.state == "device":
                device.android_connection_status = ConnectionStatus.CONNECTED
                device.adb_serial = target_serial
                device.adb_connect_port = connect_port
                device.is_android = True
                if matched.model:
                    device.hostname = matched.model
                self.registry.add_or_update(device)
                return True, f"Connected to {target_serial} ({matched.model or 'Android Device'})."
            elif matched.state == "unauthorized":
                device.android_connection_status = ConnectionStatus.CONNECTION_FAILED
                self.registry.add_or_update(device)
                return False, "Device is unauthorized. Please check your phone screen and tap 'Allow'."
            else:
                device.android_connection_status = ConnectionStatus.CONNECTION_FAILED
                self.registry.add_or_update(device)
                return False, f"Device state is '{matched.state}'."

        # If not yet in list or connect output was ok
        device.android_connection_status = ConnectionStatus.CONNECTED
        device.adb_serial = target_serial
        device.adb_connect_port = connect_port
        self.registry.add_or_update(device)
        return True, f"Connected to {target_serial}."

    def disconnect(self, device: NetworkDevice) -> Tuple[bool, str]:
        """Disconnect active wireless ADB session."""
        serial = device.adb_serial or f"{device.ip_address}:{device.adb_connect_port or 5555}"
        success, msg = self.adb.disconnect_device(serial)
        
        device.android_connection_status = ConnectionStatus.DISCONNECTED
        device.mirroring_active = False
        device.adb_serial = None
        self.registry.add_or_update(device)
        
        return success, msg
