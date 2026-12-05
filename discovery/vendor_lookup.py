"""OUI Vendor lookup service using local JSON database."""

import json
from pathlib import Path
from typing import Dict, Optional
from utils.logger import get_logger
from utils.network_utils import normalize_mac, is_randomized_mac
from utils.path_utils import get_resource_path

logger = get_logger("VendorLookup")


class VendorLookup:
    """Resolves MAC OUI prefixes to manufacturer names offline."""

    _instance: Optional["VendorLookup"] = None

    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            db_path = get_resource_path("data/oui_database/ouis.json")
        self.db_path = db_path
        self._oui_table: Dict[str, str] = {}
        self._load()

    @classmethod
    def get_instance(cls) -> "VendorLookup":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load(self) -> None:
        if not self.db_path.exists():
            logger.warning(f"OUI database not found at {self.db_path}")
            return
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
                # Normalize keys to 6 uppercase hex characters
                self._oui_table = {k.replace(":", "").replace("-", "").upper()[:6]: v for k, v in raw.items()}
            logger.debug(f"Loaded {len(self._oui_table)} OUI entries from {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to load OUI database: {e}")

    def lookup(self, mac: Optional[str]) -> Optional[str]:
        """Look up manufacturer name from MAC address, flagging locally-administered randomized MACs."""
        norm = normalize_mac(mac)
        if not norm:
            return None
        prefix = norm.replace(":", "")[:6].upper()
        vendor = self._oui_table.get(prefix)
        if vendor:
            return vendor
        if is_randomized_mac(norm):
            return "Randomized MAC (Privacy)"
        return None
