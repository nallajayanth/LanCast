"""Central process lifecycle management and cleanup."""

import atexit
import subprocess
import threading
from typing import Dict, List, Optional
from utils.logger import get_logger

logger = get_logger("ProcessManager")


class ProcessManager:
    """Tracks and cleans up background child processes and mirroring sessions."""

    _instance: Optional["ProcessManager"] = None

    def __init__(self):
        self._processes: Dict[str, subprocess.Popen] = {}
        self._lock = threading.Lock()
        atexit.register(self.cleanup_all)

    @classmethod
    def get_instance(cls) -> "ProcessManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, key: str, proc: subprocess.Popen) -> None:
        """Register a running subprocess under a unique key."""
        with self._lock:
            # If an existing process exists under this key, terminate it first
            if key in self._processes:
                self.terminate(key)
            self._processes[key] = proc
            logger.info(f"Registered process '{key}' (PID: {proc.pid})")

    def unregister(self, key: str) -> None:
        with self._lock:
            self._processes.pop(key, None)

    def is_running(self, key: str) -> bool:
        """Check if process is currently running."""
        with self._lock:
            proc = self._processes.get(key)
            if not proc:
                return False
            poll_result = proc.poll()
            return poll_result is None

    def terminate(self, key: str, timeout: float = 3.0) -> None:
        """Terminate a specific registered process."""
        with self._lock:
            proc = self._processes.pop(key, None)

        if not proc:
            return

        try:
            if proc.poll() is None:
                logger.info(f"Terminating process '{key}' (PID: {proc.pid})...")
                proc.terminate()
                try:
                    proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    logger.warning(f"Process '{key}' did not exit cleanly, killing...")
                    proc.kill()
        except Exception as e:
            logger.error(f"Error terminating process '{key}': {e}")

    def cleanup_all(self) -> None:
        """Terminate all active child processes."""
        with self._lock:
            keys = list(self._processes.keys())

        for key in keys:
            self.terminate(key)
        logger.info("All registered processes cleaned up.")
