"""mDNS service discovery using zeroconf with listener cleanup and adb detection."""

import re
import socket
import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Any
from zeroconf import ServiceBrowser, ServiceListener, Zeroconf, ServiceInfo as ZeroServiceInfo

from core.device_model import ServiceInfo
from utils.logger import get_logger
from utils.network_utils import normalize_ip

logger = get_logger("MdnsScanner")

_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def extract_friendly_name_from_service(svc: ServiceInfo) -> Optional[str]:
    """
    Extract the most readable device name from an mDNS ServiceInfo.
    Prefers TXT properties ('fn', 'name', 'model', 'md'), then non-UUID service instance prefix,
    then non-UUID hostname.
    """
    props = svc.properties or {}
    for key in ("fn", "friendly_name", "name"):
        val = props.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()

    # Instance name before the service type (e.g., "Living Room TV._googlecast._tcp.local.")
    if svc.name and svc.service_type and svc.name.endswith(svc.service_type):
        prefix = svc.name[: -len(svc.service_type)].rstrip(".")
        # Ignore generic ADB service names like "adb-XXXXX-YYYY" or UUIDs
        if prefix and not prefix.startswith("adb-") and not _UUID_RE.match(prefix):
            return prefix

    # Fallback to hostname if not a raw UUID
    if svc.hostname:
        clean_host = svc.hostname.removesuffix(".local").removesuffix(".")
        if clean_host and not _UUID_RE.match(clean_host):
            return clean_host

    # Fallback to model name in TXT if available
    for key in ("md", "model"):
        val = props.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()

    return svc.hostname


class MdnsListener(ServiceListener):
    """Listens for mDNS service advertisements and updates records."""

    def __init__(self, on_service_discovered: Optional[Callable[[ServiceInfo], None]] = None):
        self.services: Dict[str, ServiceInfo] = {}
        self.on_service_discovered = on_service_discovered
        self._lock = threading.Lock()

    def update_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        self._add_or_update(zc, type_, name)

    def remove_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        key = f"{type_}:{name}"
        with self._lock:
            self.services.pop(key, None)

    def add_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        self._add_or_update(zc, type_, name)

    def _add_or_update(self, zc: Zeroconf, type_: str, name: str) -> None:
        try:
            info = zc.get_service_info(type_, name, timeout=1500)
            if not info:
                return

            # Extract IPv4 address (parsed_scoped_addresses may list IPv6 link-local first)
            ip = None
            for raw_addr in (info.parsed_scoped_addresses() or []):
                candidate = normalize_ip(raw_addr)
                if candidate:
                    ip = candidate
                    break
            if not ip and info.addresses:
                for raw_bytes in info.addresses:
                    if len(raw_bytes) == 4:
                        try:
                            candidate = normalize_ip(socket.inet_ntoa(raw_bytes))
                            if candidate:
                                ip = candidate
                                break
                        except Exception:
                            pass

            # Decode text properties
            decoded_props: Dict[str, Any] = {}
            for k, v in (info.properties or {}).items():
                try:
                    k_str = k.decode("utf-8", errors="replace") if isinstance(k, bytes) else str(k)
                    v_str = v.decode("utf-8", errors="replace") if isinstance(v, bytes) else str(v)
                    decoded_props[k_str] = v_str
                except Exception:
                    pass

            server_host = info.server
            if server_host:
                server_host = server_host.rstrip(".")

            service_record = ServiceInfo(
                service_type=type_,
                name=name,
                port=info.port or 0,
                properties=decoded_props,
                hostname=server_host,
                ip_address=ip
            )

            key = f"{type_}:{name}"
            with self._lock:
                self.services[key] = service_record

            if self.on_service_discovered:
                self.on_service_discovered(service_record)

        except Exception as e:
            logger.debug(f"Error resolving mDNS service {name}: {e}")


class MdnsScanner:
    """Manages Zeroconf instance and service browsers."""

    DEFAULT_SERVICES = [
        "_googlecast._tcp.local.",
        "_airplay._tcp.local.",
        "_ipp._tcp.local.",
        "_printer._tcp.local.",
        "_pdl-datastream._tcp.local.",
        "_adb-tls-pairing._tcp.local.",
        "_adb-tls-connect._tcp.local.",
        "_androidtvremote2._tcp.local.",
        "_companion-link._tcp.local.",
        "_device-info._tcp.local.",
        "_hap._tcp.local.",
        "_spotify-connect._tcp.local.",
        "_http._tcp.local.",
        "_workstation._tcp.local.",
        "_smb._tcp.local.",
        "_ssh._tcp.local.",
        "_raop._tcp.local.",
    ]

    def __init__(self, service_types: Optional[List[str]] = None):
        self.service_types = service_types or self.DEFAULT_SERVICES
        self._zeroconf: Optional[Zeroconf] = None
        self._browser: Optional[ServiceBrowser] = None
        self._listener: Optional[MdnsListener] = None
        self._is_running = False
        self._stop_event = threading.Event()

    def stop(self) -> None:
        """Cancel service browsing and close zeroconf socket cleanly."""
        self._stop_event.set()
        self._cleanup()

    def _cleanup(self) -> None:
        """Release Zeroconf listeners and sockets."""
        if self._browser:
            try:
                self._browser.cancel()
            except Exception:
                pass
            self._browser = None

        if self._zeroconf:
            try:
                self._zeroconf.close()
            except Exception:
                pass
            self._zeroconf = None

        self._is_running = False

    def scan_sync(
        self,
        duration: float = 3.0,
        on_service_found: Optional[Callable[[ServiceInfo], None]] = None,
        bind_ip: Optional[str] = None,
    ) -> List[ServiceInfo]:
        """
        Synchronously listen for mDNS advertisements for `duration` seconds.
        Calls on_service_found as records arrive.
        """
        self._stop_event.clear()
        self._cleanup()

        try:
            if bind_ip:
                try:
                    self._zeroconf = Zeroconf(interfaces=[bind_ip])
                except Exception:
                    self._zeroconf = Zeroconf()
            else:
                self._zeroconf = Zeroconf()
            self._listener = MdnsListener(on_service_discovered=on_service_found)
            self._browser = ServiceBrowser(self._zeroconf, self.service_types, self._listener)
            self._is_running = True

            start = time.time()
            while time.time() - start < duration and not self._stop_event.is_set():
                time.sleep(0.15)

            with self._listener._lock:
                return list(self._listener.services.values())
        except Exception as e:
            logger.error(f"mDNS scan error: {e}")
            return []
        finally:
            self._cleanup()
