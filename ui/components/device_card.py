"""Interactive modern device card widget for desktop dashboard."""

from PySide6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget
)
from PySide6.QtCore import Signal, Qt
from core.device_model import NetworkDevice, DeviceCategory, OnlineStatus, ConnectionStatus
from ui.components.status_badge import StatusBadge


class DeviceCard(QFrame):
    """Card widget representing an individual discovered network device."""

    details_clicked = Signal(str)  # device_id
    pair_clicked = Signal(str)     # device_id
    connect_clicked = Signal(str)  # device_id
    mirror_clicked = Signal(str)   # device_id

    CATEGORY_ICONS = {
        DeviceCategory.MOBILE: "📱",
        DeviceCategory.COMPUTER: "💻",
        DeviceCategory.SMART_TV: "📺",
        DeviceCategory.PRINTER: "🖨️",
        DeviceCategory.IOT: "💡",
        DeviceCategory.NETWORK_DEVICE: "🌐",
        DeviceCategory.UNKNOWN: "📦"
    }

    def __init__(self, device: NetworkDevice, parent=None):
        super().__init__(parent)
        self.device = device
        self.setProperty("class", "cardFrame")
        self.setStyleSheet("""
            QFrame.cardFrame {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 12px;
            }
            QFrame.cardFrame:hover {
                border: 1px solid #0284c7;
                background-color: #243248;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        # Header: Icon + Name + Online Badge
        header = QHBoxLayout()
        icon = self.CATEGORY_ICONS.get(device.device_category, "📦")
        self.icon_label = QLabel(icon)
        self.icon_label.setStyleSheet("font-size: 24px;")
        header.addWidget(self.icon_label)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        self.name_label = QLabel(device.display_name)
        self.name_label.setStyleSheet("font-size: 15px; font-weight: bold; color: #f8fafc;")
        title_box.addWidget(self.name_label)

        sub_info = f"{device.ip_address}" + (f" • {device.mac_address}" if device.mac_address else "")
        self.sub_label = QLabel(sub_info)
        self.sub_label.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_box.addWidget(self.sub_label)
        header.addLayout(title_box)

        header.addStretch()

        self.status_badge = StatusBadge.from_online_status(device.online_status)
        header.addWidget(self.status_badge)
        layout.addLayout(header)

        # Middle Metadata: Manufacturer & Category & Discovery sources
        meta_layout = QHBoxLayout()
        meta_layout.setSpacing(6)

        cat_badge = StatusBadge.from_category(device.device_category)
        meta_layout.addWidget(cat_badge)

        if device.manufacturer and device.manufacturer != "Unknown":
            v_badge = StatusBadge(device.manufacturer[:20], "default")
            meta_layout.addWidget(v_badge)

        if device.is_android:
            and_badge = StatusBadge("Android", "android")
            meta_layout.addWidget(and_badge)

        meta_layout.addStretch()

        # Sources indicator
        sources_text = ", ".join(sorted(device.discovery_sources)) or "Direct"
        src_label = QLabel(f"via {sources_text}")
        src_label.setStyleSheet("font-size: 10px; color: #64748b;")
        meta_layout.addWidget(src_label)

        layout.addLayout(meta_layout)

        # Actions Row
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(6)

        self.details_btn = QPushButton("Details")
        self.details_btn.setStyleSheet("""
            QPushButton {
                background-color: #334155;
                color: #e2e8f0;
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: 500;
            }
            QPushButton:hover { background-color: #475569; }
        """)
        self.details_btn.clicked.connect(lambda: self.details_clicked.emit(self.device.device_id))
        actions_layout.addWidget(self.details_btn)

        actions_layout.addStretch()

        # Android specific actions
        if device.is_android:
            if device.is_mirror_eligible:
                self.mirror_btn = QPushButton("Mirror Screen")
                self.mirror_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #0284c7;
                        color: #ffffff;
                        border: none;
                        border-radius: 6px;
                        padding: 5px 14px;
                        font-weight: 600;
                    }
                    QPushButton:hover { background-color: #0369a1; }
                """)
                self.mirror_btn.clicked.connect(lambda: self.mirror_clicked.emit(self.device.device_id))
                actions_layout.addWidget(self.mirror_btn)
            elif device.android_connection_status == ConnectionStatus.CONNECTED:
                self.mirror_btn = QPushButton("Start Mirror")
                self.mirror_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #0284c7;
                        color: #ffffff;
                        border: none;
                        border-radius: 6px;
                        padding: 5px 14px;
                        font-weight: 600;
                    }
                    QPushButton:hover { background-color: #0369a1; }
                """)
                self.mirror_btn.clicked.connect(lambda: self.mirror_clicked.emit(self.device.device_id))
                actions_layout.addWidget(self.mirror_btn)
            else:
                self.connect_btn = QPushButton("Connect")
                self.connect_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #16a34a;
                        color: #ffffff;
                        border: none;
                        border-radius: 6px;
                        padding: 5px 12px;
                        font-weight: 600;
                    }
                    QPushButton:hover { background-color: #15803d; }
                """)
                self.connect_btn.clicked.connect(lambda: self.connect_clicked.emit(self.device.device_id))
                actions_layout.addWidget(self.connect_btn)

                self.pair_btn = QPushButton("Pair")
                self.pair_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #475569;
                        color: #ffffff;
                        border: none;
                        border-radius: 6px;
                        padding: 5px 10px;
                        font-weight: 500;
                    }
                    QPushButton:hover { background-color: #64748b; }
                """)
                self.pair_btn.clicked.connect(lambda: self.pair_clicked.emit(self.device.device_id))
                actions_layout.addWidget(self.pair_btn)

        layout.addLayout(actions_layout)
