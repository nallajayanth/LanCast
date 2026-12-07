"""Comprehensive Network Devices page with search, filters, sorting, card & table views."""

from typing import List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, QCheckBox,
    QPushButton, QScrollArea, QGridLayout, QFrame, QStackedWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Signal, Qt, QSize
from core.device_model import DeviceCategory, NetworkDevice
from core.device_registry import DeviceRegistry
from ui.components.device_card import DeviceCard
from ui.components.icons import get_svg_icon, render_svg_pixmap


class NetworkDevicesPage(QWidget):
    """Browses, filters, searches, and inspects all network devices."""

    device_details_requested = Signal(str)
    pair_device_requested = Signal(str)
    connect_device_requested = Signal(str)
    mirror_device_requested = Signal(str)
    refresh_requested = Signal()

    CARDS_PAGE_SIZE = 48

    def __init__(self, registry: DeviceRegistry, parent=None):
        super().__init__(parent)
        self.registry = registry
        self._filtered_devices: List[NetworkDevice] = []
        self._cards_limit = self.CARDS_PAGE_SIZE

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        # Header
        header = QHBoxLayout()
        header_text = QVBoxLayout()
        header_text.setSpacing(3)
        title = QLabel("Network Devices")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #f8fafc;")
        header_text.addWidget(title)

        self.summary_lbl = QLabel("0 devices found on local network")
        self.summary_lbl.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header_text.addWidget(self.summary_lbl)
        header.addLayout(header_text)

        header.addStretch()

        # Segmented View Switcher (Cards | Table)
        seg_wrap = QFrame()
        seg_wrap.setObjectName("segWrap")
        seg_wrap.setStyleSheet("""
            QFrame#segWrap {
                background-color: #0b1222;
                border: 1px solid #1e293b;
                border-radius: 9px;
            }
        """)
        seg_layout = QHBoxLayout(seg_wrap)
        seg_layout.setContentsMargins(3, 3, 3, 3)
        seg_layout.setSpacing(2)

        self.cards_mode_btn = QPushButton("Cards")
        self.cards_mode_btn.setProperty("class", "segmentBtn")
        self.cards_mode_btn.setCheckable(True)
        self.cards_mode_btn.setChecked(True)
        self.cards_mode_btn.setCursor(Qt.PointingHandCursor)
        self.cards_mode_btn.clicked.connect(lambda: self._set_view_mode(0))

        self.table_mode_btn = QPushButton("Table")
        self.table_mode_btn.setProperty("class", "segmentBtn")
        self.table_mode_btn.setCheckable(True)
        self.table_mode_btn.setCursor(Qt.PointingHandCursor)
        self.table_mode_btn.clicked.connect(lambda: self._set_view_mode(1))

        seg_layout.addWidget(self.cards_mode_btn)
        seg_layout.addWidget(self.table_mode_btn)
        header.addWidget(seg_wrap)

        self.refresh_btn = QPushButton("  Rescan")
        self.refresh_btn.setIcon(get_svg_icon("scan", "#ffffff", 15))
        self.refresh_btn.setIconSize(QSize(15, 15))
        self.refresh_btn.setProperty("class", "primaryButton")
        self.refresh_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        header.addWidget(self.refresh_btn)

        layout.addLayout(header)

        # Elevated Filter Toolbar Card
        toolbar = QFrame()
        toolbar.setObjectName("filterToolbar")
        toolbar.setStyleSheet("""
            QFrame#filterToolbar {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 12px;
            }
        """)
        filter_bar = QHBoxLayout(toolbar)
        filter_bar.setContentsMargins(12, 10, 12, 10)
        filter_bar.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name, IP, MAC, or vendor...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.apply_filters)
        filter_bar.addWidget(self.search_input, 2)

        self.category_combo = QComboBox()
        self.category_combo.addItem("All Categories", None)
        for cat in DeviceCategory:
            self.category_combo.addItem(cat.value, cat)
        self.category_combo.currentIndexChanged.connect(self.apply_filters)
        filter_bar.addWidget(self.category_combo, 1)

        self.sort_combo = QComboBox()
        self.sort_combo.addItem("Sort: IP Address", "ip")
        self.sort_combo.addItem("Sort: Name", "name")
        self.sort_combo.addItem("Sort: Manufacturer", "vendor")
        self.sort_combo.addItem("Sort: Category", "category")
        self.sort_combo.addItem("Sort: Last Seen", "last_seen")
        self.sort_combo.currentIndexChanged.connect(self.apply_filters)
        filter_bar.addWidget(self.sort_combo, 1)

        self.online_only_cb = QCheckBox("Online Only")
        self.online_only_cb.stateChanged.connect(self.apply_filters)
        filter_bar.addWidget(self.online_only_cb)

        layout.addWidget(toolbar)

        # Stacked View: 0 = Cards Grid, 1 = Power-User Table
        self.view_stack = QStackedWidget()

        # Page 0: Cards Scroll Area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.cards_container = QWidget()
        self.cards_container.setObjectName("transparentContainer")
        self.cards_layout = QGridLayout(self.cards_container)
        self.cards_layout.setSpacing(14)
        self.cards_layout.setContentsMargins(0, 0, 6, 0)
        self.cards_layout.setAlignment(Qt.AlignTop)
        self.cards_layout.setColumnStretch(0, 1)
        self.cards_layout.setColumnStretch(1, 1)
        self.scroll_area.setWidget(self.cards_container)
        self.view_stack.addWidget(self.scroll_area)

        # Page 1: Table View
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "Device Name", "IP Address", "MAC Address", "Vendor / Privacy",
            "Category", "Status", "Sources"
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.cellDoubleClicked.connect(self._on_table_double_click)
        self.view_stack.addWidget(self.table)

        layout.addWidget(self.view_stack, 1)

    def _set_view_mode(self, idx: int):
        self.view_stack.setCurrentIndex(idx)
        self.cards_mode_btn.setChecked(idx == 0)
        self.table_mode_btn.setChecked(idx == 1)

    def _on_table_double_click(self, row: int, _col: int):
        if 0 <= row < len(self._filtered_devices):
            self.device_details_requested.emit(self._filtered_devices[row].device_id)

    def apply_filters(self):
        """Filter, sort, and render devices."""
        query = self.search_input.text().strip()
        selected_cat = self.category_combo.currentData()
        online_only = self.online_only_cb.isChecked()
        sort_by = self.sort_combo.currentData()

        devices = self.registry.filter(
            category=selected_cat,
            online_only=online_only,
            query=query if query else None
        )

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

        self._filtered_devices = devices
        self._cards_limit = self.CARDS_PAGE_SIZE
        noun = "device" if len(devices) == 1 else "devices"
        self.summary_lbl.setText(f"{len(devices)} {noun} matching current filters")
        if self.view_stack.currentIndex() == 0:
            self.render_cards(devices)
        else:
            self.render_table(devices)

    def _set_view_mode(self, idx: int):
        self.view_stack.setCurrentIndex(idx)
        self.cards_mode_btn.setChecked(idx == 0)
        self.table_mode_btn.setChecked(idx == 1)
        if idx == 0:
            self.render_cards(self._filtered_devices)
        else:
            self.render_table(self._filtered_devices)

    def render_cards(self, devices: List[NetworkDevice]):
        self.cards_container.setUpdatesEnabled(False)
        try:
            while self.cards_layout.count():
                item = self.cards_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.hide()
                    widget.setParent(None)
                    widget.deleteLater()

            if not devices:
                empty_frame = QFrame()
                empty_frame.setObjectName("devicesEmptyCard")
                empty_frame.setStyleSheet("""
                    QFrame#devicesEmptyCard {
                        background-color: #111a2e;
                        border: 1px dashed #26354d;
                        border-radius: 14px;
                    }
                """)
                ev = QVBoxLayout(empty_frame)
                ev.setContentsMargins(32, 40, 32, 40)
                ev.setSpacing(10)
                icon_lbl = QLabel()
                icon_lbl.setPixmap(render_svg_pixmap("network", "#64748b", 28))
                icon_lbl.setAlignment(Qt.AlignCenter)
                ev.addWidget(icon_lbl)
                empty = QLabel("No devices matched your search or filter criteria.")
                empty.setStyleSheet("color: #94a3b8; font-size: 14px; font-weight: 500;")
                empty.setAlignment(Qt.AlignCenter)
                ev.addWidget(empty)
                self.cards_layout.addWidget(empty_frame, 0, 0, 1, 2)
                return

            visible = devices[:self._cards_limit]
            col = 0
            row = 0
            for dev in visible:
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

            remaining = len(devices) - len(visible)
            if remaining > 0:
                more_row = row + (1 if col > 0 else 0)
                more_btn = QPushButton(f"Load More Devices ({remaining} remaining) — or switch to Table view")
                more_btn.setProperty("class", "secondaryButton")
                more_btn.setCursor(Qt.PointingHandCursor)
                more_btn.clicked.connect(self._load_more_cards)
                self.cards_layout.addWidget(more_btn, more_row, 0, 1, 2)
        finally:
            self.cards_container.setUpdatesEnabled(True)

    def _load_more_cards(self):
        self._cards_limit += self.CARDS_PAGE_SIZE
        self.render_cards(self._filtered_devices)

    def render_table(self, devices: List[NetworkDevice]):
        self.table.setUpdatesEnabled(False)
        try:
            self.table.setRowCount(len(devices))
            for r, d in enumerate(devices):
                self.table.setItem(r, 0, QTableWidgetItem(d.display_name))
                self.table.setItem(r, 1, QTableWidgetItem(d.ip_address))
                self.table.setItem(r, 2, QTableWidgetItem(d.mac_address or "—"))
                self.table.setItem(r, 3, QTableWidgetItem(d.manufacturer or "Unknown"))
                self.table.setItem(r, 4, QTableWidgetItem(d.device_category.value))
                self.table.setItem(r, 5, QTableWidgetItem(d.online_status.value))
                self.table.setItem(r, 6, QTableWidgetItem(", ".join(sorted(d.discovery_sources))))
        finally:
            self.table.setUpdatesEnabled(True)
