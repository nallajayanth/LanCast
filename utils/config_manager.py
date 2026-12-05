"""Configuration persistence manager using JSON."""

import json
import os
from pathlib import Path
from typing import Optional

from app.config import AppConfig
from utils.logger import get_logger

logger = get_logger("ConfigManager")


class ConfigManager:
    """Handles loading and saving configuration to JSON disk file."""

    CONFIG_FILE_NAME = "config.json"

    def __init__(self, config_path: Optional[Path] = None):
        if config_path:
            self.config_path = config_path
        else:
            self.config_path = self._default_config_path()
        self._config: AppConfig = self.load()

    @property
    def config(self) -> AppConfig:
        return self._config

    @staticmethod
    def _default_config_path() -> Path:
        """Find default configuration location."""
        # Check workspace root first
        local_path = Path(__file__).resolve().parent.parent / ConfigManager.CONFIG_FILE_NAME
        # If writable or already exists locally:
        try:
            local_path.parent.mkdir(parents=True, exist_ok=True)
            return local_path
        except (PermissionError, OSError):
            app_data = os.getenv("LOCALAPPDATA") or os.path.expanduser("~")
            base = Path(app_data) / "WiFiScreenCast"
            base.mkdir(parents=True, exist_ok=True)
            return base / ConfigManager.CONFIG_FILE_NAME

    def load(self) -> AppConfig:
        """Load configuration from disk or create default."""
        if not self.config_path.exists():
            logger.info(f"Config file not found at {self.config_path}, using defaults.")
            self._config = AppConfig()
            self.save(self._config)
            return self._config

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self._config = AppConfig.from_dict(data)
                logger.debug(f"Loaded config from {self.config_path}")
                return self._config
        except Exception as e:
            logger.error(f"Failed to read config from {self.config_path}: {e}. Resetting to defaults.")
            self._config = AppConfig()
            return self._config

    def save(self, config: Optional[AppConfig] = None) -> bool:
        """Save configuration to disk."""
        if config is not None:
            self._config = config
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config.to_dict(), f, indent=4)
            logger.debug(f"Saved config to {self.config_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to save config to {self.config_path}: {e}")
            return False
