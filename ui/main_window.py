"""Main window for LanCast desktop application."""

import os
from datetime import datetime
from typing import Optional
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QStackedWidget, QMessageBox, QFrame
)
from PySide6.QtCore import Qt, QSize, QTimer

from app.config import AppConfig
from core.device_model import NetworkDevice
from core.device_registry import DeviceRegistry
from discovery.discovery_coordinator import DiscoveryCoordinator
from discovery.interface_detector import InterfaceDetector, NetworkInterfaceInfo
from services.adb_service import ADBService
from services.pairing_service import PairingService
from services.connection_service import ConnectionService
from services.mirror_service import MirrorService
from services.process_manager import ProcessManager
from ui.dashboard import DashboardPage
from ui.network_devices_page import NetworkDevicesPage
from ui.android_devices_page import AndroidDevicesPage
from ui.mirror_window import ActiveMirroringPage
from ui.settings_page import SettingsPage
from ui.about_page import AboutPage
from ui.pairing_dialog import PairingDialog
from ui.device_details_page import DeviceDetailsDialog
from ui.components.icons import get_svg_icon, render_svg_pixmap
from workers.network_scan_worker import NetworkScanWorker
from workers.connection_worker import ConnectionWorker, AdbScanWorker
from utils.config_manager import ConfigManager
from utils.logger import get_logger
from utils.path_utils import get_resource_path

logger = get_logger("MainWindow")


class MainWindow(QMainWindow):
    """Primary application window managing navigation and system coordinators."""

    NAV_ITEMS = [
        ("Dashboard", "dashboard", 0),
        ("Network Devices", "network", 1),
        ("Android Devices", "android", 2),
        ("Mirroring Sessions", "mirror", 3),
        ("Settings", "settings", 4),
        ("About", "about", 5),
    ]

    def __init__(
        self,
        config_manager: ConfigManager,
        registry: DeviceRegistry,
        coordinator: DiscoveryCoordinator,
        adb_service: ADBService,
        pairing_service: PairingService,
        connection_service: ConnectionService,
        mirror_service: MirrorService,
        parent=None
    ):
        super().__init__(parent)
        self.config_manager = config_manager
        self.registry = registry
        self.coordinator = coordinator
        self.adb_service = adb_service
        self.pairing_service = pairing_service
        self.connection_service = connection_service
        self.mirror_service = mirror_service

        self.current_interface: Optional[NetworkInterfaceInfo] = None
        self.scan_worker: Optional[NetworkScanWorker] = None
        self.adb_scan_worker: Optional[AdbScanWorker] = None
        self.active_conn_worker: Optional[ConnectionWorker] = None

        # Debounce bursty discovery signals so the UI never freezes on large subnets
        self._ui_refresh_timer = QTimer(self)
        self._ui_refresh_timer.setSingleShot(True)
        self._ui_refresh_timer.setInterval(250)
        self._ui_refresh_timer.timeout.connect(self._flush_ui_updates)

        self.setWindowTitle("LanCast — WiFi Network Discovery & Screen Mirroring")
        self.resize(1180, 760)
        self.setMinimumSize(940, 620)

        self._load_stylesheet()

        # Root layout: Sidebar (Left) + Stacked Content (Right)
        root_widget = QWidget()
        self.setCentralWidget(root_widget)
        root_layout = QHBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Build Sidebar
        self.sidebar = self._build_sidebar()
        root_layout.addWidget(self.sidebar)

        # Build Main Stack
        self.stack = QStackedWidget()
        self.stack.setObjectName("mainContentStack")
        root_layout.addWidget(self.stack, 1)

        # Instantiate Pages
        self.dashboard_page = DashboardPage(self.registry)
        self.devices_page = NetworkDevicesPage(self.registry)
        self.android_page = AndroidDevicesPage(self.registry, self.adb_service, self.mirror_service)
        self.mirror_page = ActiveMirroringPage(self.mirror_service)
        self.settings_page = SettingsPage(self.config_manager, self.adb_service, self.mirror_service)
        self.about_page = AboutPage()

        self.stack.addWidget(self.dashboard_page)  # 0
        self.stack.addWidget(self.devices_page)    # 1
        self.stack.addWidget(self.android_page)    # 2
        self.stack.addWidget(self.mirror_page)     # 3
        self.stack.addWidget(self.settings_page)   # 4
        self.stack.addWidget(self.about_page)      # 5

        self._connect_signals()
        self._detect_initial_interface()
        self.switch_page(0)

        if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            QTimer.singleShot(350, self.start_adb_scan)

    def _load_stylesheet(self):
        qss_path = get_resource_path("ui/styles/theme.qss")
        if qss_path.exists():
            with open(qss_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 18, 14, 16)
        layout.setSpacing(6)

        # Brand Header with Vector Logo
        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(6, 4, 6, 14)
        brand_row.setSpacing(10)

        logo_lbl = QLabel()
        logo_lbl.setFixedSize(36, 36)
        logo_lbl.setAlignment(Qt.AlignCenter)
        logo_lbl.setPixmap(render_svg_pixmap("logo", "#38bdf8", 22))
        logo_lbl.setStyleSheet("""
            QLabel {
                background-color: rgba(56, 189, 248, 0.14);
                border: 1px solid rgba(56, 189, 248, 0.30);
                border-radius: 10px;
            }
        """)
        brand_row.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title_line = QHBoxLayout()
        title_line.setSpacing(6)
        title = QLabel("LanCast")
        title.setObjectName("appTitle")
        title_line.addWidget(title)

        ver = QLabel("v1.0")
        ver.setObjectName("versionPill")
        title_line.addWidget(ver)
        title_line.addStretch()
        title_col.addLayout(title_line)

        subtitle = QLabel("WiFi Discovery & Mirror")
        subtitle.setObjectName("appSubtitle")
        title_col.addWidget(subtitle)
        brand_row.addLayout(title_col, 1)
        layout.addLayout(brand_row)

        # Navigation Buttons
        self.nav_buttons = []
        for label_text, icon_key, index in self.NAV_ITEMS:
            btn = QPushButton(f"  {label_text}")
            btn.setProperty("class", "navButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setIcon(get_svg_icon(icon_key, "#94a3b8", 17))
            btn.setIconSize(QSize(17, 17))
            btn.clicked.connect(lambda checked, idx=index: self.switch_page(idx))
            layout.addWidget(btn)
            self.nav_buttons.append((btn, icon_key, label_text))

        layout.addStretch()

        # Bottom Live Interface Status Card
        status_card = QFrame()
        status_card.setObjectName("sidebarStatusCard")
        status_card.setStyleSheet("""
            QFrame#sidebarStatusCard {
                background-color: #0b1222;
                border: 1px solid #1b253b;
                border-radius: 11px;
            }
        """)
        sc_layout = QVBoxLayout(status_card)
        sc_layout.setContentsMargins(12, 10, 12, 10)
        sc_layout.setSpacing(4)

        sc_head = QHBoxLayout()
        sc_head.setSpacing(6)
        self.sidebar_dot = QLabel("●")
        self.sidebar_dot.setStyleSheet("color: #34d399; font-size: 10px;")
        sc_head.addWidget(self.sidebar_dot)

        self.sidebar_iface_lbl = QLabel("Network Ready")
        self.sidebar_iface_lbl.setStyleSheet("color: #e2e8f0; font-size: 12px; font-weight: 600;")
        sc_head.addWidget(self.sidebar_iface_lbl, 1)
        sc_layout.addLayout(sc_head)

        self.bottom_status = QLabel("Ready")
        self.bottom_status.setWordWrap(True)
        self.bottom_status.setStyleSheet(
            "color: #64748b; font-family: 'Cascadia Code', Consolas, monospace; font-size: 10px;"
        )
        sc_layout.addWidget(self.bottom_status)
        layout.addWidget(status_card)

        return sidebar

    def _refresh_nav_badges(self):
        total_cnt = len(self.registry.get_all())
        android_cnt = len(self.registry.get_android_devices())
        stream_cnt = len(self.mirror_service.get_active_sessions())
        counts = {1: total_cnt, 2: android_cnt, 3: stream_cnt}

        for idx, (btn, icon_key, base_text) in enumerate(self.nav_buttons):
            cnt = counts.get(idx, 0)
            btn.setText(f"  {base_text} ({cnt})" if cnt > 0 else f"  {base_text}")
            is_active = btn.isChecked()
            btn.setIcon(get_svg_icon(icon_key, "#38bdf8" if is_active else "#94a3b8", 17))

    def switch_page(self, index: int):
        self.stack.setCurrentIndex(index)
        for i, (btn, icon_key, _text) in enumerate(self.nav_buttons):
            active = (i == index)
            btn.setChecked(active)
            btn.setIcon(get_svg_icon(icon_key, "#38bdf8" if active else "#94a3b8", 17))

        if index == 0:
            self.dashboard_page.refresh_stats(len(self.mirror_service.get_active_sessions()))
        elif index == 1:
            self.devices_page.apply_filters()
        elif index == 2:
            self.android_page.refresh_toolchain_status()
            self.android_page.refresh_devices()
        elif index == 3:
            self.mirror_page.refresh_sessions()
        self._refresh_nav_badges()

    def _connect_signals(self):
        self.dashboard_page.scan_requested.connect(self.start_network_scan)
        self.dashboard_page.stop_scan_requested.connect(self.stop_network_scan)
        self.dashboard_page.view_all_devices_requested.connect(lambda: self.switch_page(1))
        self.dashboard_page.device_details_requested.connect(self.show_device_details)
        self.dashboard_page.pair_device_requested.connect(self.open_pairing_dialog)
        self.dashboard_page.connect_device_requested.connect(self.connect_android_device)
        self.dashboard_page.mirror_device_requested.connect(self.start_mirroring_session)

        self.devices_page.device_details_requested.connect(self.show_device_details)
        self.devices_page.pair_device_requested.connect(self.open_pairing_dialog)
        self.devices_page.connect_device_requested.connect(self.connect_android_device)
        self.devices_page.mirror_device_requested.connect(self.start_mirroring_session)
        self.devices_page.refresh_requested.connect(self.start_network_scan)

        self.android_page.pair_requested.connect(self.open_pairing_dialog)
        self.android_page.connect_requested.connect(self.connect_android_device)
        self.android_page.disconnect_requested.connect(self.disconnect_android_device)
        self.android_page.mirror_requested.connect(self.start_mirroring_session)
        self.android_page.details_requested.connect(self.show_device_details)
        self.android_page.manual_connect_requested.connect(self.manual_connect_android)
        self.android_page.scan_adb_requested.connect(self.start_adb_scan)

        self.mirror_page.stop_mirroring_requested.connect(self.stop_mirroring_session)
        self.settings_page.settings_saved.connect(self.on_settings_saved)

    def _detect_initial_interface(self):
        cfg = self.config_manager.config
        self.current_interface = None
        if cfg.selected_interface:
            all_ifaces = InterfaceDetector.get_all_interfaces()
            matched = next((i for i in all_ifaces if i.name == cfg.selected_interface), None)
            if matched:
                self.current_interface = matched

        if not self.current_interface:
            self.current_interface = InterfaceDetector.get_best_active_interface()

        self.dashboard_page.update_interface_info(self.current_interface)
        if self.current_interface:
            ssid_or_name = self.current_interface.wifi_ssid or self.current_interface.display_name
            self.sidebar_iface_lbl.setText(ssid_or_name[:22])
            self.sidebar_dot.setStyleSheet("color: #34d399; font-size: 10px;")
            self.bottom_status.setText(f"{self.current_interface.ip_address}")
        else:
            self.sidebar_iface_lbl.setText("No Wi-Fi")
            self.sidebar_dot.setStyleSheet("color: #fb7185; font-size: 10px;")
            self.bottom_status.setText("Disconnected")

    def on_settings_saved(self, cfg: AppConfig):
        self._detect_initial_interface()
        self.android_page.refresh_toolchain_status()
        self.bottom_status.setText("Settings saved.")

    def start_network_scan(self):
        if self.scan_worker and self.scan_worker.isRunning():
            logger.warning("Scan is already in progress.")
            return

        if not self.current_interface:
            self._detect_initial_interface()
            if not self.current_interface:
                QMessageBox.warning(self, "No Network", "No active network interface was detected. Please check Wi-Fi.")
                return

        cfg = self.config_manager.config
        self.dashboard_page.scan_btn.setEnabled(False)
        self.devices_page.refresh_btn.setEnabled(False)
        self.bottom_status.setText("Scanning network...")

        self.scan_worker = NetworkScanWorker(
            coordinator=self.coordinator,
            interface=self.current_interface,
            enable_arp=cfg.arp_discovery_enabled,
            enable_neighbor=cfg.neighbor_discovery_enabled,
            enable_mdns=cfg.mdns_discovery_enabled,
            timeout=float(cfg.scan_timeout_sec)
        )

        self.scan_worker.progress_signal.connect(self.on_scan_progress)
        self.scan_worker.device_discovered_signal.connect(self.on_device_discovered)
        self.scan_worker.finished_signal.connect(self.on_scan_finished)
        self.scan_worker.error_signal.connect(self.on_scan_error)
        self.scan_worker.start()

    def stop_network_scan(self):
        if self.scan_worker and self.scan_worker.isRunning():
            self.bottom_status.setText("Stopping scan...")
            self.scan_worker.stop()

    def start_adb_scan(self):
        if self.adb_scan_worker and self.adb_scan_worker.isRunning():
            return
        self.android_page.scan_adb_btn.setEnabled(False)
        self.android_page.scan_adb_btn.setText("Scanning ADB...")
        bind_ip = self.current_interface.ip_address if self.current_interface else None
        self.adb_scan_worker = AdbScanWorker(self.coordinator, bind_ip=bind_ip, parent=self)
        self.adb_scan_worker.finished_signal.connect(self._on_adb_scan_finished)
        self.adb_scan_worker.start()

    def _on_adb_scan_finished(self, android_count: int):
        self.android_page.scan_adb_btn.setEnabled(True)
        self.android_page.scan_adb_btn.setText("Scan ADB")
        self._flush_ui_updates()
        if android_count > 0:
            self.bottom_status.setText(f"{android_count} Android device(s) ready")

    def on_scan_progress(self, percent: int, message: str, phase: str):
        count = len(self.registry.get_all())
        self.dashboard_page.progress_widget.set_progress(percent, message, count, is_running=True)
        self.bottom_status.setText(f"{percent}% • {phase}")

    def on_device_discovered(self, device: NetworkDevice):
        # Coalesce rapid updates (e.g. 150 ARP responses) into a single 250ms UI refresh
        if not self._ui_refresh_timer.isActive():
            self._ui_refresh_timer.start()

    def _flush_ui_updates(self):
        idx = self.stack.currentIndex()
        if idx == 0:
            self.dashboard_page.refresh_stats(len(self.mirror_service.get_active_sessions()))
        elif idx == 1:
            self.devices_page.apply_filters()
        elif idx == 2:
            self.android_page.refresh_devices()
        elif idx == 3:
            self.mirror_page.refresh_sessions()
        self._refresh_nav_badges()

    def on_scan_finished(self, total_count: int):
        self._ui_refresh_timer.stop()
        self.dashboard_page.scan_btn.setEnabled(True)
        self.devices_page.refresh_btn.setEnabled(True)
        self.dashboard_page.progress_widget.set_progress(
            100, f"Scan finished — {total_count} devices identified", total_count, is_running=False
        )
        self.dashboard_page.set_last_scan_time(datetime.now())
        self._flush_ui_updates()
        self.bottom_status.setText(f"{total_count} devices • {self.current_interface.ip_address if self.current_interface else ''}")

    def on_scan_error(self, err_msg: str):
        self._ui_refresh_timer.stop()
        self.dashboard_page.scan_btn.setEnabled(True)
        self.devices_page.refresh_btn.setEnabled(True)
        self.dashboard_page.progress_widget.set_progress(
            100, f"Error: {err_msg}", len(self.registry.get_all()), is_running=False
        )
        self.bottom_status.setText("Scan error.")
        QMessageBox.warning(self, "Scan Error", f"Encountered an issue during discovery:\n\n{err_msg}")

    def show_device_details(self, device_id: str):
        dev = self.registry.get_by_id(device_id)
        if dev:
            dlg = DeviceDetailsDialog(dev, self)
            dlg.pair_requested.connect(self.open_pairing_dialog)
            dlg.connect_requested.connect(self.connect_android_device)
            dlg.exec()

    def open_pairing_dialog(self, device_id: str):
        dev = self.registry.get_by_id(device_id)
        if not dev:
            return
        dlg = PairingDialog(dev, self.pairing_service, self)
        if dlg.exec():
            self.dashboard_page.refresh_stats(len(self.mirror_service.get_active_sessions()))
            self.android_page.refresh_devices()
            self._refresh_nav_badges()

    def connect_android_device(self, device_id: str):
        dev = self.registry.get_by_id(device_id)
        if not dev:
            return
        self.bottom_status.setText(f"Connecting to {dev.display_name}...")
        self.active_conn_worker = ConnectionWorker(self.connection_service, dev, dev.adb_connect_port or 5555, self)
        self.active_conn_worker.finished_signal.connect(self._on_connection_completed)
        self.active_conn_worker.start()

    def manual_connect_android(self, ip: str, port: int):
        self.bottom_status.setText(f"Connecting to {ip}:{port}...")
        dev = next((d for d in self.registry.get_all() if d.ip_address == ip), None)
        if not dev:
            dev = NetworkDevice(
                device_id=f"manual_{ip.replace('.', '_')}",
                ip_address=ip,
                is_android=True,
                adb_connect_port=port,
                discovery_sources={"Manual"}
            )
            self.registry.add_or_update(dev)

        self.active_conn_worker = ConnectionWorker(self.connection_service, dev, port, self)
        self.active_conn_worker.finished_signal.connect(self._on_connection_completed)
        self.active_conn_worker.start()

    def _on_connection_completed(self, success: bool, message: str):
        self.dashboard_page.refresh_stats(len(self.mirror_service.get_active_sessions()))
        self.android_page.refresh_devices()
        self._refresh_nav_badges()
        self.bottom_status.setText(message)
        if success:
            QMessageBox.information(self, "Connection Successful", message)
        else:
            QMessageBox.warning(self, "Connection Failed", message)

    def disconnect_android_device(self, device_id: str):
        dev = self.registry.get_by_id(device_id)
        if not dev:
            return
        if dev.adb_serial:
            self.mirror_service.stop_mirroring(dev.adb_serial)
        success, msg = self.connection_service.disconnect(dev)
        self.dashboard_page.refresh_stats(len(self.mirror_service.get_active_sessions()))
        self.android_page.refresh_devices()
        self.mirror_page.refresh_sessions()
        self._refresh_nav_badges()
        self.bottom_status.setText(msg)

    def start_mirroring_session(self, device_id: str):
        dev = self.registry.get_by_id(device_id)
        if not dev:
            return

        if not dev.is_mirror_eligible:
            QMessageBox.warning(
                self,
                "Device Not Ready",
                f"Device '{dev.display_name}' must be connected via ADB before starting mirroring.\n\n"
                "Please click 'Connect' or pair the device first."
            )
            return

        success, msg = self.mirror_service.start_mirroring(dev)
        if success:
            self.dashboard_page.refresh_stats(len(self.mirror_service.get_active_sessions()))
            self.android_page.refresh_devices()
            self.mirror_page.refresh_sessions()
            self.switch_page(3)
            self.bottom_status.setText(msg)
        else:
            QMessageBox.critical(self, "Mirroring Failed", msg)

    def stop_mirroring_session(self, session_id: str):
        self.mirror_service.stop_mirroring(session_id)
        self.dashboard_page.refresh_stats(len(self.mirror_service.get_active_sessions()))
        self.android_page.refresh_devices()
        self.mirror_page.refresh_sessions()
        self._refresh_nav_badges()
        self.bottom_status.setText("Mirroring session stopped.")

    def closeEvent(self, event):
        """Clean shutdown of background scanners and active mirroring processes."""
        logger.info("Application closing: initiating clean shutdown...")
        self._ui_refresh_timer.stop()
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.stop()
            self.scan_worker.wait(2000)
        if self.adb_scan_worker and self.adb_scan_worker.isRunning():
            self.adb_scan_worker.wait(1500)

        ProcessManager.get_instance().cleanup_all()
        event.accept()
