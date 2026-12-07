"""Application bootstrap and dependency injection coordinator."""

import ctypes
import os
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from app.config import AppConfig
from core.device_registry import DeviceRegistry
from discovery.discovery_coordinator import DiscoveryCoordinator
from services.adb_service import ADBService
from services.pairing_service import PairingService
from services.connection_service import ConnectionService
from services.mirror_service import MirrorService
from services.process_manager import ProcessManager
from ui.main_window import MainWindow
from utils.config_manager import ConfigManager
from utils.logger import setup_logger, get_logger

logger = get_logger("Application")


class WiFiScreenCastApp:
    """Bootstrap container for the WiFi Screen Cast application."""

    def __init__(self, sys_argv=None):
        self.argv = sys_argv or sys.argv
        self.config_manager = ConfigManager()
        
        # Configure logging
        setup_logger()
        logger.info("Initializing WiFi Screen Cast application...")

        # Initialize Qt Application
        self.qt_app = QApplication(self.argv)
        self.qt_app.setApplicationName("LanCast")
        self.qt_app.setApplicationDisplayName("LanCast")
        self.qt_app.setOrganizationName("LanCast")
        self.qt_app.setApplicationVersion("1.0.0")

        # Core Domain & Services
        cfg = self.config_manager.config
        self.registry = DeviceRegistry()
        self.adb_service = ADBService(cfg.adb_path or None)
        self.coordinator = DiscoveryCoordinator(self.registry, adb_service=self.adb_service)
        self.pairing_service = PairingService(self.adb_service, self.registry)
        self.connection_service = ConnectionService(self.adb_service, self.registry)
        self.mirror_service = MirrorService(cfg, ProcessManager.get_instance())

        # Main Window
        self.main_window = MainWindow(
            config_manager=self.config_manager,
            registry=self.registry,
            coordinator=self.coordinator,
            adb_service=self.adb_service,
            pairing_service=self.pairing_service,
            connection_service=self.connection_service,
            mirror_service=self.mirror_service
        )

    def run(self) -> int:
        """Show main window and run event loop."""
        self.main_window.showNormal()
        if sys.platform == "win32" and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            try:
                hwnd = int(self.main_window.winId())
                # SW_SHOWNORMAL = 1; overrides parent STARTUPINFO SW_HIDE if launched from background host
                ctypes.windll.user32.ShowWindow(hwnd, 1)
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            except Exception:
                pass
        self.main_window.raise_()
        self.main_window.activateWindow()
        return self.qt_app.exec()
