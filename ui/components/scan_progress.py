"""Network scan progress widget with phase indicator and cancel button."""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QProgressBar, QPushButton
from PySide6.QtCore import Signal, Qt


class ScanProgressWidget(QWidget):
    """Displays scan progress bar, status message, and cancel control."""

    cancel_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        header_layout = QHBoxLayout()
        self.phase_label = QLabel("Ready to scan")
        self.phase_label.setStyleSheet("color: #94a3b8; font-weight: 500;")
        header_layout.addWidget(self.phase_label)

        header_layout.addStretch()

        self.device_counter_label = QLabel("0 devices found")
        self.device_counter_label.setStyleSheet("color: #38bdf8; font-weight: 600;")
        header_layout.addWidget(self.device_counter_label)

        self.cancel_button = QPushButton("Stop")
        self.cancel_button.setProperty("class", "dangerButton")
        self.cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #dc2626;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #b91c1c; }
        """)
        self.cancel_button.clicked.connect(self.cancel_requested.emit)
        self.cancel_button.setVisible(False)
        header_layout.addWidget(self.cancel_button)

        layout.addLayout(header_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

    def set_progress(self, percent: int, message: str, devices_count: int, is_running: bool):
        self.progress_bar.setValue(percent)
        self.phase_label.setText(message)
        self.device_counter_label.setText(f"{devices_count} devices found")
        self.cancel_button.setVisible(is_running)

    def reset(self):
        self.progress_bar.setValue(0)
        self.phase_label.setText("Ready to scan")
        self.cancel_button.setVisible(False)
