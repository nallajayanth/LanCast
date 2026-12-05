"""Active screen mirroring sessions manager page with controls and shortcuts."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QScrollArea
)
from PySide6.QtCore import Signal, Qt
from services.mirror_service import MirrorService, MirrorSession


class SessionCard(QFrame):
    """Card representing an active scrcpy mirroring session."""

    stop_clicked = Signal(str)

    def __init__(self, session: MirrorSession, parent=None):
        super().__init__(parent)
        self.session = session
        self.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border: 1px solid #0284c7;
                border-radius: 12px;
                padding: 16px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        header = QHBoxLayout()
        icon = QLabel("📱")
        icon.setStyleSheet("font-size: 24px;")
        header.addWidget(icon)

        title_box = QVBoxLayout()
        name_lbl = QLabel(f"Mirroring: {session.device_name}")
        name_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #38bdf8;")
        title_box.addWidget(name_lbl)

        sub_lbl = QLabel(f"Serial: {session.serial}  |  Process PID: {session.process.pid}")
        sub_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_box.addWidget(sub_lbl)
        header.addLayout(title_box)

        header.addStretch()

        stop_btn = QPushButton("⏹ Stop Session")
        stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc2626;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 7px 16px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #b91c1c; }
        """)
        stop_btn.clicked.connect(lambda: self.stop_clicked.emit(session.session_id))
        header.addWidget(stop_btn)

        layout.addLayout(header)

        # Specs row
        cfg = session.config
        specs_lbl = QLabel(
            f"Bitrate: <b>{cfg.scrcpy_bitrate}</b>  •  "
            f"Max FPS: <b>{cfg.scrcpy_max_fps}</b>  •  "
            f"Max Size: <b>{cfg.scrcpy_max_size}px</b>  •  "
            f"Stay Awake: <b>{'Yes' if cfg.scrcpy_stay_awake else 'No'}</b>"
        )
        specs_lbl.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        layout.addWidget(specs_lbl)


class ActiveMirroringPage(QWidget):
    """View managing currently active mirroring sessions."""

    stop_mirroring_requested = Signal(str)

    def __init__(self, mirror_service: MirrorService, parent=None):
        super().__init__(parent)
        self.mirror_service = mirror_service

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        # Header
        header = QVBoxLayout()
        title = QLabel("Active Screen Mirroring Sessions")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #f8fafc;")
        header.addWidget(title)

        subtitle = QLabel("Manage running scrcpy wireless mirroring windows and keyboard/mouse shortcuts.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header.addWidget(subtitle)
        layout.addLayout(header)

        # Shortcuts reference card
        help_card = QFrame()
        help_card.setStyleSheet("""
            QFrame {
                background-color: #0b1120;
                border: 1px solid #1e293b;
                border-radius: 8px;
                padding: 14px;
            }
        """)
        h_layout = QVBoxLayout(help_card)
        h_title = QLabel("⌨️ Keyboard & Mouse Controls in Mirror Window")
        h_title.setStyleSheet("font-weight: bold; color: #38bdf8; font-size: 13px;")
        h_layout.addWidget(h_title)

        tips = QLabel(
            "• <b>Left-Click & Drag:</b> Touch and swipe<br>"
            "• <b>Right-Click:</b> Android Back button (or turns screen on)<br>"
            "• <b>Middle-Click:</b> Home button<br>"
            "• <b>Ctrl + F / Alt + F:</b> Fullscreen toggle<br>"
            "• <b>Ctrl + S:</b> Recent Apps / App Switcher<br>"
            "• <b>Ctrl + P:</b> Power button<br>"
            "• <b>Direct Keyboard Input:</b> Type text into any focused Android field"
        )
        tips.setStyleSheet("color: #cbd5e1; font-size: 12px; line-height: 140%;")
        tips.setTextFormat(Qt.RichText)
        h_layout.addWidget(tips)
        layout.addWidget(help_card)

        # Sessions list container
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.sessions_container = QWidget()
        self.sessions_layout = QVBoxLayout(self.sessions_container)
        self.sessions_layout.setSpacing(12)
        self.sessions_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_area.setWidget(self.sessions_container)
        layout.addWidget(self.scroll_area, 1)

    def refresh_sessions(self):
        while self.sessions_layout.count():
            item = self.sessions_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        sessions = self.mirror_service.get_active_sessions()
        if not sessions:
            empty = QLabel("No active screen mirroring sessions running.")
            empty.setStyleSheet("color: #64748b; font-size: 14px; padding: 40px;")
            empty.setAlignment(Qt.AlignCenter)
            self.sessions_layout.addWidget(empty)
            return

        for sess in sessions:
            card = SessionCard(sess)
            card.stop_clicked.connect(self.stop_mirroring_requested.emit)
            self.sessions_layout.addWidget(card)
        self.sessions_layout.addStretch()
