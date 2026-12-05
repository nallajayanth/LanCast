"""Detailed device inspector view with categorized tabs and raw JSON."""

import json
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget, QWidget,
    QTableWidget, QTableWidgetItem, QTextEdit, QHeaderView
)
from PySide6.QtCore import Qt
from core.device_model import NetworkDevice
from ui.components.status_badge import StatusBadge
from utils.network_utils import is_randomized_mac


class DeviceDetailsDialog(QDialog):
    """Dialog showing comprehensive verified and inferred device information."""

    def __init__(self, device: NetworkDevice, parent=None):
        super().__init__(parent)
        self.device = device
        self.setWindowTitle(f"Device Details — {device.display_name}")
        self.resize(650, 500)
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        name_lbl = QLabel(device.display_name)
        name_lbl.setStyleSheet("font-size: 20px; font-weight: bold; color: #38bdf8;")
        title_box.addWidget(name_lbl)

        sub_lbl = QLabel(f"Identifier: {device.device_id}")
        sub_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_box.addWidget(sub_lbl)
        header.addLayout(title_box)

        header.addStretch()
        header.addWidget(StatusBadge.from_online_status(device.online_status))
        header.addWidget(StatusBadge.from_category(device.device_category))
        layout.addLayout(header)

        # Tab Widget
        tabs = QTabWidget()
        tabs.addTab(self._build_overview_tab(), "Overview")
        tabs.addTab(self._build_services_tab(), "Advertised Services")
        tabs.addTab(self._build_android_tab(), "Android Debugging")
        tabs.addTab(self._build_raw_json_tab(), "Raw Data")
        layout.addWidget(tabs)

        # Close button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setProperty("class", "secondaryButton")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #334155;
                color: #ffffff;
                border-radius: 6px;
                padding: 6px 18px;
            }
            QPushButton:hover { background-color: #475569; }
        """)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def _create_table(self, rows: list) -> QTableWidget:
        table = QTableWidget(len(rows), 2)
        table.setHorizontalHeaderLabels(["Attribute", "Value"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.verticalHeader().setVisible(False)
        table.setStyleSheet("""
            QTableWidget {
                background-color: #1e293b;
                gridline-color: #334155;
                border: 1px solid #334155;
                border-radius: 6px;
                color: #f8fafc;
            }
            QHeaderView::section {
                background-color: #0b1120;
                color: #94a3b8;
                padding: 6px;
                font-weight: 600;
            }
        """)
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
            ("Device Category", f"{d.device_category.value} (Confidence: {int(d.confidence*100)}%)"),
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
        layout = QVBoxLayout(widget)
        if not self.device.advertised_services:
            lbl = QLabel("No mDNS or network services advertised by this device.")
            lbl.setStyleSheet("color: #94a3b8; padding: 20px;")
            lbl.setAlignment(Qt.AlignCenter)
            layout.addWidget(lbl)
            return widget

        rows = []
        for s in self.device.advertised_services:
            props = ", ".join(f"{k}={v}" for k, v in s.properties.items()) or "None"
            rows.append((s.service_type, f"Port {s.port} | {s.name} | Properties: {props}"))

        layout.addWidget(self._create_table(rows))
        return widget

    def _build_android_tab(self) -> QWidget:
        widget = QWidget()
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
        layout = QVBoxLayout(widget)
        edit = QTextEdit()
        edit.setReadOnly(True)
        edit.setStyleSheet("""
            QTextEdit {
                background-color: #0b1120;
                color: #38bdf8;
                font-family: Consolas, monospace;
                font-size: 11px;
                border: 1px solid #334155;
                border-radius: 6px;
            }
        """)
        edit.setText(json.dumps(self.device.to_dict(), indent=2))
        layout.addWidget(edit)
        return widget
