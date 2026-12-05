"""About WiFi Screen Cast information page."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt


class AboutPage(QWidget):
    """Application metadata, licenses, and documentation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)

        # Main Info Frame
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 24px;
            }
        """)
        f_layout = QVBoxLayout(frame)
        f_layout.setSpacing(12)

        icon = QLabel("📡")
        icon.setStyleSheet("font-size: 36px;")
        f_layout.addWidget(icon)

        title = QLabel("LanCast")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #38bdf8;")
        f_layout.addWidget(title)

        version = QLabel("Version 1.0.0 (Production Windows Release)")
        version.setStyleSheet("color: #94a3b8; font-size: 13px; font-weight: 500;")
        f_layout.addWidget(version)

        desc = QLabel(
            "LanCast (WiFi Screen Cast) is a professional Windows desktop application engineered for seamless "
            "local Wi-Fi device discovery and high-performance wireless Android screen mirroring with full "
            "mouse, touch, and keyboard control."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #cbd5e1; font-size: 13px; line-height: 150%;")
        f_layout.addWidget(desc)

        # Tech stack
        tech = QLabel(
            "<b>Core Architecture & Technologies:</b><br>"
            "• <b>Desktop UI:</b> PySide6 (Qt for Python 6)<br>"
            "• <b>L2 ARP Discovery:</b> Scapy Packet Engine<br>"
            "• <b>mDNS Discovery:</b> Zeroconf Service Discovery (_adb, _googlecast, _airplay, _ipp)<br>"
            "• <b>Neighbor Discovery:</b> Windows Get-NetNeighbor & OS ARP subsystem<br>"
            "• <b>Android Communication:</b> Official Android Debug Bridge (ADB)<br>"
            "• <b>Screen Mirroring Engine:</b> Genymobile scrcpy"
        )
        tech.setTextFormat(Qt.RichText)
        tech.setWordWrap(True)
        tech.setStyleSheet("color: #94a3b8; font-size: 12px; line-height: 140%; margin-top: 10px;")
        f_layout.addWidget(tech)

        layout.addWidget(frame)
        layout.addStretch()
