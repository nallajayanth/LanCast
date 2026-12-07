"""ARP network scanner using Scapy with Windows Npcap error handling and graceful fallback."""

import concurrent.futures
import ctypes
import ipaddress
import socket
import sys
import threading
import time
from dataclasses import dataclass
from typing import List, Optional, Callable
from utils.logger import get_logger
from utils.network_utils import is_npcap_installed, normalize_ip, normalize_mac
from core.exceptions import NpcapUnavailableError

logger = get_logger("ArpScanner")


@dataclass
class ArpRecord:
    """Discovered host from ARP response."""
    ip_address: str
    mac_address: str
    response_time_ms: float = 0.0


class ArpScanner:
    """Performs ARP discovery over local subnet."""

    def __init__(self):
        self._stop_requested = threading.Event()

    def stop(self) -> None:
        """Signal active scan to stop."""
        self._stop_requested.set()

    def reset(self) -> None:
        self._stop_requested.clear()

    def scan(
        self,
        target_cidr: str,
        timeout: float = 2.5,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> List[ArpRecord]:
        """
        Scan the target CIDR for active hosts via Scapy ARP.
        Returns list of ArpRecord.
        Raises NpcapUnavailableError if Npcap is missing on Windows.
        """
        self.reset()
        results: List[ArpRecord] = []

        if not is_npcap_installed():
            logger.warning("Npcap is not detected on this Windows system. Skipping Scapy L2 ARP capture.")
            raise NpcapUnavailableError("Npcap is not installed on Windows.")
        
        try:
            from scapy.all import Ether, ARP, srp, conf
            # Suppress scapy verbose output
            conf.verb = 0
        except Exception as e:
            logger.warning(f"Failed to import Scapy packet engine: {e}")
            raise NpcapUnavailableError(f"Scapy initialization failed: {e}") from e

        if self._stop_requested.is_set():
            return results

        if progress_callback:
            progress_callback(10, f"Broadcasting ARP requests on {target_cidr}...")

        try:
            start_time = time.time()
            packet = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=target_cidr)
            
            # srp sends and receives at layer 2
            answered, _ = srp(packet, timeout=timeout, retry=1, verbose=False)
            elapsed = (time.time() - start_time) * 1000

            if self._stop_requested.is_set():
                logger.info("ARP scan stopped by user request.")
                return results

            for sent, received in answered:
                if self._stop_requested.is_set():
                    break
                ip = normalize_ip(received.psrc)
                mac = normalize_mac(received.hwsrc)
                if ip and mac:
                    results.append(ArpRecord(
                        ip_address=ip,
                        mac_address=mac,
                        response_time_ms=round(elapsed / (len(answered) or 1), 2)
                    ))

            logger.info(f"ARP scan finished on {target_cidr}: {len(results)} hosts responded.")
            return results

        except Exception as e:
            err_msg = str(e).lower()
            if "winpcap" in err_msg or "npcap" in err_msg or "pcap" in err_msg or "permission" in err_msg or "socket" in err_msg:
                logger.warning(f"ARP scan unavailable without Npcap or admin privileges: {e}")
                raise NpcapUnavailableError(f"ARP capture unavailable: {e}") from e
            logger.error(f"Unexpected error during Scapy ARP scan: {e}")
            return results

    @staticmethod
    def _ip_to_win_ipaddr(ip: str) -> int:
        """Convert IPv4 string to Windows IPAddr uint32 matching inet_addr()."""
        return ctypes.c_uint32.from_buffer_copy(socket.inet_aton(ip)).value

    def _send_arp_single(self, target_ip: str, src_ip_val: int) -> Optional[ArpRecord]:
        """Resolve a single IPv4 host via Windows iphlpapi.SendARP without Npcap."""
        if self._stop_requested.is_set():
            return None
        try:
            dest_val = self._ip_to_win_ipaddr(target_ip)
            mac_buf = (ctypes.c_ubyte * 8)()
            mac_len = ctypes.c_ulong(6)

            start = time.time()
            ret = ctypes.windll.iphlpapi.SendARP(dest_val, src_ip_val, ctypes.byref(mac_buf), ctypes.byref(mac_len))
            elapsed = (time.time() - start) * 1000

            if ret == 0 and mac_len.value == 6:
                raw_mac = ":".join(f"{b:02X}" for b in mac_buf[:6])
                norm_mac = normalize_mac(raw_mac)
                if norm_mac:
                    return ArpRecord(
                        ip_address=target_ip,
                        mac_address=norm_mac,
                        response_time_ms=round(elapsed, 2),
                    )
        except Exception:
            pass
        return None

    def scan_windows_sendarp(
        self,
        target_cidr: str,
        src_ip: Optional[str] = None,
        max_hosts: int = 1024,
        max_workers: int = 128,
    ) -> List[ArpRecord]:
        """
        Windows-native Layer 2 ARP sweep using iphlpapi.SendARP.
        Works without Npcap and without Administrator privileges.
        """
        self.reset()
        results: List[ArpRecord] = []
        if sys.platform != "win32" or not hasattr(ctypes, "windll"):
            return results

        try:
            network = ipaddress.IPv4Network(target_cidr, strict=False)
            if not network.is_private:
                logger.warning(f"Refusing SendARP on non-private subnet {target_cidr}")
                return results
            hosts = [str(ip) for ip in network.hosts()][:max_hosts]
        except Exception as e:
            logger.error(f"Invalid CIDR for SendARP ({target_cidr}): {e}")
            return results

        src_ip_val = 0
        if src_ip:
            try:
                src_ip_val = self._ip_to_win_ipaddr(src_ip)
            except Exception:
                src_ip_val = 0

        logger.info(f"Running Windows native SendARP sweep over {len(hosts)} hosts in {target_cidr}...")
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=min(max_workers, max(1, len(hosts))))
        try:
            futures = [executor.submit(self._send_arp_single, ip, src_ip_val) for ip in hosts]
            for fut in concurrent.futures.as_completed(futures):
                if self._stop_requested.is_set():
                    break
                try:
                    rec = fut.result()
                    if rec:
                        results.append(rec)
                except Exception:
                    pass
        finally:
            executor.shutdown(wait=not self._stop_requested.is_set(), cancel_futures=True)

        logger.info(f"Windows SendARP sweep finished on {target_cidr}: {len(results)} hosts responded.")
        return results
