"""Pairing dialog for Android Wireless Debugging."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QProgressBar, QMessageBox
)
from PySide6.QtCore import Qt
from core.device_model import NetworkDevice
from services.pairing_service import PairingService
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
        self.setFixedWidth(460)
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(24, 24, 24, 24)

        # Title & instructions
        title = QLabel(f"Pair with {device.display_name}")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(title)

        steps = QLabel(
            "1. On your Android phone, open <b>Settings → Developer options</b>.<br>"
            "2. Enable <b>Wireless debugging</b>.<br>"
            "3. Tap <b>Pair device with pairing code</b>.<br>"
            "4. Enter the displayed <b>Port</b> and <b>6-digit code</b> below."
        )
        steps.setStyleSheet("color: #cbd5e1; line-height: 140%; font-size: 12px;")
        steps.setWordWrap(True)
        layout.addWidget(steps)

        # IP Display
        ip_row = QHBoxLayout()
        ip_lbl = QLabel("Device IP:")
        ip_lbl.setStyleSheet("color: #94a3b8; font-weight: 500;")
        ip_val = QLabel(device.ip_address)
        ip_val.setStyleSheet("color: #f8fafc; font-weight: bold;")
        ip_row.addWidget(ip_lbl)
        ip_row.addWidget(ip_val)
        ip_row.addStretch()
        layout.addLayout(ip_row)

        # Port Field
        port_row = QHBoxLayout()
        port_lbl = QLabel("Pairing Port:")
        port_lbl.setStyleSheet("color: #94a3b8; font-weight: 500;")
        self.port_input = QLineEdit()
        self.port_input.setPlaceholderText("e.g. 37000-45000")
        if device.adb_pairing_port:
            self.port_input.setText(str(device.adb_pairing_port))
        port_row.addWidget(port_lbl)
        port_row.addWidget(self.port_input)
        layout.addLayout(port_row)

        # Pairing Code Field
        code_row = QHBoxLayout()
        code_lbl = QLabel("Pairing Code:")
        code_lbl.setStyleSheet("color: #94a3b8; font-weight: 500;")
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("6-digit code")
        self.code_input.setMaxLength(6)
        code_row.addWidget(code_lbl)
        code_row.addWidget(self.code_input)
        layout.addLayout(code_row)

        # Progress / Status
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
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)

        self.pair_btn = QPushButton("Pair Device")
        self.pair_btn.setProperty("class", "primaryButton")
        self.pair_btn.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 8px;
                padding: 8px 20px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #0369a1; }
        """)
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
