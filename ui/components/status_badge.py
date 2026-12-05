"""Status and category visual badges."""

from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Qt
from core.device_model import OnlineStatus, DeviceCategory, ConnectionStatus, PairingStatus


class StatusBadge(QLabel):
    """Pill badge showing device status."""

    def __init__(self, text: str, badge_type: str = "default", parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setBadgeType(badge_type)

    def setBadgeType(self, badge_type: str):
        colors = {
            "online": ("#064e3b", "#34d399", "#059669"),
            "offline": ("#451a1a", "#f87171", "#dc2626"),
            "unknown": ("#334155", "#94a3b8", "#475569"),
            "info": ("#082f49", "#38bdf8", "#0284c7"),
            "success": ("#064e3b", "#34d399", "#10b981"),
            "warning": ("#451a03", "#fbbf24", "#d97706"),
            "android": ("#14532d", "#86efac", "#22c55e"),
            "default": ("#1e293b", "#cbd5e1", "#334155"),
        }
        bg, fg, border = colors.get(badge_type, colors["default"])
        self.setStyleSheet(f"""
            background-color: {bg};
            color: {fg};
            border: 1px solid {border};
            border-radius: 6px;
            padding: 3px 8px;
            font-size: 11px;
            font-weight: 600;
        """)

    @classmethod
    def from_online_status(cls, status: OnlineStatus) -> "StatusBadge":
        if status == OnlineStatus.ONLINE:
            return cls("● Online", "online")
        elif status == OnlineStatus.OFFLINE:
            return cls("○ Offline", "offline")
        return cls("? Unknown", "unknown")

    @classmethod
    def from_category(cls, category: DeviceCategory) -> "StatusBadge":
        return cls(category.value, "info")

    @classmethod
    def from_connection_status(cls, status: ConnectionStatus) -> "StatusBadge":
        if status == ConnectionStatus.CONNECTED:
            return cls("ADB Connected", "android")
        elif status == ConnectionStatus.CONNECTING:
            return cls("Connecting...", "warning")
        elif status == ConnectionStatus.CONNECTION_FAILED:
            return cls("Connect Failed", "offline")
        return cls("Disconnected", "default")
