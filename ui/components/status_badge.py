"""Status and category visual pill badges."""

from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Qt
from core.device_model import OnlineStatus, DeviceCategory, ConnectionStatus


class StatusBadge(QLabel):
    """Crisp translucent pill badge showing device state, category, or vendor."""

    PALETTE = {
        "online": ("rgba(16, 185, 129, 0.14)", "#34d399", "rgba(16, 185, 129, 0.35)"),
        "offline": ("rgba(244, 63, 94, 0.14)", "#fb7185", "rgba(244, 63, 94, 0.35)"),
        "unknown": ("rgba(100, 116, 139, 0.16)", "#94a3b8", "rgba(100, 116, 139, 0.32)"),
        "info": ("rgba(56, 189, 248, 0.12)", "#38bdf8", "rgba(56, 189, 248, 0.30)"),
        "success": ("rgba(16, 185, 129, 0.14)", "#34d399", "rgba(16, 185, 129, 0.35)"),
        "warning": ("rgba(245, 158, 11, 0.14)", "#fbbf24", "rgba(245, 158, 11, 0.35)"),
        "android": ("rgba(34, 197, 94, 0.14)", "#4ade80", "rgba(34, 197, 94, 0.35)"),
        "purple": ("rgba(139, 92, 246, 0.14)", "#a78bfa", "rgba(139, 92, 246, 0.35)"),
        "default": ("rgba(30, 41, 59, 0.75)", "#cbd5e1", "rgba(71, 85, 105, 0.45)"),
    }

    def __init__(self, text: str, badge_type: str = "default", parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setBadgeType(badge_type)

    def setBadgeType(self, badge_type: str):
        bg, fg, border = self.PALETTE.get(badge_type, self.PALETTE["default"])
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg};
                color: {fg};
                border: 1px solid {border};
                border-radius: 10px;
                padding: 2px 9px;
                font-size: 11px;
                font-weight: 600;
            }}
        """)

    @classmethod
    def from_online_status(cls, status: OnlineStatus) -> "StatusBadge":
        if status == OnlineStatus.ONLINE:
            return cls("● Online", "online")
        if status == OnlineStatus.OFFLINE:
            return cls("○ Offline", "offline")
        return cls("◌ Cached", "unknown")

    @classmethod
    def from_category(cls, category: DeviceCategory) -> "StatusBadge":
        if category == DeviceCategory.SMART_TV:
            return cls(category.value, "purple")
        if category == DeviceCategory.NETWORK_DEVICE:
            return cls(category.value, "info")
        if category == DeviceCategory.MOBILE:
            return cls(category.value, "info")
        return cls(category.value, "default")

    @classmethod
    def from_connection_status(cls, status: ConnectionStatus) -> "StatusBadge":
        if status == ConnectionStatus.CONNECTED:
            return cls("● ADB Connected", "android")
        if status == ConnectionStatus.CONNECTING:
            return cls("◌ Connecting...", "warning")
        if status == ConnectionStatus.CONNECTION_FAILED:
            return cls("✕ Connect Failed", "offline")
        return cls("Disconnected", "default")
