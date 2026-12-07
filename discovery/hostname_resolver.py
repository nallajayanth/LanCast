"""Reverse DNS and NetBIOS (NBNS) hostname resolution with thread pool and timeouts."""

import concurrent.futures
import socket
import struct
import threading
from typing import Dict, List, Optional, Tuple
from utils.logger import get_logger
from utils.network_utils import safe_resolve_hostname

logger = get_logger("HostnameResolver")

# RFC 1002 NetBIOS Node Status Request for wildcard name '*'
_NBSTAT_QUERY = (
    b"\x13\x37"          # Transaction ID
    b"\x00\x00"          # Flags: Query
    b"\x00\x01"          # Questions: 1
    b"\x00\x00"          # Answer RRs: 0
    b"\x00\x00"          # Authority RRs: 0
    b"\x00\x00"          # Additional RRs: 0
    b"\x20" + b"CK" + (b"A" * 30) + b"\x00"  # Encoded '*' NetBIOS name
    b"\x00\x21"          # Type: NBSTAT (0x0021)
    b"\x00\x01"          # Class: IN (0x0001)
)


def parse_nbstat_response(data: bytes) -> Optional[str]:
    """Parse an RFC 1002 NBSTAT UDP response packet and extract the primary unique NetBIOS name."""
    if len(data) < 57:
        return None
    try:
        # Header is 12 bytes
        ancount = struct.unpack("!H", data[6:8])[0]
        if ancount < 1:
            return None

        # Walk past Answer Name starting at offset 12
        idx = 12
        if idx >= len(data):
            return None
        if (data[idx] & 0xC0) == 0xC0:
            idx += 2
        else:
            while idx < len(data) and data[idx] != 0:
                idx += data[idx] + 1
            idx += 1

        # Skip Type(2), Class(2), TTL(4), RDLength(2) = 10 bytes
        idx += 10
        if idx >= len(data):
            return None

        num_names = data[idx]
        idx += 1

        fallback_name: Optional[str] = None
        for _ in range(num_names):
            if idx + 18 > len(data):
                break
            raw_name = data[idx:idx + 15]
            suffix = data[idx + 15]
            flags = struct.unpack("!H", data[idx + 16:idx + 18])[0]
            idx += 18

            is_group = (flags & 0x8000) != 0
            if is_group:
                continue

            name_str = raw_name.decode("ascii", errors="ignore").strip()
            if not name_str or name_str.startswith("__"):
                continue

            # Prefer Workstation <00> or File Server <20>
            if suffix in (0x00, 0x20):
                return name_str
            if fallback_name is None:
                fallback_name = name_str

        return fallback_name
    except Exception:
        return None


def query_netbios_name(ip: str, timeout: float = 0.8) -> Optional[str]:
    """Send a UDP/137 NetBIOS Node Status Request to discover Windows/Samba device name."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.sendto(_NBSTAT_QUERY, (ip, 137))
            data, _ = sock.recvfrom(1024)
            return parse_nbstat_response(data)
    except (socket.timeout, OSError):
        return None


class HostnameResolver:
    """Resolves IP addresses to hostnames via NetBIOS and Reverse DNS concurrently."""

    def __init__(self, max_workers: int = 32, timeout: float = 0.5):
        self.max_workers = max_workers
        self.timeout = timeout
        self._cache: Dict[str, Tuple[Optional[str], Optional[str]]] = {}

    def resolve_with_source(
        self,
        ip: str,
        stop_event: Optional[threading.Event] = None,
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Resolve a single IP via Reverse DNS and NetBIOS (NBNS).
        Returns (hostname, source_tag) where source_tag is 'DNS' or 'NetBIOS'.
        """
        if stop_event and stop_event.is_set():
            return None, None
        if ip in self._cache:
            return self._cache[ip]

        nb_name = query_netbios_name(ip, timeout=self.timeout)
        if nb_name:
            self._cache[ip] = (nb_name, "NetBIOS")
            return nb_name, "NetBIOS"

        if stop_event and stop_event.is_set():
            return None, None

        name = safe_resolve_hostname(ip, timeout=self.timeout)
        if name:
            self._cache[ip] = (name, "DNS")
            return name, "DNS"

        self._cache[ip] = (None, None)
        return None, None

    def resolve(self, ip: str) -> Optional[str]:
        """Resolve a single IP, checking cache first."""
        name, _ = self.resolve_with_source(ip)
        return name

    def resolve_batch_with_sources(
        self,
        ip_list: List[str],
        stop_event: Optional[threading.Event] = None,
    ) -> Dict[str, Tuple[Optional[str], Optional[str]]]:
        """Resolve a list of IPs concurrently, returning {ip: (name, source)}."""
        results: Dict[str, Tuple[Optional[str], Optional[str]]] = {}
        uncached = [ip for ip in ip_list if ip not in self._cache]

        for ip in ip_list:
            if ip in self._cache:
                results[ip] = self._cache[ip]

        if not uncached:
            return results

        executor = concurrent.futures.ThreadPoolExecutor(max_workers=min(self.max_workers, len(uncached)))
        try:
            future_to_ip = {
                executor.submit(self.resolve_with_source, ip, stop_event): ip
                for ip in uncached
            }
            for future in concurrent.futures.as_completed(future_to_ip):
                if stop_event and stop_event.is_set():
                    break
                ip = future_to_ip[future]
                try:
                    res = future.result()
                except Exception:
                    res = (None, None)
                self._cache[ip] = res
                results[ip] = res
        finally:
            stopped = bool(stop_event and stop_event.is_set())
            executor.shutdown(wait=not stopped, cancel_futures=True)

        return results

    def resolve_batch(self, ip_list: List[str]) -> Dict[str, Optional[str]]:
        """Resolve a list of IPs concurrently."""
        with_src = self.resolve_batch_with_sources(ip_list)
        return {ip: pair[0] for ip, pair in with_src.items()}
