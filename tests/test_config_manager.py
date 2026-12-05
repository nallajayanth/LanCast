"""Tests for configuration persistence and schema loading."""

import json
from pathlib import Path
from app.config import AppConfig
from utils.config_manager import ConfigManager


def test_config_defaults(tmp_path: Path):
    cfg_file = tmp_path / "test_config.json"
    mgr = ConfigManager(cfg_file)
    cfg = mgr.config

    assert cfg.scan_timeout_sec == 8
    assert cfg.arp_discovery_enabled is True
    assert cfg.scrcpy_bitrate == "8M"
    assert cfg.theme == "dark"


def test_config_save_and_load(tmp_path: Path):
    cfg_file = tmp_path / "test_config.json"
    mgr = ConfigManager(cfg_file)

    cfg = mgr.config
    cfg.scrcpy_bitrate = "16M"
    cfg.scan_timeout_sec = 15
    cfg.selected_interface = "Wi-Fi"

    assert mgr.save(cfg) is True

    # Reload from file
    mgr2 = ConfigManager(cfg_file)
    assert mgr2.config.scrcpy_bitrate == "16M"
    assert mgr2.config.scan_timeout_sec == 15
    assert mgr2.config.selected_interface == "Wi-Fi"
