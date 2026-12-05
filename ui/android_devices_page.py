"""Dedicated Android wireless debugging and device control management page."""

from typing import List, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QFrame, QScrollArea, QGridLayout, QMessageBox
)
from PySide6.QtCore import Signal, Qt
from core.device_model import NetworkDevice, ConnectionStatus, PairingStatus
from core.device_registry import DeviceRegistry
from ui.components.status_badge import StatusBadge
from ui.components.device_card import DeviceCard


class AndroidDeviceCard(QFrame):
    """Detailed card for Android devices with ADB status and mirroring action buttons."""

    pair_clicked = Signal(str)
    connect_clicked = Signal(str)
    disconnect_clicked = Signal(str)
    mirror_clicked = Signal(str)
    details_clicked = Signal(str)

    def __init__(self, device: NetworkDevice, parent=None):
        super().__init__(parent)
        self.device = device
        self.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 16px;
            }
            QFrame:hover {
                border: 1px solid #10b981;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Header
        header = QHBoxLayout()
        icon = QLabel("🤖")
        icon.setStyleSheet("font-size: 26px;")
        header.addWidget(icon)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        name_lbl = QLabel(device.display_name)
        name_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #f8fafc;")
        title_box.addWidget(name_lbl)

        sub_lbl = QLabel(f"IP: {device.ip_address}" + (f"  |  Serial: {device.adb_serial}" if device.adb_serial else ""))
        sub_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_box.addWidget(sub_lbl)
        header.addLayout(title_box)

        header.addStretch()

        # Debugging badge
        if device.android_debugging_available:
            dbg_badge = StatusBadge("Wireless Debugging Active", "android")
        else:
            dbg_badge = StatusBadge("ADB Service Not Detected", "default")
        header.addWidget(dbg_badge)

        conn_badge = StatusBadge.from_connection_status(device.android_connection_status)
        header.addWidget(conn_badge)
        layout.addLayout(header)

        # Status Grid
        status_row = QHBoxLayout()
        status_row.setSpacing(16)

        p_status = QLabel(f"Pairing: <b>{device.android_pairing_status.value}</b>")
        p_status.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        status_row.addWidget(p_status)

        c_status = QLabel(f"Connect Port: <b>{device.adb_connect_port or 5555}</b>")
        c_status.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        status_row.addWidget(c_status)

        status_row.addStretch()
        layout.addLayout(status_row)

        # Action Buttons
        actions = QHBoxLayout()
        actions.setSpacing(8)

        details_btn = QPushButton("Details")
        details_btn.setStyleSheet("""
            QPushButton {
                background-color: #334155;
                color: #e2e8f0;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QPushButton:hover { background-color: #475569; }
        """)
        details_btn.clicked.connect(lambda: self.details_clicked.emit(self.device.device_id))
        actions.addWidget(details_btn)

        actions.addStretch()

        # Pair Button
        pair_btn = QPushButton("🔑 Pair Device...")
        pair_btn.setStyleSheet("""
            QPushButton {
                background-color: #0369a1;
                color: #ffffff;
                border-radius: 6px;
                padding: 6px 14px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #0284c7; }
        """)
        pair_btn.clicked.connect(lambda: self.pair_clicked.emit(self.device.device_id))
        actions.addWidget(pair_btn)

        if device.android_connection_status == ConnectionStatus.CONNECTED:
            # Disconnect button
            disc_btn = QPushButton("Disconnect")
            disc_btn.setStyleSheet("""
                QPushButton {
                    background-color: #475569;
                    color: #ffffff;
                    border-radius: 6px;
                    padding: 6px 14px;
                    font-weight: 500;
                }
                QPushButton:hover { background-color: #64748b; }
            """)
            disc_btn.clicked.connect(lambda: self.disconnect_clicked.emit(self.device.device_id))
            actions.addWidget(disc_btn)

            # Mirror button (Active and Ready)
            mirror_btn = QPushButton("📱 Cast Screen")
            mirror_btn.setStyleSheet("""
                QPushButton {
                    background-color: #10b981;
                    color: #ffffff;
                    border-radius: 6px;
                    padding: 6px 16px;
                    font-weight: bold;
                }
                QPushButton:hover { background-color: #059669; }
            """)
            mirror_btn.clicked.connect(lambda: self.mirror_clicked.emit(self.device.device_id))
            actions.addWidget(mirror_btn)
        else:
            # Connect button
            conn_btn = QPushButton("Connect")
            conn_btn.setStyleSheet("""
                QPushButton {
                    background-color: #16a34a;
                    color: #ffffff;
                    border-radius: 6px;
                    padding: 6px 14px;
                    font-weight: 600;
                }
                QPushButton:hover { background-color: #15803d; }
            """)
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

    def __init__(self, registry: DeviceRegistry, parent=None):
        super().__init__(parent)
        self.registry = registry

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        # Header
        header = QVBoxLayout()
        title = QLabel("Android Wireless Control & Mirroring")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #f8fafc;")
        header.addWidget(title)

        subtitle = QLabel("Pair, connect, and mirror authorized Android devices over Wi-Fi without USB cables.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header.addWidget(subtitle)
        layout.addLayout(header)

        # Manual Direct Connect Bar
        manual_box = QFrame()
        manual_box.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 12px;
            }
        """)
        m_layout = QHBoxLayout(manual_box)
        m_layout.setSpacing(10)

        m_icon = QLabel("🔗")
        m_icon.setStyleSheet("font-size: 18px;")
        m_layout.addWidget(m_icon)

        m_label = QLabel("Direct IP Connect:")
        m_label.setStyleSheet("font-weight: 600; color: #f8fafc;")
        m_layout.addWidget(m_label)

        self.manual_ip_input = QLineEdit()
        self.manual_ip_input.setPlaceholderText("Android IP (e.g. 192.168.1.50)")
        m_layout.addWidget(self.manual_ip_input, 2)

        self.manual_port_input = QLineEdit()
        self.manual_port_input.setPlaceholderText("Port (default 5555)")
        self.manual_port_input.setText("5555")
        m_layout.addWidget(self.manual_port_input, 1)

        direct_connect_btn = QPushButton("Connect by IP")
        direct_connect_btn.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 7px 16px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #0369a1; }
        """)
        direct_connect_btn.clicked.connect(self._handle_manual_connect)
        m_layout.addWidget(direct_connect_btn)

        layout.addWidget(manual_box)

        # Scroll Area for Android Cards
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.cards_container = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setSpacing(12)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_area.setWidget(self.cards_container)
        layout.addWidget(self.scroll_area, 1)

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

    def refresh_devices(self):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        android_devices = self.registry.get_android_devices()
        if not android_devices:
            empty = QLabel(
                "No Android devices currently identified on Wi-Fi.<br><br>"
                "• Make sure your Android device is on the <b>same Wi-Fi</b> network.<br>"
                "• To connect directly, use the <b>Direct IP Connect</b> bar above.<br>"
                "• On Android 11+, turn on <b>Wireless debugging</b> in Developer Options."
            )
            empty.setStyleSheet("color: #64748b; font-size: 13px; padding: 40px; line-height: 150%;")
            empty.setAlignment(Qt.AlignCenter)
            empty.setTextFormat(Qt.RichText)
            self.cards_layout.addWidget(empty)
            return

        for dev in android_devices:
            card = AndroidDeviceCard(dev)
            card.pair_clicked.connect(self.pair_requested.emit)
            card.connect_clicked.connect(self.connect_requested.emit)
            card.disconnect_clicked.connect(self.disconnect_requested.emit)
            card.mirror_clicked.connect(self.mirror_requested.emit)
            card.details_clicked.connect(self.details_requested.emit)
            self.cards_layout.addWidget(card)
        self.cards_layout.addStretch()
