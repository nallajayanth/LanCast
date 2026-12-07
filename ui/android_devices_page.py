"""Dedicated Android wireless debugging and device control management page."""

from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QFrame, QScrollArea, QMessageBox
)
from PySide6.QtCore import Signal, Qt
from core.device_model import NetworkDevice, ConnectionStatus
from core.device_registry import DeviceRegistry
from services.adb_service import ADBService
from services.mirror_service import MirrorService
from ui.components.status_badge import StatusBadge
from ui.components.icons import render_svg_pixmap


class AndroidDeviceCard(QFrame):
    """Polished card for Android devices with ADB status and mirroring action buttons."""

    pair_clicked = Signal(str)
    connect_clicked = Signal(str)
    disconnect_clicked = Signal(str)
    mirror_clicked = Signal(str)
    details_clicked = Signal(str)

    def __init__(self, device: NetworkDevice, parent=None):
        super().__init__(parent)
        self.device = device
        self.setObjectName("androidCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        # Header
        header = QHBoxLayout()
        header.setSpacing(12)

        icon_box = QLabel()
        icon_box.setFixedSize(44, 44)
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setPixmap(render_svg_pixmap("android", "#4ade80", 24))
        icon_box.setStyleSheet("""
            QLabel {
                background-color: rgba(34, 197, 94, 0.14);
                border: 1px solid rgba(34, 197, 94, 0.30);
                border-radius: 12px;
            }
        """)
        header.addWidget(icon_box)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        name_lbl = QLabel(device.display_name)
        name_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #f8fafc;")
        title_box.addWidget(name_lbl)

        sub_lbl = QLabel(
            f"IP: {device.ip_address}"
            + (f"  •  Serial: {device.adb_serial}" if device.adb_serial else "")
        )
        sub_lbl.setStyleSheet(
            "font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11px; color: #94a3b8;"
        )
        title_box.addWidget(sub_lbl)
        header.addLayout(title_box, 1)

        if device.android_debugging_available:
            header.addWidget(StatusBadge("Wireless Debugging Active", "android"))
        else:
            header.addWidget(StatusBadge("ADB Service Not Detected", "default"))

        header.addWidget(StatusBadge.from_connection_status(device.android_connection_status))
        layout.addLayout(header)

        # Status Metadata Strip
        status_row = QHBoxLayout()
        status_row.setSpacing(16)

        p_status = QLabel(f"Pairing: <b style='color:#f1f5f9'>{device.android_pairing_status.value}</b>")
        p_status.setStyleSheet("color: #94a3b8; font-size: 12px;")
        status_row.addWidget(p_status)

        c_status = QLabel(f"Connect Port: <code style='color:#38bdf8'>{device.adb_connect_port or 5555}</code>")
        c_status.setStyleSheet("color: #94a3b8; font-size: 12px;")
        status_row.addWidget(c_status)

        if device.adb_pairing_port:
            pair_port = QLabel(f"Pairing Port: <code style='color:#fbbf24'>{device.adb_pairing_port}</code>")
            pair_port.setStyleSheet("color: #94a3b8; font-size: 12px;")
            status_row.addWidget(pair_port)

        status_row.addStretch()
        layout.addLayout(status_row)

        # Divider
        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setFixedHeight(1)
        divider.setStyleSheet("background-color: #1b253b; border: none;")
        layout.addWidget(divider)

        # Action Buttons
        actions = QHBoxLayout()
        actions.setSpacing(8)

        details_btn = QPushButton("Inspect Details")
        details_btn.setProperty("class", "secondaryButton")
        details_btn.setCursor(Qt.PointingHandCursor)
        details_btn.clicked.connect(lambda: self.details_clicked.emit(self.device.device_id))
        actions.addWidget(details_btn)

        actions.addStretch()

        if device.ip_address != "USB":
            pair_btn = QPushButton("Pair with Code...")
            pair_btn.setProperty("class", "secondaryButton")
            pair_btn.setCursor(Qt.PointingHandCursor)
            pair_btn.clicked.connect(lambda: self.pair_clicked.emit(self.device.device_id))
            actions.addWidget(pair_btn)

        if device.android_connection_status == ConnectionStatus.CONNECTED:
            if device.ip_address != "USB":
                disc_btn = QPushButton("Disconnect")
                disc_btn.setProperty("class", "secondaryButton")
                disc_btn.setCursor(Qt.PointingHandCursor)
                disc_btn.clicked.connect(lambda: self.disconnect_clicked.emit(self.device.device_id))
                actions.addWidget(disc_btn)

            mirror_btn = QPushButton("Cast Screen")
            mirror_btn.setProperty("class", "primaryButton")
            mirror_btn.setCursor(Qt.PointingHandCursor)
            mirror_btn.clicked.connect(lambda: self.mirror_clicked.emit(self.device.device_id))
            actions.addWidget(mirror_btn)
        else:
            conn_btn = QPushButton("Connect Wirelessly")
            conn_btn.setProperty("class", "successButton")
            conn_btn.setCursor(Qt.PointingHandCursor)
            conn_btn.clicked.connect(lambda: self.connect_clicked.emit(self.device.device_id))
            actions.addWidget(conn_btn)

        layout.addLayout(actions)


class AndroidDevicesPage(QWidget):
    """Management view for Android devices and manual wireless connections."""

    pair_requested = Signal(str)
    connect_requested = Signal(str)
    disconnect_requested = Signal(str)
    mirror_requested = Signal(str)
    details_requested = Signal(str)
    manual_connect_requested = Signal(str, int)  # ip, port
    scan_adb_requested = Signal()
    open_settings_requested = Signal()

    def __init__(
        self,
        registry: DeviceRegistry,
        adb_service: Optional[ADBService] = None,
        mirror_service: Optional[MirrorService] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.registry = registry
        self.adb_service = adb_service
        self.mirror_service = mirror_service

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # Header + Toolchain Status
        header = QHBoxLayout()
        header_text = QVBoxLayout()
        header_text.setSpacing(3)
        title = QLabel("Android Wireless Control")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #f8fafc;")
        header_text.addWidget(title)

        subtitle = QLabel("Pair, connect, and cast authorized Android devices over Wi-Fi without USB cables")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header_text.addWidget(subtitle)
        header.addLayout(header_text)
        header.addStretch()

        self.adb_pill = StatusBadge("ADB: Checking...", "default")
        self.scrcpy_pill = StatusBadge("scrcpy: Checking...", "default")
        header.addWidget(self.adb_pill)
        header.addWidget(self.scrcpy_pill)

        self.scan_adb_btn = QPushButton("Scan ADB")
        self.scan_adb_btn.setProperty("class", "secondaryButton")
        self.scan_adb_btn.setCursor(Qt.PointingHandCursor)
        self.scan_adb_btn.clicked.connect(self.scan_adb_requested.emit)
        header.addWidget(self.scan_adb_btn)
        layout.addLayout(header)

        # Manual Direct Connect Bar
        manual_box = QFrame()
        manual_box.setObjectName("manualConnectBox")
        manual_box.setStyleSheet("""
            QFrame#manualConnectBox {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 12px;
            }
        """)
        m_layout = QHBoxLayout(manual_box)
        m_layout.setContentsMargins(16, 12, 16, 12)
        m_layout.setSpacing(10)

        m_label = QLabel("Direct IP Connect")
        m_label.setStyleSheet("font-weight: 600; color: #f8fafc; min-width: 120px;")
        m_layout.addWidget(m_label)

        self.manual_ip_input = QLineEdit()
        self.manual_ip_input.setPlaceholderText("Android IP address (e.g. 192.168.1.50)")
        m_layout.addWidget(self.manual_ip_input, 2)

        self.manual_port_input = QLineEdit()
        self.manual_port_input.setPlaceholderText("Port (default 5555)")
        self.manual_port_input.setText("5555")
        m_layout.addWidget(self.manual_port_input, 1)

        direct_connect_btn = QPushButton("Connect by IP")
        direct_connect_btn.setProperty("class", "primaryButton")
        direct_connect_btn.setCursor(Qt.PointingHandCursor)
        direct_connect_btn.clicked.connect(self._handle_manual_connect)
        m_layout.addWidget(direct_connect_btn)

        layout.addWidget(manual_box)

        # Scroll Area for Android Cards
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.cards_container = QWidget()
        self.cards_container.setObjectName("transparentContainer")
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setSpacing(12)
        self.cards_layout.setContentsMargins(0, 0, 6, 0)
        self.cards_layout.setAlignment(Qt.AlignTop)
        self.scroll_area.setWidget(self.cards_container)
        layout.addWidget(self.scroll_area, 1)

        self.refresh_toolchain_status()

    def refresh_toolchain_status(self):
        if self.adb_service:
            if self.adb_service.is_available():
                self.adb_pill.setText("● ADB Ready")
                self.adb_pill.setBadgeType("online")
            else:
                self.adb_pill.setText("⚠ ADB Not Found")
                self.adb_pill.setBadgeType("warning")

        if self.mirror_service:
            if self.mirror_service.is_available():
                self.scrcpy_pill.setText("● scrcpy Ready")
                self.scrcpy_pill.setBadgeType("online")
            else:
                self.scrcpy_pill.setText("⚠ scrcpy Not Found")
                self.scrcpy_pill.setBadgeType("warning")

    def _handle_manual_connect(self):
        ip = self.manual_ip_input.text().strip()
        port_str = self.manual_port_input.text().strip() or "5555"

        if not ip:
            QMessageBox.warning(self, "Missing IP", "Please enter the Android device's IP address.")
            return

        if not port_str.isdigit():
            QMessageBox.warning(self, "Invalid Port", "Port must be numeric.")
            return

        self.manual_connect_requested.emit(ip, int(port_str))

    def _build_onboarding_empty_state(self) -> QFrame:
        box = QFrame()
        box.setObjectName("androidEmptyCard")
        box.setStyleSheet("""
            QFrame#androidEmptyCard {
                background-color: #111a2e;
                border: 1px dashed #26354d;
                border-radius: 16px;
            }
        """)
        v = QVBoxLayout(box)
        v.setContentsMargins(32, 36, 32, 36)
        v.setSpacing(14)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(54, 54)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setPixmap(render_svg_pixmap("android", "#4ade80", 28))
        icon_lbl.setStyleSheet("""
            QLabel {
                background-color: rgba(34, 197, 94, 0.12);
                border: 1px solid rgba(34, 197, 94, 0.28);
                border-radius: 27px;
            }
        """)
        v.addWidget(icon_lbl, 0, Qt.AlignCenter)

        headline = QLabel("No Android devices detected on Wi-Fi yet")
        headline.setStyleSheet("font-size: 16px; font-weight: 700; color: #f8fafc;")
        headline.setAlignment(Qt.AlignCenter)
        v.addWidget(headline)

        steps = QLabel(
            "<div style='color:#94a3b8; line-height:165%;'>"
            "<b style='color:#e2e8f0'>1.</b> Connect your PC and Android phone to the <b>same Wi-Fi network</b>.<br>"
            "<b style='color:#e2e8f0'>2.</b> On Android 11+, open <b>Developer options → Wireless debugging</b>.<br>"
            "<b style='color:#e2e8f0'>3.</b> Run a <b>Network Scan</b> or enter your phone's IP &amp; port in <b>Direct IP Connect</b> above."
            "</div>"
        )
        steps.setTextFormat(Qt.RichText)
        steps.setAlignment(Qt.AlignCenter)
        v.addWidget(steps)
        return box

    def refresh_devices(self):
        self.cards_container.setUpdatesEnabled(False)
        try:
            while self.cards_layout.count():
                item = self.cards_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.hide()
                    widget.setParent(None)
                    widget.deleteLater()

            android_devices = self.registry.get_android_devices()
            if not android_devices:
                self.cards_layout.addWidget(self._build_onboarding_empty_state())
                return

            for dev in android_devices:
                card = AndroidDeviceCard(dev)
                card.pair_clicked.connect(self.pair_requested.emit)
                card.connect_clicked.connect(self.connect_requested.emit)
                card.disconnect_clicked.connect(self.disconnect_requested.emit)
                card.mirror_clicked.connect(self.mirror_requested.emit)
                card.details_clicked.connect(self.details_requested.emit)
                self.cards_layout.addWidget(card)
        finally:
            self.cards_container.setUpdatesEnabled(True)
