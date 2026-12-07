"""Background workers for ADB pairing and connecting without freezing the UI."""

from PySide6.QtCore import QThread, Signal
from core.device_model import NetworkDevice, OnlineStatus, PairingStatus, ServiceInfo
from discovery.discovery_coordinator import DiscoveryCoordinator
from discovery.mdns_scanner import MdnsScanner, extract_friendly_name_from_service
from services.pairing_service import PairingService
from services.connection_service import ConnectionService
from utils.logger import get_logger
from utils.network_utils import generate_device_id

logger = get_logger("ConnectionWorker")


class PairingWorker(QThread):
    """Executes pairing in background."""
    finished_signal = Signal(bool, str)

    def __init__(self, pairing_service: PairingService, device: NetworkDevice, port: int, code: str, parent=None):
        super().__init__(parent)
        self.service = pairing_service
        self.device = device
        self.port = port
        self.code = code

    def run(self):
        try:
            success, msg = self.service.pair_device(self.device, self.port, self.code)
            self.finished_signal.emit(success, msg)
        except Exception as e:
            logger.error(f"Pairing worker error: {e}")
            self.finished_signal.emit(False, str(e))


class ConnectionWorker(QThread):
    """Executes ADB connection in background."""
    finished_signal = Signal(bool, str)

    def __init__(self, connection_service: ConnectionService, device: NetworkDevice, port: int = 5555, parent=None):
        super().__init__(parent)
        self.service = connection_service
        self.device = device
        self.port = port

    def run(self):
        try:
            success, msg = self.service.connect(self.device, self.port)
            self.finished_signal.emit(success, msg)
        except Exception as e:
            logger.error(f"Connection worker error: {e}")
            self.finished_signal.emit(False, str(e))


class AdbScanWorker(QThread):
    """Fast background worker querying ADB devices, ADB mDNS, and Zeroconf ADB endpoints."""
    finished_signal = Signal(int)  # number of Android devices in registry

    ADB_MDNS_TYPES = [
        "_adb-tls-pairing._tcp.local.",
        "_adb-tls-connect._tcp.local.",
    ]

    def __init__(self, coordinator: DiscoveryCoordinator, bind_ip: str = None, parent=None):
        super().__init__(parent)
        self.coordinator = coordinator
        self.bind_ip = bind_ip

    def run(self):
        try:
            self.coordinator.scan_adb_devices()

            # Also listen briefly via Zeroconf for ADB wireless debugging advertisements
            scanner = MdnsScanner(service_types=self.ADB_MDNS_TYPES)

            def on_adb_mdns(svc: ServiceInfo):
                if not svc.ip_address:
                    return
                is_pairing = "_adb-tls-pairing" in svc.service_type
                is_connect = "_adb-tls-connect" in svc.service_type
                friendly = extract_friendly_name_from_service(svc)
                dev = NetworkDevice(
                    device_id=generate_device_id(None, svc.ip_address, friendly or svc.hostname),
                    ip_address=svc.ip_address,
                    hostname=friendly or svc.hostname,
                    discovery_sources={"mDNS"},
                    advertised_services=[svc],
                    online_status=OnlineStatus.ONLINE,
                    is_android=True,
                    android_debugging_available=True,
                    adb_pairing_port=svc.port if is_pairing else None,
                    adb_connect_port=svc.port if is_connect else None,
                    android_pairing_status=(
                        PairingStatus.PAIRING_AVAILABLE if is_pairing else PairingStatus.UNPAIRED
                    ),
                )
                self.coordinator.registry.add_or_update(dev)

            scanner.scan_sync(duration=2.0, on_service_found=on_adb_mdns, bind_ip=self.bind_ip)
            android_count = len(self.coordinator.registry.get_android_devices())
            self.finished_signal.emit(android_count)
        except Exception as e:
            logger.debug(f"ADB scan worker error: {e}")
            self.finished_signal.emit(len(self.coordinator.registry.get_android_devices()))
