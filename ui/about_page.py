"""About LanCast information page."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout
from PySide6.QtCore import Qt
from ui.components.icons import render_svg_pixmap
from ui.components.status_badge import StatusBadge


class AboutPage(QWidget):
    """Application metadata, architecture overview, and component licenses."""

    TECH_STACK = [
        ("Desktop Interface", "PySide6 (Qt for Python 6)"),
        ("Layer 2 ARP Engine", "Scapy + Windows Native SendARP"),
        ("Service & Name Discovery", "Zeroconf mDNS, SSDP/UPnP & NetBIOS"),
        ("Neighbor Cache", "Windows Get-NetNeighbor & ARP Table"),
        ("Android Wireless Bridge", "Official Android Debug Bridge (ADB)"),
        ("Screen Mirroring", "Genymobile scrcpy Engine"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # Header Card
        hero = QFrame()
        hero.setObjectName("aboutHeroCard")
        hero.setStyleSheet("""
            QFrame#aboutHeroCard {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 14px;
            }
        """)
        hl = QVBoxLayout(hero)
        hl.setContentsMargins(24, 22, 24, 22)
        hl.setSpacing(12)

        top = QHBoxLayout()
        top.setSpacing(14)

        logo_box = QLabel()
        logo_box.setFixedSize(52, 52)
        logo_box.setAlignment(Qt.AlignCenter)
        logo_box.setPixmap(render_svg_pixmap("logo", "#38bdf8", 30))
        logo_box.setStyleSheet("""
            QLabel {
                background-color: rgba(56, 189, 248, 0.14);
                border: 1px solid rgba(56, 189, 248, 0.30);
                border-radius: 14px;
            }
        """)
        top.addWidget(logo_box)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        title = QLabel("LanCast")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #f8fafc;")
        title_col.addWidget(title)

        sub = QLabel("Wi-Fi Network Discovery & Wireless Android Screen Mirroring")
        sub.setStyleSheet("color: #94a3b8; font-size: 13px;")
        title_col.addWidget(sub)
        top.addLayout(title_col, 1)

        top.addWidget(StatusBadge("v1.0.0 Windows", "info"))
        hl.addLayout(top)

        desc = QLabel(
            "LanCast is a Windows desktop utility engineered for accurate local Wi-Fi device discovery "
            "and ultra-low-latency wireless Android screen mirroring with full mouse, touch, and keyboard control."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #cbd5e1; font-size: 13px; line-height: 155%;")
        hl.addWidget(desc)
        layout.addWidget(hero)

        # Architecture Grid Card
        arch = QFrame()
        arch.setObjectName("aboutArchCard")
        arch.setStyleSheet("""
            QFrame#aboutArchCard {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 14px;
            }
        """)
        al = QVBoxLayout(arch)
        al.setContentsMargins(24, 20, 24, 20)
        al.setSpacing(14)

        arch_title = QLabel("Core Architecture & Technologies")
        arch_title.setStyleSheet("font-size: 15px; font-weight: 700; color: #38bdf8;")
        al.addWidget(arch_title)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(12)
        for idx, (label, detail) in enumerate(self.TECH_STACK):
            cell = QFrame()
            cell.setObjectName("techCellCard")
            cell.setStyleSheet("""
                QFrame#techCellCard {
                    background-color: #0b1222;
                    border: 1px solid #1b253b;
                    border-radius: 10px;
                }
            """)
            cl = QVBoxLayout(cell)
            cl.setContentsMargins(14, 10, 14, 10)
            cl.setSpacing(2)

            k = QLabel(label)
            k.setStyleSheet("font-size: 11px; font-weight: 600; color: #64748b;")
            cl.addWidget(k)

            v = QLabel(detail)
            v.setStyleSheet("font-size: 13px; font-weight: 600; color: #e2e8f0;")
            cl.addWidget(v)

            grid.addWidget(cell, idx // 2, idx % 2)
        al.addLayout(grid)
        layout.addWidget(arch)

        layout.addStretch()
