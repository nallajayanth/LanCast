"""Detailed device inspector view with categorized tabs and raw JSON."""

import json
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget, QWidget,
    QTableWidget, QTableWidgetItem, QTextEdit, QHeaderView
)
from PySide6.QtCore import Qt, Signal
from core.device_model import NetworkDevice
from ui.components.status_badge import StatusBadge
from utils.network_utils import is_randomized_mac


class DeviceDetailsDialog(QDialog):
    """Dialog showing comprehensive verified and inferred device information."""

    pair_requested = Signal(str)
    connect_requested = Signal(str)

    def __init__(self, device: NetworkDevice, parent=None):
        super().__init__(parent)
        self.device = device
        self.setWindowTitle(f"Device Details — {device.display_name}")
        self.resize(680, 520)
        self.setStyleSheet("QDialog { background-color: #090d16; color: #f1f5f9; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(14)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        name_lbl = QLabel(device.display_name)
        name_lbl.setStyleSheet("font-size: 20px; font-weight: 700; color: #f8fafc;")
        title_box.addWidget(name_lbl)

        sub_lbl = QLabel(f"{device.ip_address}  •  ID: {device.device_id}")
        sub_lbl.setStyleSheet(
            "font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11px; color: #94a3b8;"
        )
        title_box.addWidget(sub_lbl)
        header.addLayout(title_box, 1)

        header.addWidget(StatusBadge.from_online_status(device.online_status))
        header.addWidget(StatusBadge.from_category(device.device_category))
        layout.addLayout(header)

        # Tab Widget
        tabs = QTabWidget()
        tabs.addTab(self._build_overview_tab(), "Overview")
        tabs.addTab(self._build_services_tab(), "Advertised Services")
        tabs.addTab(self._build_android_tab(), "Android Debugging")
        tabs.addTab(self._build_raw_json_tab(), "Raw JSON")
        layout.addWidget(tabs, 1)

        # Action & Close buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        if "LocalInterface" not in device.discovery_sources and device.ip_address != "USB":
            pair_btn = QPushButton("Pair as Android...")
            pair_btn.setProperty("class", "secondaryButton")
            pair_btn.setCursor(Qt.PointingHandCursor)
            pair_btn.clicked.connect(self._on_pair_clicked)
            btn_layout.addWidget(pair_btn)

            conn_btn = QPushButton("Connect via ADB")
            conn_btn.setProperty("class", "successButton")
            conn_btn.setCursor(Qt.PointingHandCursor)
            conn_btn.clicked.connect(self._on_connect_clicked)
            btn_layout.addWidget(conn_btn)

        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setProperty("class", "secondaryButton")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def _on_pair_clicked(self):
        self.accept()
        self.pair_requested.emit(self.device.device_id)

    def _on_connect_clicked(self):
        self.accept()
        self.connect_requested.emit(self.device.device_id)

    def _create_table(self, rows: list) -> QTableWidget:
        table = QTableWidget(len(rows), 2)
        table.setHorizontalHeaderLabels(["Attribute", "Value"])
        table.setAlternatingRowColors(True)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.verticalHeader().setVisible(False)
        for idx, (attr, val) in enumerate(rows):
            item_a = QTableWidgetItem(str(attr))
            item_a.setFlags(Qt.ItemIsEnabled)
            item_b = QTableWidgetItem(str(val))
            item_b.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            table.setItem(idx, 0, item_a)
            table.setItem(idx, 1, item_b)
        return table

    def _build_overview_tab(self) -> QWidget:
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout(widget)
        d = self.device
        mac_note = "Layer 2"
        if d.mac_address and is_randomized_mac(d.mac_address):
            mac_note = "Randomized / Private Wi-Fi MAC (hides hardware vendor)"
        hostname_val = d.hostname or "Not advertised (device blocks DNS/NetBIOS/mDNS/UPnP)"
        rows = [
            ("IP Address", f"{d.ip_address} (Verified)"),
            ("MAC Address", f"{d.mac_address or 'Unknown / Not exposed'} ({mac_note})"),
            ("Hostname / Friendly Name", hostname_val),
            ("Manufacturer (OUI)", f"{d.manufacturer or 'Unknown'} (Inferred from MAC / UPnP)"),
            ("Device Category", f"{d.device_category.value} (Confidence: {int(d.confidence * 100)}%)"),
            ("Discovery Sources", ", ".join(sorted(d.discovery_sources)) or "Direct"),
            ("Online Status", d.online_status.value),
            ("First Discovered", d.first_discovered.strftime("%Y-%m-%d %H:%M:%S")),
            ("Last Seen", d.last_seen.strftime("%Y-%m-%d %H:%M:%S")),
        ]
        if d.open_service_metadata:
            for k, v in d.open_service_metadata.items():
                rows.append((f"Metadata ({k})", str(v)))
        layout.addWidget(self._create_table(rows))
        return widget

    def _build_services_tab(self) -> QWidget:
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout(widget)
        if not self.device.advertised_services:
            lbl = QLabel("No mDNS or network services advertised by this device.")
            lbl.setStyleSheet("color: #94a3b8; padding: 24px;")
            lbl.setAlignment(Qt.AlignCenter)
            layout.addWidget(lbl)
            return widget

        rows = []
        for s in self.device.advertised_services:
            props = ", ".join(f"{k}={v}" for k, v in s.properties.items()) or "None"
            rows.append((s.service_type, f"Port {s.port}  |  {s.name}  |  Properties: {props}"))

        layout.addWidget(self._create_table(rows))
        return widget

    def _build_android_tab(self) -> QWidget:
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout(widget)
        d = self.device
        rows = [
            ("Is Android Device", "Yes" if d.is_android else "No / Unlikely"),
            ("Wireless Debugging Available", "Yes (mDNS advertised)" if d.android_debugging_available else "Not detected on network"),
            ("Pairing Status", d.android_pairing_status.value),
            ("Connection Status", d.android_connection_status.value),
            ("ADB Pairing Port", str(d.adb_pairing_port or "Auto-negotiate")),
            ("ADB Connect Port", str(d.adb_connect_port or "5555 (Default)")),
            ("ADB Serial", str(d.adb_serial or "Not connected")),
            ("Screen Mirroring Eligible", "Yes" if d.is_mirror_eligible else "No (Requires ADB connection)"),
            ("Mirroring Active", "Yes" if d.mirroring_active else "No"),
        ]
        layout.addWidget(self._create_table(rows))
        return widget

    def _build_raw_json_tab(self) -> QWidget:
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout(widget)
        edit = QTextEdit()
        edit.setReadOnly(True)
        edit.setStyleSheet("""
            QTextEdit {
                background-color: #0b1222;
                color: #38bdf8;
                font-family: 'Cascadia Code', Consolas, monospace;
                font-size: 11px;
                border: 1px solid #1e293b;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        edit.setText(json.dumps(self.device.to_dict(), indent=2))
        layout.addWidget(edit)
        return widget
