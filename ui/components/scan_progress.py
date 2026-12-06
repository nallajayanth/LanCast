"""Network scan progress strip with phase indicator, device counter, and stop button."""

from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel, QProgressBar, QPushButton
from PySide6.QtCore import Signal, Qt


class ScanProgressWidget(QFrame):
    """Elevated status strip displaying live scan progress and cancellation control."""

    cancel_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("scanProgressCard")
        self.setStyleSheet("""
            QFrame#scanProgressCard {
                background-color: #111a2e;
                border: 1px solid #1e293b;
                border-radius: 12px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        self.dot_label = QLabel("●")
        self.dot_label.setStyleSheet("color: #64748b; font-size: 11px;")
        header_layout.addWidget(self.dot_label)

        self.phase_label = QLabel("Ready to scan your local Wi-Fi network")
        self.phase_label.setStyleSheet("color: #cbd5e1; font-weight: 500; font-size: 13px;")
        header_layout.addWidget(self.phase_label)

        header_layout.addStretch()

        self.device_counter_label = QLabel("0 devices")
        self.device_counter_label.setStyleSheet("""
            background-color: rgba(56, 189, 248, 0.12);
            color: #38bdf8;
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 10px;
            padding: 2px 10px;
            font-size: 11px;
            font-weight: 600;
        """)
        header_layout.addWidget(self.device_counter_label)

        self.cancel_button = QPushButton("Stop Scan")
        self.cancel_button.setProperty("class", "dangerButton")
        self.cancel_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(220, 38, 38, 0.16);
                color: #f87171;
                border: 1px solid rgba(239, 68, 68, 0.40);
                border-radius: 7px;
                padding: 4px 12px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #dc2626;
                color: #ffffff;
            }
        """)
        self.cancel_button.clicked.connect(self.cancel_requested.emit)
        self.cancel_button.setVisible(False)
        header_layout.addWidget(self.cancel_button)

        layout.addLayout(header_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)
        layout.addWidget(self.progress_bar)

    def set_progress(self, percent: int, message: str, devices_count: int, is_running: bool):
        self.progress_bar.setValue(percent)
        self.phase_label.setText(message)
        noun = "device" if devices_count == 1 else "devices"
        self.device_counter_label.setText(f"{devices_count} {noun}")
        self.cancel_button.setVisible(is_running)

        if is_running:
            self.dot_label.setStyleSheet("color: #38bdf8; font-size: 11px;")
        elif percent >= 100:
            self.dot_label.setStyleSheet("color: #34d399; font-size: 11px;")
        else:
            self.dot_label.setStyleSheet("color: #64748b; font-size: 11px;")

    def update_count(self, devices_count: int):
        noun = "device" if devices_count == 1 else "devices"
        self.device_counter_label.setText(f"{devices_count} {noun}")

    def reset(self):
        self.progress_bar.setValue(0)
        self.phase_label.setText("Ready to scan your local Wi-Fi network")
        self.dot_label.setStyleSheet("color: #64748b; font-size: 11px;")
        self.cancel_button.setVisible(False)
