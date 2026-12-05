"""Background workers for ADB pairing and connecting without freezing the UI."""

from PySide6.QtCore import QThread, Signal
from core.device_model import NetworkDevice
from services.pairing_service import PairingService
from services.connection_service import ConnectionService
from utils.logger import get_logger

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
