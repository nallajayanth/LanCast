"""Comprehensive Network Devices page with search, filters, sorting, and cards."""

from typing import List, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, QCheckBox,
    QPushButton, QScrollArea, QGridLayout
)
from PySide6.QtCore import Signal, Qt
from core.device_model import DeviceCategory, NetworkDevice
from core.device_registry import DeviceRegistry
from ui.components.device_card import DeviceCard


class NetworkDevicesPage(QWidget):
    """Browses, filters, searches, and inspects all network devices."""

    device_details_requested = Signal(str)
    pair_device_requested = Signal(str)
    connect_device_requested = Signal(str)
    mirror_device_requested = Signal(str)
    refresh_requested = Signal()

    def __init__(self, registry: DeviceRegistry, parent=None):
        super().__init__(parent)
        self.registry = registry

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header
        header = QHBoxLayout()
        header_text = QVBoxLayout()
        title = QLabel("Discovered Network Devices")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #f8fafc;")
        header_text.addWidget(title)

        self.summary_lbl = QLabel("0 devices found on local network")
        self.summary_lbl.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header_text.addWidget(self.summary_lbl)
        header.addLayout(header_text)

        header.addStretch()

        self.refresh_btn = QPushButton("🔄 Refresh")
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 500;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        header.addWidget(self.refresh_btn)

        layout.addLayout(header)

        # Filter bar
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(10)

        # Search box
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search by IP, MAC, hostname, or vendor...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.apply_filters)
        filter_bar.addWidget(self.search_input, 2)

        # Category dropdown
        self.category_combo = QComboBox()
        self.category_combo.addItem("All Categories", None)
        for cat in DeviceCategory:
            self.category_combo.addItem(cat.value, cat)
        self.category_combo.currentIndexChanged.connect(self.apply_filters)
        filter_bar.addWidget(self.category_combo, 1)

        # Sort dropdown
        self.sort_combo = QComboBox()
        self.sort_combo.addItem("Sort by IP Address", "ip")
        self.sort_combo.addItem("Sort by Hostname", "name")
        self.sort_combo.addItem("Sort by Manufacturer", "vendor")
        self.sort_combo.addItem("Sort by Category", "category")
        self.sort_combo.addItem("Sort by Last Seen", "last_seen")
        self.sort_combo.currentIndexChanged.connect(self.apply_filters)
        filter_bar.addWidget(self.sort_combo, 1)

        # Online only toggle
        self.online_only_cb = QCheckBox("Online Only")
        self.online_only_cb.setStyleSheet("color: #cbd5e1; font-weight: 500;")
        self.online_only_cb.stateChanged.connect(self.apply_filters)
        filter_bar.addWidget(self.online_only_cb)

        layout.addLayout(filter_bar)

        # Scroll Area for Device Cards Grid
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.cards_container = QWidget()
        self.cards_layout = QGridLayout(self.cards_container)
        self.cards_layout.setSpacing(12)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_area.setWidget(self.cards_container)
        layout.addWidget(self.scroll_area, 1)

    def apply_filters(self):
        """Filter, sort, and render devices."""
        query = self.search_input.text().strip()
        selected_cat = self.category_combo.currentData()
        online_only = self.online_only_cb.isChecked()
        sort_by = self.sort_combo.currentData()

        # Query registry
        devices = self.registry.filter(
            category=selected_cat,
            online_only=online_only,
            query=query if query else None
        )

        # Sort
        if sort_by == "ip":
            def ip_key(d: NetworkDevice):
                try:
                    return [int(p) for p in d.ip_address.split(".")]
                except Exception:
                    return [0, 0, 0, 0]
            devices.sort(key=ip_key)
        elif sort_by == "name":
            devices.sort(key=lambda d: (d.display_name or "").lower())
        elif sort_by == "vendor":
            devices.sort(key=lambda d: (d.manufacturer or "zzzz").lower())
        elif sort_by == "category":
            devices.sort(key=lambda d: d.device_category.value)
        elif sort_by == "last_seen":
            devices.sort(key=lambda d: d.last_seen, reverse=True)

        self.summary_lbl.setText(f"{len(devices)} device(s) matching criteria")
        self.render_cards(devices)

    def render_cards(self, devices: List[NetworkDevice]):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not devices:
            empty = QLabel("No devices matched your search or filters.")
            empty.setStyleSheet("color: #64748b; font-size: 14px; padding: 40px;")
            empty.setAlignment(Qt.AlignCenter)
            self.cards_layout.addWidget(empty, 0, 0, 1, 2)
            return

        col = 0
        row = 0
        for dev in devices:
            card = DeviceCard(dev)
            card.details_clicked.connect(self.device_details_requested.emit)
            card.pair_clicked.connect(self.pair_device_requested.emit)
            card.connect_clicked.connect(self.connect_device_requested.emit)
            card.mirror_clicked.connect(self.mirror_device_requested.emit)
            self.cards_layout.addWidget(card, row, col)
            col += 1
            if col >= 2:
                col = 0
                row += 1
