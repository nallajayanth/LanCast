"""Pairing dialog for Android Wireless Debugging."""

from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QProgressBar, QMessageBox, QFrame
)
from PySide6.QtCore import Qt
from core.device_model import NetworkDevice
from services.pairing_service import PairingService
from ui.components.icons import render_svg_pixmap
from workers.connection_worker import PairingWorker
from utils.logger import get_logger

logger = get_logger("PairingDialog")


class PairingDialog(QDialog):
    """Dialog to guide user through Android 11+ wireless pairing."""

    def __init__(self, device: NetworkDevice, pairing_service: PairingService, parent=None):
        super().__init__(parent)
        self.device = device
        self.pairing_service = pairing_service
        self.worker: Optional[PairingWorker] = None

        self.setWindowTitle("Pair Android Device Wirelessly")
        self.setFixedWidth(480)
        self.setStyleSheet("QDialog { background-color: #090d16; color: #f1f5f9; }")

        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        # Header
        header = QHBoxLayout()
        header.setSpacing(12)
        icon_lbl = QLabel()
        icon_lbl.setFixedSize(40, 40)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setPixmap(render_svg_pixmap("android", "#4ade80", 22))
        icon_lbl.setStyleSheet("""
            QLabel {
                background-color: rgba(34, 197, 94, 0.14);
                border: 1px solid rgba(34, 197, 94, 0.30);
                border-radius: 10px;
            }
        """)
        header.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel(f"Pair with {device.display_name}")
        title.setStyleSheet("font-size: 17px; font-weight: 700; color: #f8fafc;")
        title_col.addWidget(title)

        ip_sub = QLabel(f"Target IP: {device.ip_address}")
        ip_sub.setStyleSheet("font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 11px; color: #38bdf8;")
        title_col.addWidget(ip_sub)
        header.addLayout(title_col, 1)
        layout.addLayout(header)

        # Instructions Card
        guide_card = QFrame()
        guide_card.setObjectName("pairingGuideCard")
        guide_card.setStyleSheet("""
            QFrame#pairingGuideCard {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 10px;
            }
        """)
        gl = QVBoxLayout(guide_card)
        gl.setContentsMargins(14, 12, 14, 12)
        steps = QLabel(
            "<div style='color:#cbd5e1; line-height:155%; font-size:12px;'>"
            "<b>1.</b> On your phone, open <b>Settings → Developer options</b>.<br>"
            "<b>2.</b> Enable <b>Wireless debugging</b> and tap <b>Pair device with pairing code</b>.<br>"
            "<b>3.</b> Enter the displayed <b>Port</b> and <b>6-digit Wi-Fi pairing code</b> below."
            "</div>"
        )
        steps.setTextFormat(Qt.RichText)
        steps.setWordWrap(True)
        gl.addWidget(steps)
        layout.addWidget(guide_card)

        # Form Fields
        port_row = QHBoxLayout()
        port_lbl = QLabel("Pairing Port")
        port_lbl.setStyleSheet("color: #cbd5e1; font-weight: 600; min-width: 110px;")
        self.port_input = QLineEdit()
        self.port_input.setPlaceholderText("e.g. 37123")
        if device.adb_pairing_port:
            self.port_input.setText(str(device.adb_pairing_port))
        port_row.addWidget(port_lbl)
        port_row.addWidget(self.port_input, 1)
        layout.addLayout(port_row)

        code_row = QHBoxLayout()
        code_lbl = QLabel("Pairing Code")
        code_lbl.setStyleSheet("color: #cbd5e1; font-weight: 600; min-width: 110px;")
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("6-digit code")
        self.code_input.setMaxLength(6)
        code_row.addWidget(code_lbl)
        code_row.addWidget(self.code_input, 1)
        layout.addLayout(code_row)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #38bdf8; font-size: 12px;")
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)

        self.spinner = QProgressBar()
        self.spinner.setRange(0, 0)
        self.spinner.setVisible(False)
        layout.addWidget(self.spinner)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setProperty("class", "secondaryButton")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)

        self.pair_btn = QPushButton("Pair Device")
        self.pair_btn.setProperty("class", "primaryButton")
        self.pair_btn.setCursor(Qt.PointingHandCursor)
        self.pair_btn.clicked.connect(self.start_pairing)
        btn_layout.addWidget(self.pair_btn)

        layout.addLayout(btn_layout)

    def start_pairing(self):
        port_str = self.port_input.text().strip()
        code = self.code_input.text().strip()

        if not port_str.isdigit():
            QMessageBox.warning(self, "Invalid Port", "Please enter a valid numeric pairing port.")
            return

        port = int(port_str)
        if port <= 0 or port > 65535:
            QMessageBox.warning(self, "Invalid Port", "Port must be between 1 and 65535.")
            return

        if len(code) != 6 or not code.isdigit():
            QMessageBox.warning(self, "Invalid Code", "Please enter the 6-digit pairing code shown on your phone.")
            return

        self.pair_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.spinner.setVisible(True)
        self.status_label.setText("Pairing in progress... Please wait.")
        self.status_label.setVisible(True)

        self.worker = PairingWorker(self.pairing_service, self.device, port, code, self)
        self.worker.finished_signal.connect(self.on_pairing_completed)
        self.worker.start()

    def on_pairing_completed(self, success: bool, message: str):
        self.spinner.setVisible(False)
        self.pair_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)

        if success:
            QMessageBox.information(self, "Pairing Successful", f"Device paired successfully!\n\n{message}")
            self.accept()
        else:
            self.status_label.setText(f"Failed: {message}")
            QMessageBox.critical(self, "Pairing Failed", f"Pairing failed:\n\n{message}\n\nPlease check code and port.")
