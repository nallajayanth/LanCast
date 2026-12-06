"""Interactive modern device card widget for desktop dashboard and network views."""

from PySide6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy
)
from PySide6.QtCore import Signal, Qt
from core.device_model import NetworkDevice, DeviceCategory, ConnectionStatus
from ui.components.status_badge import StatusBadge
from ui.components.icons import render_svg_pixmap


class DeviceCard(QFrame):
    """Polished card widget representing an individual discovered network device."""

    details_clicked = Signal(str)  # device_id
    pair_clicked = Signal(str)     # device_id
    connect_clicked = Signal(str)  # device_id
    mirror_clicked = Signal(str)   # device_id

    CATEGORY_STYLE = {
        DeviceCategory.MOBILE: ("mobile", "#38bdf8", "rgba(56, 189, 248, 0.14)", "rgba(56, 189, 248, 0.28)"),
        DeviceCategory.COMPUTER: ("computer", "#818cf8", "rgba(129, 140, 248, 0.14)", "rgba(129, 140, 248, 0.28)"),
        DeviceCategory.SMART_TV: ("tv", "#a78bfa", "rgba(167, 139, 250, 0.14)", "rgba(167, 139, 250, 0.28)"),
        DeviceCategory.PRINTER: ("printer", "#94a3b8", "rgba(148, 163, 184, 0.14)", "rgba(148, 163, 184, 0.28)"),
        DeviceCategory.IOT: ("iot", "#fbbf24", "rgba(251, 191, 36, 0.14)", "rgba(251, 191, 36, 0.28)"),
        DeviceCategory.NETWORK_DEVICE: ("router", "#2dd4bf", "rgba(45, 212, 191, 0.14)", "rgba(45, 212, 191, 0.28)"),
        DeviceCategory.UNKNOWN: ("unknown", "#94a3b8", "rgba(148, 163, 184, 0.12)", "rgba(148, 163, 184, 0.22)"),
    }

    def __init__(self, device: NetworkDevice, parent=None):
        super().__init__(parent)
        self.device = device
        self.setObjectName("deviceCard")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # Header: Tinted Icon Box + Name / Monospace IP+MAC + Online Pill
        header = QHBoxLayout()
        header.setSpacing(12)

        icon_key, icon_color, icon_bg, icon_border = self.CATEGORY_STYLE.get(
            device.device_category, self.CATEGORY_STYLE[DeviceCategory.UNKNOWN]
        )
        icon_box = QLabel()
        icon_box.setFixedSize(42, 42)
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setPixmap(render_svg_pixmap(icon_key, color=icon_color, size=22))
        icon_box.setStyleSheet(f"""
            QLabel {{
                background-color: {icon_bg};
                border: 1px solid {icon_border};
                border-radius: 11px;
            }}
        """)
        header.addWidget(icon_box)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.name_label = QLabel(device.display_name)
        self.name_label.setStyleSheet("font-size: 14px; font-weight: 700; color: #f8fafc;")
        self.name_label.setToolTip(device.display_name)
        title_box.addWidget(self.name_label)

        sub_info = f"{device.ip_address}" + (f"  •  {device.mac_address}" if device.mac_address else "")
        self.sub_label = QLabel(sub_info)
        self.sub_label.setStyleSheet(
            "font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11px; color: #94a3b8;"
        )
        title_box.addWidget(self.sub_label)
        header.addLayout(title_box, 1)

        self.status_badge = StatusBadge.from_online_status(device.online_status)
        header.addWidget(self.status_badge, 0, Qt.AlignTop)
        layout.addLayout(header)

        # Metadata Tags Row
        meta_layout = QHBoxLayout()
        meta_layout.setSpacing(6)

        cat_badge = StatusBadge.from_category(device.device_category)
        meta_layout.addWidget(cat_badge)

        if device.manufacturer and device.manufacturer != "Unknown":
            is_priv = "Randomized" in device.manufacturer
            badge_kind = "warning" if is_priv else "default"
            label_txt = "Private MAC" if is_priv else device.manufacturer[:22]
            v_badge = StatusBadge(label_txt, badge_kind)
            v_badge.setToolTip(device.manufacturer)
            meta_layout.addWidget(v_badge)

        if device.is_android:
            and_badge = StatusBadge("Android", "android")
            meta_layout.addWidget(and_badge)

        meta_layout.addStretch()

        sources_text = " · ".join(sorted(device.discovery_sources)) or "Direct"
        src_label = QLabel(sources_text)
        src_label.setStyleSheet("font-size: 10px; color: #64748b; font-weight: 500;")
        meta_layout.addWidget(src_label)

        layout.addLayout(meta_layout)

        # Divider
        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setFixedHeight(1)
        divider.setStyleSheet("background-color: #1b253b; border: none;")
        layout.addWidget(divider)

        # Actions Row
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(8)

        self.details_btn = QPushButton("Inspect Details")
        self.details_btn.setProperty("class", "secondaryButton")
        self.details_btn.setCursor(Qt.PointingHandCursor)
        self.details_btn.clicked.connect(lambda: self.details_clicked.emit(self.device.device_id))
        actions_layout.addWidget(self.details_btn)

        actions_layout.addStretch()

        if device.is_android:
            if device.is_mirror_eligible or device.android_connection_status == ConnectionStatus.CONNECTED:
                self.mirror_btn = QPushButton("Cast Screen")
                self.mirror_btn.setProperty("class", "primaryButton")
                self.mirror_btn.setCursor(Qt.PointingHandCursor)
                self.mirror_btn.clicked.connect(lambda: self.mirror_clicked.emit(self.device.device_id))
                actions_layout.addWidget(self.mirror_btn)
            else:
                self.pair_btn = QPushButton("Pair")
                self.pair_btn.setProperty("class", "secondaryButton")
                self.pair_btn.setCursor(Qt.PointingHandCursor)
                self.pair_btn.clicked.connect(lambda: self.pair_clicked.emit(self.device.device_id))
                actions_layout.addWidget(self.pair_btn)

                self.connect_btn = QPushButton("Connect")
                self.connect_btn.setProperty("class", "successButton")
                self.connect_btn.setCursor(Qt.PointingHandCursor)
                self.connect_btn.clicked.connect(lambda: self.connect_clicked.emit(self.device.device_id))
                actions_layout.addWidget(self.connect_btn)

        layout.addLayout(actions_layout)
