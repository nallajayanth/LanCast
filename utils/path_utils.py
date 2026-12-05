"""Resource and runtime path resolution supporting both development and PyInstaller frozen modes."""

import os
import sys
from pathlib import Path


def get_base_dir() -> Path:
    """Return application base directory (bundle directory when frozen, workspace root otherwise)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def get_resource_path(relative_path: str) -> Path:
    """Resolve absolute path to an embedded resource file."""
    return get_base_dir() / relative_path
