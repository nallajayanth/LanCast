"""SSDP / UPnP local network discovery for friendly device names and metadata."""

import re
import socket
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, List, Optional
from utils.logger import get_logger
from utils.network_utils import is_private_ipv4, normalize_ip

logger = get_logger("SsdpScanner")

SSDP_MULTICAST_ADDR = "239.255.255.250"
SSDP_PORT = 1900

MSEARCH_PAYLOAD = (
    "M-SEARCH * HTTP/1.1\r\n"
    f"HOST: {SSDP_MULTICAST_ADDR}:{SSDP_PORT}\r\n"
    'MAN: "ssdp:discover"\r\n'
    "MX: 2\r\n"
    "ST: ssdp:all\r\n"
    "\r\n"
).encode("utf-8")


@dataclass
class SsdpDeviceRecord:
    """Device record discovered via UPnP SSDP advertisement."""
    ip_address: str
    location: Optional[str] = None
    friendly_name: Optional[str] = None
    manufacturer: Optional[str] = None
    model_name: Optional[str] = None
    device_type: Optional[str] = None
    server: Optional[str] = None


def parse_ssdp_headers(raw_response: str) -> Dict[str, str]:
    """Parse HTTP-like headers from an SSDP M-SEARCH response."""
    headers: Dict[str, str] = {}
    for line in raw_response.splitlines()[1:]:
        if ":" in line:
            key, val = line.split(":", 1)
            headers[key.strip().upper()] = val.strip()
    return headers


def parse_upnp_description_xml(xml_text: str) -> Dict[str, Optional[str]]:
    """Extract friendlyName, manufacturer, modelName, and deviceType from UPnP XML."""
    info: Dict[str, Optional[str]] = {
        "friendly_name": None,
        "manufacturer": None,
        "model_name": None,
        "device_type": None,
    }
    try:
        root = ET.fromstring(xml_text)
        for elem in root.iter():
            tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
            text = (elem.text or "").strip()
            if not text:
                continue
            if tag == "friendlyName" and not info["friendly_name"]:
                info["friendly_name"] = text
            elif tag == "manufacturer" and not info["manufacturer"]:
                info["manufacturer"] = text
            elif tag == "modelName" and not info["model_name"]:
                info["model_name"] = text
            elif tag == "deviceType" and not info["device_type"]:
                info["device_type"] = text
    except ET.ParseError:
        pass
    return info


class SsdpScanner:
    """Discovers UPnP devices on the local LAN via SSDP M-SEARCH."""

    def __init__(self):
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    def scan(
        self,
        bind_ip: Optional[str] = None,
        timeout: float = 2.5,
        fetch_xml: bool = True,
    ) -> List[SsdpDeviceRecord]:
        """Send SSDP M-SEARCH multicast and collect unique IP responses."""
        self._stop_event.clear()
        by_ip: Dict[str, SsdpDeviceRecord] = {}

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP) as sock:
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
                if bind_ip:
                    try:
                        sock.bind((bind_ip, 0))
                    except OSError:
                        pass
                sock.settimeout(0.5)
                sock.sendto(MSEARCH_PAYLOAD, (SSDP_MULTICAST_ADDR, SSDP_PORT))

                deadline = time.time() + timeout
                while time.time() < deadline and not self._stop_event.is_set():
                    try:
                        data, addr = sock.recvfrom(4096)
                    except socket.timeout:
                        continue
                    except OSError:
                        break

                    ip = normalize_ip(addr[0])
                    if not ip or not is_private_ipv4(ip):
                        continue

                    headers = parse_ssdp_headers(data.decode("utf-8", errors="replace"))
                    location = headers.get("LOCATION")
                    server = headers.get("SERVER")

                    existing = by_ip.get(ip)
                    if not existing:
                        by_ip[ip] = SsdpDeviceRecord(
                            ip_address=ip,
                            location=location,
                            server=server,
                        )
                    elif not existing.location and location:
                        existing.location = location
        except Exception as e:
            logger.debug(f"SSDP scan error: {e}")
            return []

        if fetch_xml and not self._stop_event.is_set():
            for rec in by_ip.values():
                if self._stop_event.is_set():
                    break
                if rec.location:
                    self._enrich_from_location(rec)

        logger.info(f"SSDP scan finished: {len(by_ip)} devices responded.")
        return list(by_ip.values())

    @staticmethod
    def _enrich_from_location(record: SsdpDeviceRecord) -> None:
        """Fetch local UPnP XML metadata safely (local private IP only)."""
        if not record.location:
            return
        try:
            parsed = urllib.parse.urlparse(record.location)
            if parsed.scheme not in ("http", "https"):
                return
            host = parsed.hostname or ""
            # Enforce local scope: only fetch from private IP matching the SSDP responder
            if not is_private_ipv4(host) or host != record.ip_address:
                return

            req = urllib.request.Request(record.location, headers={"User-Agent": "WiFiScreenCast/1.0"})
            with urllib.request.urlopen(req, timeout=1.2) as resp:
                if resp.status == 200:
                    raw_xml = resp.read(65536).decode("utf-8", errors="replace")
                    meta = parse_upnp_description_xml(raw_xml)
                    record.friendly_name = meta["friendly_name"]
                    record.manufacturer = meta["manufacturer"]
                    record.model_name = meta["model_name"]
                    record.device_type = meta["device_type"]
        except Exception:
            pass
