"""Official Android Debug Bridge (ADB) service integration."""

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from core.exceptions import ADBError, ADBNotFoundError
from utils.logger import get_logger
from utils.path_utils import get_resource_path

logger = get_logger("ADBService")


@dataclass
class ConnectedADBDevice:
    """Represents an active ADB device returned from `adb devices -l`."""
    serial: str
    state: str  # 'device', 'unauthorized', 'offline'
    product: Optional[str] = None
    model: Optional[str] = None
    device_name: Optional[str] = None


@dataclass
class AdbMdnsService:
    """Represents a wireless debugging endpoint from `adb mdns services`."""
    instance_name: str
    service_type: str  # e.g. '_adb-tls-connect._tcp' or '_adb-tls-pairing._tcp'
    ip_address: str
    port: int


class ADBService:
    """Safely wraps Android Debug Bridge executable commands."""

    def __init__(self, adb_path: Optional[str] = None):
        self._custom_path = adb_path
        self._resolved_path: Optional[str] = None

    def find_adb_executable(self) -> Optional[str]:
        """Locate ADB executable on system or configured paths."""
        if self._custom_path and os.path.isfile(self._custom_path):
            return self._custom_path

        # 1. Check workspace/bundle resources directory
        workspace_adb = get_resource_path("resources/adb/adb.exe")
        if workspace_adb.is_file():
            return str(workspace_adb)

        # 2. Check system PATH
        which_adb = shutil.which("adb")
        if which_adb:
            return which_adb

        # 3. Check standard Android SDK locations on Windows
        local_app_data = os.getenv("LOCALAPPDATA", "")
        if local_app_data:
            sdk_adb = Path(local_app_data) / "Android" / "Sdk" / "platform-tools" / "adb.exe"
            if sdk_adb.is_file():
                return str(sdk_adb)

        return None

    def get_executable(self) -> str:
        """Return valid path or raise ADBNotFoundError."""
        resolved = self.find_adb_executable()
        if not resolved:
            raise ADBNotFoundError(
                "Android Debug Bridge (adb.exe) was not found on PATH or standard Android SDK directories. "
                "Please install Android Platform Tools or configure its path in Settings."
            )
        self._resolved_path = resolved
        return resolved

    def is_available(self) -> bool:
        """Check if ADB executable exists."""
        return self.find_adb_executable() is not None

    def get_version(self) -> Optional[str]:
        """Query ADB version string."""
        try:
            exe = self.get_executable()
            proc = subprocess.run([exe, "version"], capture_output=True, text=True, timeout=4, check=False)
            if proc.returncode == 0:
                first_line = proc.stdout.splitlines()[0] if proc.stdout else ""
                return first_line.strip()
        except Exception as e:
            logger.debug(f"Failed to query ADB version: {e}")
        return None

    def start_server(self) -> bool:
        """Ensure ADB daemon server is started."""
        try:
            exe = self.get_executable()
            proc = subprocess.run([exe, "start-server"], capture_output=True, text=True, timeout=8, check=False)
            return proc.returncode == 0
        except Exception as e:
            logger.error(f"Failed to start ADB server: {e}")
            return False

    def list_devices(self) -> List[ConnectedADBDevice]:
        """Parse `adb devices -l` output into structured records."""
        devices: List[ConnectedADBDevice] = []
        try:
            exe = self.get_executable()
            proc = subprocess.run([exe, "devices", "-l"], capture_output=True, text=True, timeout=6, check=False)
            if proc.returncode != 0:
                return devices

            lines = proc.stdout.strip().splitlines()
            for line in lines[1:]:  # skip 'List of devices attached'
                line = line.strip()
                if not line:
                    continue

                parts = re.split(r"\s+", line)
                if len(parts) >= 2:
                    serial = parts[0]
                    state = parts[1]
                    
                    product = None
                    model = None
                    device_name = None

                    for item in parts[2:]:
                        if item.startswith("product:"):
                            product = item.split(":", 1)[1]
                        elif item.startswith("model:"):
                            model = item.split(":", 1)[1]
                        elif item.startswith("device:"):
                            device_name = item.split(":", 1)[1]

                    devices.append(ConnectedADBDevice(
                        serial=serial,
                        state=state,
                        product=product,
                        model=model,
                        device_name=device_name
                    ))
        except Exception as e:
            logger.error(f"Error querying ADB devices: {e}")
        return devices

    def list_mdns_services(self) -> List[AdbMdnsService]:
        """Parse `adb mdns services` output for wireless debugging pairing/connect endpoints."""
        services: List[AdbMdnsService] = []
        try:
            exe = self.get_executable()
            proc = subprocess.run([exe, "mdns", "services"], capture_output=True, text=True, timeout=5, check=False)
            if proc.returncode != 0:
                return services

            for raw_line in proc.stdout.strip().splitlines():
                line = raw_line.strip()
                if not line or line.lower().startswith("list of discovered"):
                    continue
                parts = re.split(r"\s+", line)
                if len(parts) < 3:
                    continue
                instance_name = parts[0]
                service_type = parts[1]
                endpoint = parts[2]
                if ":" not in endpoint:
                    continue
                ip_part, port_part = endpoint.rsplit(":", 1)
                if not port_part.isdigit():
                    continue
                # Accept IPv4 addresses cleanly
                if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", ip_part):
                    services.append(AdbMdnsService(
                        instance_name=instance_name,
                        service_type=service_type,
                        ip_address=ip_part,
                        port=int(port_part),
                    ))
        except Exception as e:
            logger.debug(f"Error querying ADB mDNS services: {e}")
        return services

    def pair_device(self, host: str, port: int, pairing_code: str) -> Tuple[bool, str]:
        """
        Execute `adb pair <host>:<port> <pairing_code>`.
        Never logs the pairing code!
        Returns (success, message).
        """
        try:
            exe = self.get_executable()
            target = f"{host}:{port}"
            logger.info(f"Initiating ADB wireless pairing to {target} (code hidden)...")
            
            proc = subprocess.run(
                [exe, "pair", target, pairing_code.strip()],
                capture_output=True,
                text=True,
                timeout=15,
                check=False
            )
            
            output = (proc.stdout + " " + proc.stderr).strip()
            if "Successfully paired" in output or proc.returncode == 0 and "failed" not in output.lower():
                logger.info(f"Successfully paired to {target}")
                return True, output or f"Successfully paired to {target}"
            else:
                logger.warning(f"Pairing failed to {target}: {output}")
                return False, output or "Pairing failed. Ensure pairing code is correct."
        except subprocess.TimeoutExpired:
            return False, "Pairing timed out after 15 seconds."
        except Exception as e:
            return False, f"Pairing error: {str(e)}"

    def connect_device(self, host: str, port: int = 5555) -> Tuple[bool, str]:
        """
        Execute `adb connect <host>:<port>`.
        Returns (success, message).
        """
        try:
            exe = self.get_executable()
            target = f"{host}:{port}"
            logger.info(f"Connecting to ADB wireless device at {target}...")
            
            proc = subprocess.run(
                [exe, "connect", target],
                capture_output=True,
                text=True,
                timeout=12,
                check=False
            )
            output = (proc.stdout + " " + proc.stderr).strip()
            
            # ADB outputs 'connected to ...' or 'already connected to ...'
            if "connected to" in output.lower() and "cannot" not in output.lower() and "failed" not in output.lower():
                logger.info(f"Connected to {target}")
                return True, output
            else:
                logger.warning(f"Connection failed to {target}: {output}")
                return False, output or "Connection failed."
        except subprocess.TimeoutExpired:
            return False, f"Connection to {host}:{port} timed out."
        except Exception as e:
            return False, f"Connection error: {str(e)}"

    def disconnect_device(self, host: str, port: Optional[int] = None) -> Tuple[bool, str]:
        """
        Execute `adb disconnect <host>:<port>`.
        """
        try:
            exe = self.get_executable()
            target = f"{host}:{port}" if port else host
            logger.info(f"Disconnecting ADB wireless device at {target}...")
            
            proc = subprocess.run(
                [exe, "disconnect", target],
                capture_output=True,
                text=True,
                timeout=8,
                check=False
            )
            output = (proc.stdout + " " + proc.stderr).strip()
            return True, output
        except Exception as e:
            return False, f"Disconnect error: {str(e)}"
