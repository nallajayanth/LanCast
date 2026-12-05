"""Settings and configuration management page."""

import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QSpinBox,
    QCheckBox, QLineEdit, QFileDialog, QFrame, QScrollArea, QMessageBox, QGroupBox
)
from PySide6.QtCore import Signal, Qt
from app.config import AppConfig
from discovery.interface_detector import InterfaceDetector, NetworkInterfaceInfo
from services.adb_service import ADBService
from services.mirror_service import MirrorService
from utils.config_manager import ConfigManager
from utils.logger import get_logger

logger = get_logger("SettingsPage")


class SettingsPage(QWidget):
    """Configuration interface for network, discovery, ADB, and scrcpy."""

    settings_saved = Signal(AppConfig)

    def __init__(
        self,
        config_manager: ConfigManager,
        adb_service: ADBService,
        mirror_service: MirrorService,
        parent=None
    ):
        super().__init__(parent)
        self.config_manager = config_manager
        self.adb_service = adb_service
        self.mirror_service = mirror_service

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QVBoxLayout()
        title = QLabel("Application Settings")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #f8fafc;")
        header.addWidget(title)

        subtitle = QLabel("Configure network scanning, discovery engines, ADB, and scrcpy mirroring.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header.addWidget(subtitle)
        layout.addLayout(header)

        # Group 1: Network & Discovery
        net_group = self._build_network_group()
        layout.addWidget(net_group)

        # Group 2: Android Debug Bridge (ADB)
        adb_group = self._build_adb_group()
        layout.addWidget(adb_group)

        # Group 3: Scrcpy Screen Mirroring
        scrcpy_group = self._build_scrcpy_group()
        layout.addWidget(scrcpy_group)

        # Save Button
        save_layout = QHBoxLayout()
        save_layout.addStretch()

        self.save_btn = QPushButton("💾 Save Settings")
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 8px;
                padding: 10px 24px;
                font-weight: 600;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #0369a1; }
        """)
        self.save_btn.clicked.connect(self.save_settings)
        save_layout.addWidget(self.save_btn)
        layout.addLayout(save_layout)

        layout.addStretch()
        scroll.setWidget(container)

        main_vbox = QVBoxLayout(self)
        main_vbox.setContentsMargins(0, 0, 0, 0)
        main_vbox.addWidget(scroll)

        self.load_values()

    def _create_frame(self, title_text: str) -> tuple[QFrame, QVBoxLayout]:
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 16px;
            }
        """)
        flayout = QVBoxLayout(frame)
        flayout.setSpacing(12)
        flabel = QLabel(title_text)
        flabel.setStyleSheet("font-size: 15px; font-weight: bold; color: #38bdf8;")
        flayout.addWidget(flabel)
        return frame, flayout

    def _build_network_group(self) -> QWidget:
        frame, flayout = self._create_frame("🌐 Network & Discovery Configuration")

        # Interface selector
        iface_row = QHBoxLayout()
        iface_lbl = QLabel("Selected Interface:")
        iface_lbl.setStyleSheet("font-weight: 500; min-width: 150px;")
        self.iface_combo = QComboBox()
        self.populate_interfaces()
        iface_row.addWidget(iface_lbl)
        iface_row.addWidget(self.iface_combo, 1)
        flayout.addLayout(iface_row)

        # Discovery checkboxes
        flayout.addWidget(QLabel("Enabled Discovery Engines:"))
        engines_layout = QHBoxLayout()
        self.arp_cb = QCheckBox("ARP Discovery (Scapy Layer 2)")
        self.neighbor_cb = QCheckBox("Windows Neighbor Cache")
        self.mdns_cb = QCheckBox("mDNS Service Discovery (Zeroconf)")
        engines_layout.addWidget(self.arp_cb)
        engines_layout.addWidget(self.neighbor_cb)
        engines_layout.addWidget(self.mdns_cb)
        flayout.addLayout(engines_layout)

        # Scan Timeout
        timeout_row = QHBoxLayout()
        timeout_lbl = QLabel("Scan Timeout (seconds):")
        timeout_lbl.setStyleSheet("min-width: 150px;")
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(2, 60)
        self.timeout_spin.setValue(8)
        timeout_row.addWidget(timeout_lbl)
        timeout_row.addWidget(self.timeout_spin)
        timeout_row.addStretch()
        flayout.addLayout(timeout_row)

        return frame

    def _build_adb_group(self) -> QWidget:
        frame, flayout = self._create_frame("🤖 Android Debug Bridge (ADB)")

        row = QHBoxLayout()
        lbl = QLabel("ADB Executable:")
        lbl.setStyleSheet("min-width: 150px;")
        self.adb_path_input = QLineEdit()
        self.adb_path_input.setPlaceholderText("Auto-detect from PATH or Android SDK")
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_adb)

        test_btn = QPushButton("Test ADB")
        test_btn.setStyleSheet("background-color: #334155;")
        test_btn.clicked.connect(self._test_adb)

        row.addWidget(lbl)
        row.addWidget(self.adb_path_input, 1)
        row.addWidget(browse_btn)
        row.addWidget(test_btn)
        flayout.addLayout(row)

        self.adb_status_lbl = QLabel("")
        self.adb_status_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        flayout.addWidget(self.adb_status_lbl)

        return frame

    def _build_scrcpy_group(self) -> QWidget:
        frame, flayout = self._create_frame("📱 Scrcpy Mirroring Engine & Stream Quality")

        row = QHBoxLayout()
        lbl = QLabel("scrcpy Executable:")
        lbl.setStyleSheet("min-width: 150px;")
        self.scrcpy_path_input = QLineEdit()
        self.scrcpy_path_input.setPlaceholderText("Auto-detect from PATH or resources/scrcpy")

        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_scrcpy)

        test_btn = QPushButton("Test scrcpy")
        test_btn.setStyleSheet("background-color: #334155;")
        test_btn.clicked.connect(self._test_scrcpy)

        row.addWidget(lbl)
        row.addWidget(self.scrcpy_path_input, 1)
        row.addWidget(browse_btn)
        row.addWidget(test_btn)
        flayout.addLayout(row)

        self.scrcpy_status_lbl = QLabel("")
        self.scrcpy_status_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        flayout.addWidget(self.scrcpy_status_lbl)

        # Video quality options
        quality_row = QHBoxLayout()
        quality_row.addWidget(QLabel("Video Bitrate:"))
        self.bitrate_combo = QComboBox()
        self.bitrate_combo.addItems(["2M", "4M", "8M", "12M", "16M", "24M"])
        quality_row.addWidget(self.bitrate_combo)

        quality_row.addWidget(QLabel("Max FPS:"))
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(["30", "60", "90", "120"])
        quality_row.addWidget(self.fps_combo)

        quality_row.addWidget(QLabel("Max Resolution:"))
        self.res_combo = QComboBox()
        self.res_combo.addItems(["1080", "1440", "1920", "2560", "0 (Native)"])
        quality_row.addWidget(self.res_combo)

        quality_row.addStretch()
        flayout.addLayout(quality_row)

        # Flags
        flags_row = QHBoxLayout()
        self.stay_awake_cb = QCheckBox("Prevent phone from sleeping (--stay-awake)")
        self.turn_off_cb = QCheckBox("Turn phone screen off while mirroring")
        self.fullscreen_cb = QCheckBox("Start mirror window in fullscreen")
        flags_row.addWidget(self.stay_awake_cb)
        flags_row.addWidget(self.turn_off_cb)
        flags_row.addWidget(self.fullscreen_cb)
        flayout.addLayout(flags_row)

        return frame

    def populate_interfaces(self):
        self.iface_combo.clear()
        self.iface_combo.addItem("Auto-detect Best Interface", None)
        try:
            ifaces = InterfaceDetector.get_all_interfaces()
            for i in ifaces:
                self.iface_combo.addItem(i.summary_label, i.name)
        except Exception as e:
            logger.error(f"Failed to list network interfaces: {e}")

    def load_values(self):
        cfg = self.config_manager.config
        # Select interface
        if cfg.selected_interface:
            idx = self.iface_combo.findData(cfg.selected_interface)
            if idx >= 0:
                self.iface_combo.setCurrentIndex(idx)

        self.arp_cb.setChecked(cfg.arp_discovery_enabled)
        self.neighbor_cb.setChecked(cfg.neighbor_discovery_enabled)
        self.mdns_cb.setChecked(cfg.mdns_discovery_enabled)
        self.timeout_spin.setValue(cfg.scan_timeout_sec)

        self.adb_path_input.setText(cfg.adb_path)
        self.scrcpy_path_input.setText(cfg.scrcpy_path)

        idx = self.bitrate_combo.findText(cfg.scrcpy_bitrate)
        if idx >= 0:
            self.bitrate_combo.setCurrentIndex(idx)

        idx = self.fps_combo.findText(str(cfg.scrcpy_max_fps))
        if idx >= 0:
            self.fps_combo.setCurrentIndex(idx)

        idx = self.res_combo.findText(str(cfg.scrcpy_max_size))
        if idx >= 0:
            self.res_combo.setCurrentIndex(idx)

        self.stay_awake_cb.setChecked(cfg.scrcpy_stay_awake)
        self.turn_off_cb.setChecked(cfg.scrcpy_turn_screen_off)
        self.fullscreen_cb.setChecked(cfg.scrcpy_fullscreen)

    def save_settings(self):
        cfg = self.config_manager.config
        cfg.selected_interface = self.iface_combo.currentData()
        cfg.arp_discovery_enabled = self.arp_cb.isChecked()
        cfg.neighbor_discovery_enabled = self.neighbor_cb.isChecked()
        cfg.mdns_discovery_enabled = self.mdns_cb.isChecked()
        cfg.scan_timeout_sec = self.timeout_spin.value()

        cfg.adb_path = self.adb_path_input.text().strip()
        cfg.scrcpy_path = self.scrcpy_path_input.text().strip()

        cfg.scrcpy_bitrate = self.bitrate_combo.currentText()
        cfg.scrcpy_max_fps = int(self.fps_combo.currentText())
        res_text = self.res_combo.currentText().split()[0]
        cfg.scrcpy_max_size = int(res_text)

        cfg.scrcpy_stay_awake = self.stay_awake_cb.isChecked()
        cfg.scrcpy_turn_screen_off = self.turn_off_cb.isChecked()
        cfg.scrcpy_fullscreen = self.fullscreen_cb.isChecked()

        saved = self.config_manager.save(cfg)
        if saved:
            # Update service custom paths
            self.adb_service._custom_path = cfg.adb_path or None
            self.mirror_service.config = cfg
            self.settings_saved.emit(cfg)
            QMessageBox.information(self, "Settings Saved", "Application settings have been saved successfully.")
        else:
            QMessageBox.critical(self, "Error", "Failed to write configuration file.")

    def _browse_adb(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select adb.exe", "", "Executables (*.exe);;All Files (*)")
        if path:
            self.adb_path_input.setText(path)

    def _test_adb(self):
        custom = self.adb_path_input.text().strip() or None
        svc = ADBService(custom)
        exe = svc.find_adb_executable()
        if not exe:
            self.adb_status_lbl.setText("❌ adb.exe not found. Please install Android SDK or provide path.")
            self.adb_status_lbl.setStyleSheet("color: #ef4444;")
            return
        ver = svc.get_version()
        if ver:
            self.adb_status_lbl.setText(f"✓ Found at: {exe} ({ver})")
            self.adb_status_lbl.setStyleSheet("color: #22c55e;")
        else:
            self.adb_status_lbl.setText(f"✓ Found at: {exe} (Could not query version)")
            self.adb_status_lbl.setStyleSheet("color: #f59e0b;")

    def _browse_scrcpy(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select scrcpy.exe", "", "Executables (*.exe);;All Files (*)")
        if path:
            self.scrcpy_path_input.setText(path)

    def _test_scrcpy(self):
        custom = self.scrcpy_path_input.text().strip() or None
        cfg = AppConfig(scrcpy_path=custom or "")
        svc = MirrorService(cfg)
        exe = svc.find_scrcpy_executable()
        if exe:
            self.scrcpy_status_lbl.setText(f"✓ Found at: {exe}")
            self.scrcpy_status_lbl.setStyleSheet("color: #22c55e;")
        else:
            self.scrcpy_status_lbl.setText("❌ scrcpy.exe not found. Please download scrcpy or provide path.")
            self.scrcpy_status_lbl.setStyleSheet("color: #ef4444;")
