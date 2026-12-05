"""Modern Dashboard page displaying network overview, metrics, and quick actions."""

from datetime import datetime
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QGridLayout, QScrollArea
)
from PySide6.QtCore import Signal, Qt
from core.device_registry import DeviceRegistry
from discovery.interface_detector import NetworkInterfaceInfo
from ui.components.scan_progress import ScanProgressWidget
from ui.components.device_card import DeviceCard


class StatCard(QFrame):
    """Visual metric card for key stats."""

    def __init__(self, title: str, value: str = "0", icon: str = "📊", color: str = "#38bdf8", parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 16px;
            }}
            QFrame:hover {{
                border: 1px solid {color};
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setSpacing(6)

        header = QHBoxLayout()
        icon_lbl = QLabel(icon)
        icon_lbl.setStyleSheet("font-size: 20px;")
        header.addWidget(icon_lbl)
        header.addStretch()
        layout.addLayout(header)

        self.val_lbl = QLabel(value)
        self.val_lbl.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {color};")
        layout.addWidget(self.val_lbl)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size: 12px; color: #94a3b8; font-weight: 500;")
        layout.addWidget(self.title_lbl)

    def set_value(self, val: str):
        self.val_lbl.setText(val)


class DashboardPage(QWidget):
    """Main dashboard showing network summary, stats, and scanning controls."""

    scan_requested = Signal()
    stop_scan_requested = Signal()
    view_all_devices_requested = Signal()
    device_details_requested = Signal(str)
    pair_device_requested = Signal(str)
    connect_device_requested = Signal(str)
    mirror_device_requested = Signal(str)

    def __init__(self, registry: DeviceRegistry, parent=None):
        super().__init__(parent)
        self.registry = registry

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)

        # Header: Title + Active Network Badge + Scan Button
        header = QHBoxLayout()
        header_text = QVBoxLayout()
        title = QLabel("Network Dashboard")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #f8fafc;")
        header_text.addWidget(title)

        self.network_info_lbl = QLabel("Detecting network...")
        self.network_info_lbl.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header_text.addWidget(self.network_info_lbl)
        header.addLayout(header_text)

        header.addStretch()

        self.last_scan_lbl = QLabel("Last scan: Never")
        self.last_scan_lbl.setStyleSheet("color: #64748b; font-size: 12px; margin-right: 12px;")
        header.addWidget(self.last_scan_lbl)

        self.scan_btn = QPushButton("⚡ Scan Network")
        self.scan_btn.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 8px;
                padding: 10px 22px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton:disabled { background-color: #334155; color: #64748b; }
        """)
        self.scan_btn.clicked.connect(self.scan_requested.emit)
        header.addWidget(self.scan_btn)

        main_layout.addLayout(header)

        # Progress Widget
        self.progress_widget = ScanProgressWidget()
        self.progress_widget.cancel_requested.connect(self.stop_scan_requested.emit)
        main_layout.addWidget(self.progress_widget)

        # Stat Cards Grid (4 columns)
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(14)

        self.total_card = StatCard("Discovered Devices", "0", "🌐", "#38bdf8")
        self.online_card = StatCard("Online Now", "0", "🟢", "#34d399")
        self.android_card = StatCard("Android Devices", "0", "🤖", "#a3e635")
        self.mirror_card = StatCard("Active Mirroring", "0", "📱", "#f43f5e")

        stats_layout.addWidget(self.total_card)
        stats_layout.addWidget(self.online_card)
        stats_layout.addWidget(self.android_card)
        stats_layout.addWidget(self.mirror_card)
        main_layout.addLayout(stats_layout)

        # Section: Recently Discovered / Quick Devices Header
        recents_header = QHBoxLayout()
        recents_title = QLabel("Discovered Network Devices")
        recents_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #f8fafc;")
        recents_header.addWidget(recents_title)
        recents_header.addStretch()

        view_all_btn = QPushButton("View All Devices →")
        view_all_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #38bdf8;
                border: none;
                font-weight: 600;
            }
            QPushButton:hover { text-decoration: underline; }
        """)
        view_all_btn.clicked.connect(self.view_all_devices_requested.emit)
        recents_header.addWidget(view_all_btn)
        main_layout.addLayout(recents_header)

        # Scrollable area for device cards
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.devices_container = QWidget()
        self.devices_layout = QGridLayout(self.devices_container)
        self.devices_layout.setSpacing(12)
        self.devices_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_area.setWidget(self.devices_container)
        main_layout.addWidget(self.scroll_area, 1)

    def update_interface_info(self, iface: Optional[NetworkInterfaceInfo]):
        if not iface:
            self.network_info_lbl.setText("No active network interface detected.")
            return

        wifi_part = f"Connected to Wi-Fi: <b>{iface.wifi_ssid}</b>" if iface.is_wifi and iface.wifi_ssid else f"Interface: <b>{iface.display_name}</b>"
        self.network_info_lbl.setText(
            f"{wifi_part}  |  IP: <b>{iface.ip_address}</b>  |  Subnet: <b>{iface.subnet.network_cidr}</b>"
        )

    def refresh_stats(self, active_mirroring_count: int = 0):
        all_devs = self.registry.get_all()
        online_devs = self.registry.get_online()
        android_devs = self.registry.get_android_devices()

        self.total_card.set_value(str(len(all_devs)))
        self.online_card.set_value(str(len(online_devs)))
        self.android_card.set_value(str(len(android_devs)))
        self.mirror_card.set_value(str(active_mirroring_count))

        self.render_device_cards()

    def set_last_scan_time(self, dt: datetime):
        self.last_scan_lbl.setText(f"Last scan: {dt.strftime('%H:%M:%S')}")

    def render_device_cards(self):
        # Clear existing cards
        while self.devices_layout.count():
            item = self.devices_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        devices = self.registry.get_all()
        if not devices:
            empty = QLabel("No devices discovered yet. Click 'Scan Network' to search for connected devices.")
            empty.setStyleSheet("color: #64748b; font-size: 13px; padding: 40px;")
            empty.setAlignment(Qt.AlignCenter)
            self.devices_layout.addWidget(empty, 0, 0, 1, 2)
            return

        # Arrange in a 2-column responsive grid
        col = 0
        row = 0
        for dev in devices[:12]:  # Show top 12 on dashboard
            card = DeviceCard(dev)
            card.details_clicked.connect(self.device_details_requested.emit)
            card.pair_clicked.connect(self.pair_device_requested.emit)
            card.connect_clicked.connect(self.connect_device_requested.emit)
            card.mirror_clicked.connect(self.mirror_device_requested.emit)
            self.devices_layout.addWidget(card, row, col)
            col += 1
            if col >= 2:
                col = 0
                row += 1
