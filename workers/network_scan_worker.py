"""Background network scanning worker using QThread and Qt signals."""

from PySide6.QtCore import QThread, Signal
from core.device_model import NetworkDevice
from core.scan_state import ScanProgress, ScanPhase
from discovery.discovery_coordinator import DiscoveryCoordinator
from discovery.interface_detector import NetworkInterfaceInfo
from utils.logger import get_logger

logger = get_logger("NetworkScanWorker")


class NetworkScanWorker(QThread):
    """Executes network scans off the UI thread and emits progress signals."""

    progress_signal = Signal(int, str, str)  # percent, message, phase
    device_discovered_signal = Signal(object)  # NetworkDevice
    finished_signal = Signal(int)  # total count
    error_signal = Signal(str)

    def __init__(
        self,
        coordinator: DiscoveryCoordinator,
        interface: NetworkInterfaceInfo,
        enable_arp: bool = True,
        enable_neighbor: bool = True,
        enable_mdns: bool = True,
        timeout: float = 8.0,
        parent=None
    ):
        super().__init__(parent)
        self.coordinator = coordinator
        self.interface = interface
        self.enable_arp = enable_arp
        self.enable_neighbor = enable_neighbor
        self.enable_mdns = enable_mdns
        self.timeout = timeout

    def run(self):
        """Thread execution body."""
        try:
            logger.info("Starting background scan worker...")

            def on_progress(p: ScanProgress):
                self.progress_signal.emit(p.progress_percent, p.message, p.phase.value)

            # Wire up registry listener during scan
            def on_device(d: NetworkDevice):
                self.device_discovered_signal.emit(d)

            self.coordinator.registry.register_listener(on_device)
            try:
                results = self.coordinator.run_scan(
                    interface=self.interface,
                    enable_arp=self.enable_arp,
                    enable_neighbor=self.enable_neighbor,
                    enable_mdns=self.enable_mdns,
                    timeout=self.timeout,
                    progress_cb=on_progress
                )
                self.finished_signal.emit(len(results))
            finally:
                self.coordinator.registry.unregister_listener(on_device)

        except Exception as e:
            logger.error(f"Scan worker failed with error: {e}", exc_info=True)
            self.error_signal.emit(str(e))

    def stop(self):
        """Request stop of running scan."""
        self.coordinator.stop()
