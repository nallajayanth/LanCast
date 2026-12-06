"""Settings and configuration management page."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QSpinBox,
    QCheckBox, QLineEdit, QFileDialog, QFrame, QScrollArea, QMessageBox
)
from PySide6.QtCore import Signal, Qt
from app.config import AppConfig
from discovery.interface_detector import InterfaceDetector
from services.adb_service import ADBService
from services.mirror_service import MirrorService
from ui.components.icons import render_svg_pixmap
from utils.config_manager import ConfigManager
from utils.logger import get_logger
from utils.network_utils import is_npcap_installed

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
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        container = QWidget()
        container.setObjectName("transparentContainer")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # Header
        header = QHBoxLayout()
        header_text = QVBoxLayout()
        header_text.setSpacing(3)
        title = QLabel("Settings")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #f8fafc;")
        header_text.addWidget(title)

        subtitle = QLabel("Configure network adapter selection, discovery engines, ADB, and scrcpy stream quality")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header_text.addWidget(subtitle)
        header.addLayout(header_text)
        header.addStretch()

        self.save_btn = QPushButton("Save Settings")
        self.save_btn.setProperty("class", "primaryButton")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.clicked.connect(self.save_settings)
        header.addWidget(self.save_btn)
        layout.addLayout(header)

        # Sections
        layout.addWidget(self._build_network_group())
        layout.addWidget(self._build_adb_group())
        layout.addWidget(self._build_scrcpy_group())
        layout.addStretch()

        scroll.setWidget(container)

        main_vbox = QVBoxLayout(self)
        main_vbox.setContentsMargins(0, 0, 0, 0)
        main_vbox.addWidget(scroll)

        self.load_values()

    def _create_frame(self, title_text: str, icon_name: str, accent: str) -> tuple[QFrame, QVBoxLayout]:
        frame = QFrame()
        frame.setObjectName("settingsGroupCard")
        frame.setStyleSheet("""
            QFrame#settingsGroupCard {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 14px;
            }
        """)
        flayout = QVBoxLayout(frame)
        flayout.setContentsMargins(20, 18, 20, 18)
        flayout.setSpacing(14)

        head = QHBoxLayout()
        head.setSpacing(10)
        icon_lbl = QLabel()
        icon_lbl.setFixedSize(28, 28)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setPixmap(render_svg_pixmap(icon_name, accent, 16))
        icon_lbl.setStyleSheet(f"""
            QLabel {{
                background-color: rgba(56, 189, 248, 0.12);
                border-radius: 8px;
            }}
        """)
        head.addWidget(icon_lbl)

        flabel = QLabel(title_text)
        flabel.setStyleSheet("font-size: 15px; font-weight: 700; color: #f8fafc;")
        head.addWidget(flabel)
        head.addStretch()
        flayout.addLayout(head)

        return frame, flayout

    def _build_network_group(self) -> QWidget:
        frame, flayout = self._create_frame("Network & Discovery", "network", "#38bdf8")

        iface_row = QHBoxLayout()
        iface_lbl = QLabel("Network Interface")
        iface_lbl.setStyleSheet("font-weight: 500; color: #cbd5e1; min-width: 150px;")
        self.iface_combo = QComboBox()
        self.populate_interfaces()
        iface_row.addWidget(iface_lbl)
        iface_row.addWidget(self.iface_combo, 1)
        flayout.addLayout(iface_row)

        eng_lbl = QLabel("Enabled Discovery Engines")
        eng_lbl.setStyleSheet("font-weight: 500; color: #cbd5e1;")
        flayout.addWidget(eng_lbl)

        self.arp_cb = QCheckBox("ARP Sweep (Scapy L2 / Windows Native SendARP)")
        self.neighbor_cb = QCheckBox("Windows Neighbor Cache (Get-NetNeighbor / arp -a)")
        self.mdns_cb = QCheckBox("mDNS && SSDP/UPnP Service Discovery")
        flayout.addWidget(self.arp_cb)
        flayout.addWidget(self.neighbor_cb)
        flayout.addWidget(self.mdns_cb)

        timeout_row = QHBoxLayout()
        timeout_lbl = QLabel("Scan Timeout (seconds)")
        timeout_lbl.setStyleSheet("font-weight: 500; color: #cbd5e1; min-width: 150px;")
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(2, 60)
        self.timeout_spin.setValue(8)
        timeout_row.addWidget(timeout_lbl)
        timeout_row.addWidget(self.timeout_spin)
        timeout_row.addStretch()
        flayout.addLayout(timeout_row)

        npcap_ok = is_npcap_installed()
        npcap_note = QLabel(
            "● Npcap detected (Scapy Layer 2 active)"
            if npcap_ok
            else "● Npcap not installed — Windows native SendARP fallback is active automatically"
        )
        npcap_note.setWordWrap(True)
        npcap_note.setStyleSheet(
            f"color: {'#34d399' if npcap_ok else '#94a3b8'}; font-size: 12px;"
        )
        flayout.addWidget(npcap_note)

        return frame

    def _build_adb_group(self) -> QWidget:
        frame, flayout = self._create_frame("Android Debug Bridge (ADB)", "android", "#4ade80")

        row = QHBoxLayout()
        row.setSpacing(8)
        lbl = QLabel("ADB Executable")
        lbl.setStyleSheet("font-weight: 500; color: #cbd5e1; min-width: 150px;")
        self.adb_path_input = QLineEdit()
        self.adb_path_input.setPlaceholderText("Auto-detect from PATH, resources/adb, or Android SDK")

        browse_btn = QPushButton("Browse...")
        browse_btn.setProperty("class", "secondaryButton")
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.clicked.connect(self._browse_adb)

        test_btn = QPushButton("Test ADB")
        test_btn.setProperty("class", "secondaryButton")
        test_btn.setCursor(Qt.PointingHandCursor)
        test_btn.clicked.connect(self._test_adb)

        row.addWidget(lbl)
        row.addWidget(self.adb_path_input, 1)
        row.addWidget(browse_btn)
        row.addWidget(test_btn)
        flayout.addLayout(row)

        self.adb_status_lbl = QLabel("")
        self.adb_status_lbl.setStyleSheet("font-size: 12px; color: #94a3b8;")
        flayout.addWidget(self.adb_status_lbl)

        return frame

    def _build_scrcpy_group(self) -> QWidget:
        frame, flayout = self._create_frame("Scrcpy Mirroring & Stream Quality", "mirror", "#a78bfa")

        row = QHBoxLayout()
        row.setSpacing(8)
        lbl = QLabel("scrcpy Executable")
        lbl.setStyleSheet("font-weight: 500; color: #cbd5e1; min-width: 150px;")
        self.scrcpy_path_input = QLineEdit()
        self.scrcpy_path_input.setPlaceholderText("Auto-detect from PATH or resources/scrcpy")

        browse_btn = QPushButton("Browse...")
        browse_btn.setProperty("class", "secondaryButton")
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.clicked.connect(self._browse_scrcpy)

        test_btn = QPushButton("Test scrcpy")
        test_btn.setProperty("class", "secondaryButton")
        test_btn.setCursor(Qt.PointingHandCursor)
        test_btn.clicked.connect(self._test_scrcpy)

        row.addWidget(lbl)
        row.addWidget(self.scrcpy_path_input, 1)
        row.addWidget(browse_btn)
        row.addWidget(test_btn)
        flayout.addLayout(row)

        self.scrcpy_status_lbl = QLabel("")
        self.scrcpy_status_lbl.setStyleSheet("font-size: 12px; color: #94a3b8;")
        flayout.addWidget(self.scrcpy_status_lbl)

        quality_row = QHBoxLayout()
        quality_row.setSpacing(12)
        quality_row.addWidget(QLabel("Bitrate"))
        self.bitrate_combo = QComboBox()
        self.bitrate_combo.addItems(["2M", "4M", "8M", "12M", "16M", "24M"])
        quality_row.addWidget(self.bitrate_combo)

        quality_row.addWidget(QLabel("Max FPS"))
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(["30", "60", "90", "120"])
        quality_row.addWidget(self.fps_combo)

        quality_row.addWidget(QLabel("Max Resolution"))
        self.res_combo = QComboBox()
        self.res_combo.addItems(["1080", "1440", "1920", "2560", "0 (Native)"])
        quality_row.addWidget(self.res_combo)

        quality_row.addStretch()
        flayout.addLayout(quality_row)

        self.stay_awake_cb = QCheckBox("Keep phone awake (--stay-awake)")
        self.turn_off_cb = QCheckBox("Turn phone screen off while mirroring")
        self.fullscreen_cb = QCheckBox("Start mirror window in fullscreen")
        flayout.addWidget(self.stay_awake_cb)
        flayout.addWidget(self.turn_off_cb)
        flayout.addWidget(self.fullscreen_cb)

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
            self.adb_status_lbl.setText("✕ adb.exe not found. Install Android Platform Tools or browse to it.")
            self.adb_status_lbl.setStyleSheet("color: #f87171;")
            return
        ver = svc.get_version()
        if ver:
            self.adb_status_lbl.setText(f"✓ Found: {exe} ({ver})")
            self.adb_status_lbl.setStyleSheet("color: #34d399;")
        else:
            self.adb_status_lbl.setText(f"✓ Found: {exe} (Version check unavailable)")
            self.adb_status_lbl.setStyleSheet("color: #fbbf24;")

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
            self.scrcpy_status_lbl.setText(f"✓ Found: {exe}")
            self.scrcpy_status_lbl.setStyleSheet("color: #34d399;")
        else:
            self.scrcpy_status_lbl.setText("✕ scrcpy.exe not found. Download scrcpy or browse to it.")
            self.scrcpy_status_lbl.setStyleSheet("color: #f87171;")
