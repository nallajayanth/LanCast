"""Modern Dashboard page displaying network overview, metrics, and quick actions."""

from datetime import datetime
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QGridLayout, QScrollArea,
    QSizePolicy
)
from PySide6.QtCore import Signal, Qt, QSize
from core.device_registry import DeviceRegistry
from discovery.interface_detector import NetworkInterfaceInfo
from ui.components.scan_progress import ScanProgressWidget
from ui.components.device_card import DeviceCard
from ui.components.icons import get_svg_icon, render_svg_pixmap


class StatCard(QFrame):
    """Polished KPI metric card with vector icon badge."""

    def __init__(self, title: str, icon_name: str, color: str, bg_tint: str, parent=None):
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet(f"""
            QFrame#statCard {{
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 14px;
            }}
            QFrame#statCard:hover {{
                border: 1px solid {color};
                background-color: #152038;
            }}
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        icon_box = QLabel()
        icon_box.setFixedSize(44, 44)
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setPixmap(render_svg_pixmap(icon_name, color=color, size=22))
        icon_box.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_tint};
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 12px;
            }}
        """)
        layout.addWidget(icon_box)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.val_lbl = QLabel("0")
        self.val_lbl.setStyleSheet(f"font-size: 26px; font-weight: 700; color: {color};")
        text_col.addWidget(self.val_lbl)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size: 12px; color: #94a3b8; font-weight: 500;")
        text_col.addWidget(self.title_lbl)
        layout.addLayout(text_col, 1)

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
        main_layout.setContentsMargins(28, 24, 28, 24)
        main_layout.setSpacing(18)

        # Page Header
        header = QHBoxLayout()
        header_text = QVBoxLayout()
        header_text.setSpacing(3)
        title = QLabel("Network Overview")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #f8fafc;")
        header_text.addWidget(title)

        subtitle = QLabel("Discover local Wi-Fi devices and cast authorized Android screens")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header_text.addWidget(subtitle)
        header.addLayout(header_text)

        header.addStretch()

        self.last_scan_lbl = QLabel("Last scan: Never")
        self.last_scan_lbl.setStyleSheet("""
            background-color: #111a2e;
            color: #94a3b8;
            border: 1px solid #1e293b;
            border-radius: 8px;
            padding: 6px 12px;
            font-size: 12px;
        """)
        header.addWidget(self.last_scan_lbl)

        self.scan_btn = QPushButton("  Scan Network")
        self.scan_btn.setIcon(get_svg_icon("scan", "#ffffff", 16))
        self.scan_btn.setIconSize(QSize(16, 16))
        self.scan_btn.setProperty("class", "primaryButton")
        self.scan_btn.setCursor(Qt.PointingHandCursor)
        self.scan_btn.clicked.connect(self.scan_requested.emit)
        header.addWidget(self.scan_btn)

        main_layout.addLayout(header)

        # Active Network Banner Card
        net_banner = QFrame()
        net_banner.setObjectName("netBanner")
        net_banner.setStyleSheet("""
            QFrame#netBanner {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 12px;
            }
        """)
        net_layout = QHBoxLayout(net_banner)
        net_layout.setContentsMargins(16, 12, 16, 12)
        net_layout.setSpacing(12)

        wifi_icon = QLabel()
        wifi_icon.setFixedSize(36, 36)
        wifi_icon.setAlignment(Qt.AlignCenter)
        wifi_icon.setPixmap(render_svg_pixmap("wifi", "#38bdf8", 20))
        wifi_icon.setStyleSheet("""
            QLabel {
                background-color: rgba(56, 189, 248, 0.12);
                border-radius: 9px;
            }
        """)
        net_layout.addWidget(wifi_icon)

        self.network_info_lbl = QLabel("Detecting active network interface...")
        self.network_info_lbl.setTextFormat(Qt.RichText)
        self.network_info_lbl.setStyleSheet("color: #cbd5e1; font-size: 13px;")
        net_layout.addWidget(self.network_info_lbl, 1)

        self.iface_status_pill = QLabel("● Active")
        self.iface_status_pill.setStyleSheet("""
            background-color: rgba(16, 185, 129, 0.14);
            color: #34d399;
            border: 1px solid rgba(16, 185, 129, 0.35);
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        """)
        net_layout.addWidget(self.iface_status_pill)
        main_layout.addWidget(net_banner)

        # Scan Progress Bar Strip
        self.progress_widget = ScanProgressWidget()
        self.progress_widget.cancel_requested.connect(self.stop_scan_requested.emit)
        main_layout.addWidget(self.progress_widget)

        # Stat Cards Grid (4 columns)
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(14)

        self.total_card = StatCard("Discovered Devices", "network", "#38bdf8", "rgba(56, 189, 248, 0.14)")
        self.online_card = StatCard("Online Now", "online", "#34d399", "rgba(16, 185, 129, 0.14)")
        self.android_card = StatCard("Android Devices", "android", "#4ade80", "rgba(34, 197, 94, 0.14)")
        self.mirror_card = StatCard("Active Streams", "mirror", "#a78bfa", "rgba(139, 92, 246, 0.14)")

        stats_layout.addWidget(self.total_card)
        stats_layout.addWidget(self.online_card)
        stats_layout.addWidget(self.android_card)
        stats_layout.addWidget(self.mirror_card)
        main_layout.addLayout(stats_layout)

        # Section: Discovered Devices Header
        recents_header = QHBoxLayout()
        recents_title = QLabel("Discovered Network Devices")
        recents_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #f8fafc;")
        recents_header.addWidget(recents_title)
        recents_header.addStretch()

        view_all_btn = QPushButton("View All Devices →")
        view_all_btn.setProperty("class", "ghostButton")
        view_all_btn.setCursor(Qt.PointingHandCursor)
        view_all_btn.clicked.connect(self.view_all_devices_requested.emit)
        recents_header.addWidget(view_all_btn)
        main_layout.addLayout(recents_header)

        # Scrollable Device Cards Grid
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.devices_container = QWidget()
        self.devices_container.setObjectName("transparentContainer")
        self.devices_layout = QGridLayout(self.devices_container)
        self.devices_layout.setSpacing(14)
        self.devices_layout.setContentsMargins(0, 0, 6, 0)
        self.devices_layout.setAlignment(Qt.AlignTop)
        self.devices_layout.setColumnStretch(0, 1)
        self.devices_layout.setColumnStretch(1, 1)
        self.scroll_area.setWidget(self.devices_container)
        main_layout.addWidget(self.scroll_area, 1)

    def update_interface_info(self, iface: Optional[NetworkInterfaceInfo]):
        if not iface:
            self.network_info_lbl.setText("<b>No active network interface detected.</b> Check your Wi-Fi connection.")
            self.iface_status_pill.setText("○ Offline")
            self.iface_status_pill.setStyleSheet("""
                background-color: rgba(244, 63, 94, 0.14);
                color: #fb7185;
                border: 1px solid rgba(244, 63, 94, 0.35);
                border-radius: 10px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 600;
            """)
            return

        wifi_part = (
            f"Wi-Fi: <b style='color:#f8fafc'>{iface.wifi_ssid}</b>"
            if iface.is_wifi and iface.wifi_ssid
            else f"Interface: <b style='color:#f8fafc'>{iface.display_name}</b>"
        )
        gw_part = f"  &nbsp;•&nbsp;  Gateway: <code style='color:#38bdf8'>{iface.gateway}</code>" if iface.gateway else ""
        self.network_info_lbl.setText(
            f"{wifi_part}  &nbsp;•&nbsp;  Local IP: <code style='color:#38bdf8'>{iface.ip_address}</code>"
            f"  &nbsp;•&nbsp;  Subnet: <code style='color:#cbd5e1'>{iface.subnet.network_cidr}</code>{gw_part}"
        )
        self.iface_status_pill.setText("● Connected")
        self.iface_status_pill.setStyleSheet("""
            background-color: rgba(16, 185, 129, 0.14);
            color: #34d399;
            border: 1px solid rgba(16, 185, 129, 0.35);
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        """)

    def refresh_stats(self, active_mirroring_count: int = 0):
        all_devs = self.registry.get_all()
        online_devs = self.registry.get_online()
        android_devs = self.registry.get_android_devices()

        self.total_card.set_value(str(len(all_devs)))
        self.online_card.set_value(str(len(online_devs)))
        self.android_card.set_value(str(len(android_devs)))
        self.mirror_card.set_value(str(active_mirroring_count))
        self.progress_widget.update_count(len(all_devs))

        self.render_device_cards()

    def set_last_scan_time(self, dt: datetime):
        self.last_scan_lbl.setText(f"Last scan: {dt.strftime('%H:%M:%S')}")

    def _build_empty_state(self) -> QFrame:
        empty_card = QFrame()
        empty_card.setObjectName("emptyCard")
        empty_card.setStyleSheet("""
            QFrame#emptyCard {
                background-color: #111a2e;
                border: 1px dashed #26354d;
                border-radius: 16px;
            }
        """)
        v = QVBoxLayout(empty_card)
        v.setContentsMargins(32, 42, 32, 42)
        v.setSpacing(12)
        v.setAlignment(Qt.AlignCenter)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(56, 56)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setPixmap(render_svg_pixmap("logo", "#38bdf8", 32))
        icon_lbl.setStyleSheet("""
            QLabel {
                background-color: rgba(56, 189, 248, 0.10);
                border: 1px solid rgba(56, 189, 248, 0.25);
                border-radius: 28px;
            }
        """)
        v.addWidget(icon_lbl, 0, Qt.AlignCenter)

        headline = QLabel("No devices discovered yet")
        headline.setStyleSheet("font-size: 16px; font-weight: 700; color: #f8fafc;")
        headline.setAlignment(Qt.AlignCenter)
        v.addWidget(headline)

        hint = QLabel(
            "Click Scan Network to discover phones, laptops, Smart TVs, printers, and Android debugging endpoints on your Wi-Fi."
        )
        hint.setWordWrap(True)
        hint.setMaximumWidth(460)
        hint.setStyleSheet("color: #94a3b8; font-size: 13px;")
        hint.setAlignment(Qt.AlignCenter)
        v.addWidget(hint)

        cta = QPushButton("  Start Network Scan")
        cta.setIcon(get_svg_icon("scan", "#ffffff", 15))
        cta.setProperty("class", "primaryButton")
        cta.setCursor(Qt.PointingHandCursor)
        cta.clicked.connect(self.scan_requested.emit)
        v.addWidget(cta, 0, Qt.AlignCenter)

        return empty_card

    def render_device_cards(self):
        while self.devices_layout.count():
            item = self.devices_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        devices = self.registry.get_all()
        if not devices:
            self.devices_layout.addWidget(self._build_empty_state(), 0, 0, 1, 2)
            return

        col = 0
        row = 0
        for dev in devices[:12]:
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
