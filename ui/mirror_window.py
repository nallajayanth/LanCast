"""Active screen mirroring sessions manager page with controls and shortcuts."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QScrollArea, QGridLayout
)
from PySide6.QtCore import Signal, Qt
from services.mirror_service import MirrorService, MirrorSession
from ui.components.icons import render_svg_pixmap
from ui.components.status_badge import StatusBadge


class SessionCard(QFrame):
    """Card representing an active scrcpy mirroring session."""

    stop_clicked = Signal(str)

    def __init__(self, session: MirrorSession, parent=None):
        super().__init__(parent)
        self.session = session
        self.setObjectName("sessionCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(12)

        icon_box = QLabel()
        icon_box.setFixedSize(44, 44)
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setPixmap(render_svg_pixmap("mirror", "#a78bfa", 22))
        icon_box.setStyleSheet("""
            QLabel {
                background-color: rgba(139, 92, 246, 0.14);
                border: 1px solid rgba(139, 92, 246, 0.30);
                border-radius: 12px;
            }
        """)
        header.addWidget(icon_box)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        name_lbl = QLabel(session.device_name)
        name_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #f8fafc;")
        title_box.addWidget(name_lbl)

        sub_lbl = QLabel(f"Serial: {session.serial}  •  PID: {session.process.pid}")
        sub_lbl.setStyleSheet(
            "font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11px; color: #94a3b8;"
        )
        title_box.addWidget(sub_lbl)
        header.addLayout(title_box, 1)

        header.addWidget(StatusBadge("● Streaming Live", "online"))

        stop_btn = QPushButton("Stop Session")
        stop_btn.setProperty("class", "dangerButton")
        stop_btn.setCursor(Qt.PointingHandCursor)
        stop_btn.clicked.connect(lambda: self.stop_clicked.emit(session.session_id))
        header.addWidget(stop_btn)

        layout.addLayout(header)

        # Stream specs pills
        cfg = session.config
        specs_row = QHBoxLayout()
        specs_row.setSpacing(8)
        specs_row.addWidget(StatusBadge(f"Bitrate: {cfg.scrcpy_bitrate}", "info"))
        specs_row.addWidget(StatusBadge(f"Max FPS: {cfg.scrcpy_max_fps}", "info"))
        specs_row.addWidget(StatusBadge(f"Max Size: {cfg.scrcpy_max_size or 'Native'}", "default"))
        specs_row.addWidget(StatusBadge(f"Stay Awake: {'On' if cfg.scrcpy_stay_awake else 'Off'}", "default"))
        specs_row.addStretch()
        layout.addLayout(specs_row)


class ActiveMirroringPage(QWidget):
    """View managing currently active mirroring sessions."""

    stop_mirroring_requested = Signal(str)

    SHORTCUTS = [
        ("Left-Click & Drag", "Touch, swipe & scroll"),
        ("Right-Click", "Android Back (or wake screen)"),
        ("Middle-Click", "Android Home button"),
        ("Ctrl + F / Alt + F", "Toggle fullscreen window"),
        ("Ctrl + S", "Recent Apps / App Switcher"),
        ("Ctrl + P", "Power button toggle"),
    ]

    def __init__(self, mirror_service: MirrorService, parent=None):
        super().__init__(parent)
        self.mirror_service = mirror_service

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # Header
        header = QVBoxLayout()
        header.setSpacing(3)
        title = QLabel("Mirroring Sessions")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #f8fafc;")
        header.addWidget(title)

        subtitle = QLabel("Manage active wireless scrcpy windows and interactive mouse/keyboard shortcuts")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        header.addWidget(subtitle)
        layout.addLayout(header)

        # Shortcuts Keycap Cheat-Sheet Card
        help_card = QFrame()
        help_card.setObjectName("shortcutsCard")
        help_card.setStyleSheet("""
            QFrame#shortcutsCard {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 14px;
            }
        """)
        h_layout = QVBoxLayout(help_card)
        h_layout.setContentsMargins(18, 14, 18, 16)
        h_layout.setSpacing(12)

        h_title = QLabel("Mouse & Keyboard Controls")
        h_title.setStyleSheet("font-weight: 700; color: #38bdf8; font-size: 14px;")
        h_layout.addWidget(h_title)

        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(8)
        for idx, (key_txt, desc_txt) in enumerate(self.SHORTCUTS):
            row_w = QWidget()
            row_w.setStyleSheet("background-color: transparent;")
            rl = QHBoxLayout(row_w)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(10)

            key_pill = QLabel(key_txt)
            key_pill.setStyleSheet("""
                background-color: #0b1222;
                color: #e2e8f0;
                border: 1px solid #26354d;
                border-radius: 6px;
                padding: 3px 9px;
                font-family: 'Cascadia Code', 'Consolas', monospace;
                font-size: 11px;
                font-weight: 600;
            """)
            rl.addWidget(key_pill)

            desc_lbl = QLabel(desc_txt)
            desc_lbl.setStyleSheet("color: #94a3b8; font-size: 12px;")
            rl.addWidget(desc_lbl, 1)

            grid.addWidget(row_w, idx // 2, idx % 2)
        h_layout.addLayout(grid)
        layout.addWidget(help_card)

        # Sessions List Container
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.sessions_container = QWidget()
        self.sessions_container.setObjectName("transparentContainer")
        self.sessions_layout = QVBoxLayout(self.sessions_container)
        self.sessions_layout.setSpacing(12)
        self.sessions_layout.setContentsMargins(0, 0, 6, 0)
        self.sessions_layout.setAlignment(Qt.AlignTop)
        self.scroll_area.setWidget(self.sessions_container)
        layout.addWidget(self.scroll_area, 1)

    def refresh_sessions(self):
        while self.sessions_layout.count():
            item = self.sessions_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        sessions = self.mirror_service.get_active_sessions()
        if not sessions:
            empty_card = QFrame()
            empty_card.setObjectName("mirrorEmptyCard")
            empty_card.setStyleSheet("""
                QFrame#mirrorEmptyCard {
                    background-color: #111a2e;
                    border: 1px dashed #26354d;
                    border-radius: 16px;
                }
            """)
            ev = QVBoxLayout(empty_card)
            ev.setContentsMargins(32, 40, 32, 40)
            ev.setSpacing(10)

            icon_lbl = QLabel()
            icon_lbl.setFixedSize(52, 52)
            icon_lbl.setAlignment(Qt.AlignCenter)
            icon_lbl.setPixmap(render_svg_pixmap("mirror", "#a78bfa", 26))
            icon_lbl.setStyleSheet("""
                QLabel {
                    background-color: rgba(139, 92, 246, 0.12);
                    border: 1px solid rgba(139, 92, 246, 0.25);
                    border-radius: 26px;
                }
            """)
            ev.addWidget(icon_lbl, 0, Qt.AlignCenter)

            headline = QLabel("No active screen mirroring sessions")
            headline.setStyleSheet("font-size: 15px; font-weight: 700; color: #f8fafc;")
            headline.setAlignment(Qt.AlignCenter)
            ev.addWidget(headline)

            sub = QLabel("Connect an Android device on the Android Devices tab and click Cast Screen.")
            sub.setStyleSheet("color: #94a3b8; font-size: 13px;")
            sub.setAlignment(Qt.AlignCenter)
            ev.addWidget(sub)

            self.sessions_layout.addWidget(empty_card)
            return

        for sess in sessions:
            card = SessionCard(sess)
            card.stop_clicked.connect(self.stop_mirroring_requested.emit)
            self.sessions_layout.addWidget(card)
