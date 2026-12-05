"""Scrcpy screen mirroring service with independent multi-session process management."""

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from app.config import AppConfig
from core.device_model import NetworkDevice
from core.exceptions import ScrcpyError, ScrcpyNotFoundError
from services.process_manager import ProcessManager
from utils.logger import get_logger
from utils.path_utils import get_resource_path

logger = get_logger("MirrorService")


@dataclass
class MirrorSession:
    """Active scrcpy mirroring session details."""
    session_id: str
    serial: str
    device_name: str
    process: subprocess.Popen
    config: AppConfig


class MirrorService:
    """Manages wireless screen mirroring sessions via scrcpy."""

    def __init__(self, config: AppConfig, process_manager: Optional[ProcessManager] = None):
        self.config = config
        self.process_manager = process_manager or ProcessManager.get_instance()
        self._sessions: Dict[str, MirrorSession] = {}

    def find_scrcpy_executable(self) -> Optional[str]:
        """Locate scrcpy binary."""
        if self.config.scrcpy_path and os.path.isfile(self.config.scrcpy_path):
            return self.config.scrcpy_path

        # Check local/bundled resources directory
        local_res = get_resource_path("resources/scrcpy/scrcpy.exe")
        if local_res.is_file():
            return str(local_res)

        # Check system PATH
        which_scrcpy = shutil.which("scrcpy")
        if which_scrcpy:
            return which_scrcpy

        # Check standard Windows package managers
        well_known_locations = [
            Path(r"C:\ProgramData\chocolatey\bin\scrcpy.exe"),
            Path(r"C:\scoop\shims\scrcpy.exe"),
            Path(r"C:\scrcpy\scrcpy.exe"),
            Path(os.getenv("LOCALAPPDATA", "")) / "Programs" / "scrcpy" / "scrcpy.exe",
        ]
        for p in well_known_locations:
            if p.is_file():
                return str(p)

        return None

    def is_available(self) -> bool:
        return self.find_scrcpy_executable() is not None

    def get_executable(self) -> str:
        exe = self.find_scrcpy_executable()
        if not exe:
            raise ScrcpyNotFoundError(
                "scrcpy executable was not found. Please download scrcpy from "
                "https://github.com/Genymobile/scrcpy/releases and place it in 'resources/scrcpy/' "
                "or configure its path in Settings."
            )
        return exe

    def start_mirroring(
        self,
        device: NetworkDevice,
        custom_bitrate: Optional[str] = None,
        custom_max_size: Optional[int] = None,
        custom_max_fps: Optional[int] = None,
        fullscreen: bool = False
    ) -> Tuple[bool, str]:
        """
        Launch scrcpy for the given authorized device serial.
        Each device session is isolated and tracked independently.
        """
        if not device.is_mirror_eligible:
            return False, f"Device {device.display_name} is not connected or unauthorized for mirroring."

        serial = device.adb_serial
        if not serial:
            return False, "Device does not have an active ADB serial."

        session_id = f"mirror_{serial.replace(':', '_')}"

        # If already running for this device, return success
        if session_id in self._sessions and self.is_session_active(session_id):
            return True, f"Mirroring is already active for {device.display_name}."

        try:
            exe = self.get_executable()
        except ScrcpyNotFoundError as e:
            return False, str(e)

        # Build arguments safely
        cmd = [
            exe,
            "-s", serial,
            "--window-title", f"LanCast — {device.display_name}",
        ]

        bitrate = custom_bitrate or self.config.scrcpy_bitrate
        if bitrate:
            cmd.extend(["-b", str(bitrate)])

        max_size = custom_max_size or self.config.scrcpy_max_size
        if max_size and max_size > 0:
            cmd.extend(["--max-size", str(max_size)])

        fps = custom_max_fps or self.config.scrcpy_max_fps
        if fps and fps > 0:
            cmd.extend(["--max-fps", str(fps)])

        if fullscreen or self.config.scrcpy_fullscreen:
            cmd.append("--fullscreen")

        if self.config.scrcpy_stay_awake:
            cmd.append("--stay-awake")

        if self.config.scrcpy_turn_screen_off:
            cmd.append("--turn-screen-off")

        logger.info(f"Launching scrcpy: {' '.join(cmd)}")

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            session = MirrorSession(
                session_id=session_id,
                serial=serial,
                device_name=device.display_name,
                process=proc,
                config=self.config
            )
            self._sessions[session_id] = session
            self.process_manager.register(session_id, proc)

            device.mirroring_active = True
            device.mirroring_session_id = session_id

            return True, f"Screen mirroring started for {device.display_name}."
        except Exception as e:
            logger.error(f"Failed to spawn scrcpy process: {e}")
            return False, f"Failed to start mirroring: {e}"

    def stop_mirroring(self, session_id_or_serial: str) -> bool:
        """Terminate a specific mirroring session."""
        session_id = session_id_or_serial
        if not session_id.startswith("mirror_"):
            session_id = f"mirror_{session_id_or_serial.replace(':', '_')}"

        self.process_manager.terminate(session_id)
        session = self._sessions.pop(session_id, None)
        return session is not None

    def is_session_active(self, session_id: str) -> bool:
        session = self._sessions.get(session_id)
        if not session:
            return False
        return session.process.poll() is None

    def get_active_sessions(self) -> List[MirrorSession]:
        """Return all currently running mirroring sessions."""
        active = []
        for sid, sess in list(self._sessions.items()):
            if sess.process.poll() is None:
                active.append(sess)
            else:
                self._sessions.pop(sid, None)
        return active
