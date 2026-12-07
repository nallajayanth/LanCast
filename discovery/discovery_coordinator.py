"""Central discovery coordinator orchestrating ARP, mDNS, SSDP, and OS neighbor discovery."""

import threading
from typing import Callable, List, Optional, TYPE_CHECKING
from core.device_model import NetworkDevice, OnlineStatus, ServiceInfo, PairingStatus, ConnectionStatus
from core.device_registry import DeviceRegistry
from core.exceptions import NpcapUnavailableError
from core.scan_state import ScanPhase, ScanProgress
from discovery.arp_scanner import ArpScanner
from discovery.interface_detector import InterfaceDetector, NetworkInterfaceInfo
from discovery.mdns_scanner import MdnsScanner, extract_friendly_name_from_service
from discovery.neighbor_scanner import NeighborScanner
from discovery.ssdp_scanner import SsdpScanner
from discovery.hostname_resolver import HostnameResolver
from discovery.vendor_lookup import VendorLookup
from utils.logger import get_logger
from utils.network_utils import generate_device_id, normalize_ip, normalize_mac

if TYPE_CHECKING:
    from services.adb_service import ADBService

logger = get_logger("DiscoveryCoordinator")


class DiscoveryCoordinator:
    """Coordinates and merges all network discovery methods."""

    def __init__(self, registry: DeviceRegistry, adb_service: Optional["ADBService"] = None):
        self.registry = registry
        self.adb_service = adb_service
        self.vendor_lookup = VendorLookup.get_instance()
        self.hostname_resolver = HostnameResolver()
        self.arp_scanner = ArpScanner()
        self.mdns_scanner = MdnsScanner()
        self.ssdp_scanner = SsdpScanner()

        self._is_scanning = False
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

    @property
    def is_scanning(self) -> bool:
        return self._is_scanning

    def stop(self) -> None:
        """Cancel the active discovery scan."""
        logger.info("Stopping discovery coordinator...")
        self._stop_event.set()
        self.arp_scanner.stop()
        self.mdns_scanner.stop()
        self.ssdp_scanner.stop()

    def run_scan(
        self,
        interface: Optional[NetworkInterfaceInfo] = None,
        enable_arp: bool = True,
        enable_neighbor: bool = True,
        enable_mdns: bool = True,
        timeout: float = 8.0,
        progress_cb: Optional[Callable[[ScanProgress], None]] = None
    ) -> List[NetworkDevice]:
        """
        Execute a full network discovery cycle.
        Runs in background worker threads (never on UI thread).
        """
        with self._lock:
            self._is_scanning = True
            self._stop_event.clear()

        def report(phase: ScanPhase, pct: int, msg: str, count: int = 0, err: Optional[str] = None):
            if progress_cb:
                progress_cb(ScanProgress(
                    phase=phase,
                    progress_percent=pct,
                    message=msg,
                    devices_count=count or len(self.registry.get_all()),
                    error_message=err
                ))

        report(ScanPhase.INITIALIZING, 5, "Initializing scan...")

        # 1. Interface resolution
        if not interface:
            report(ScanPhase.DETECTING_INTERFACE, 10, "Detecting active network interface...")
            interface = InterfaceDetector.get_best_active_interface()
            if not interface:
                report(ScanPhase.FAILED, 100, "No active network interface detected.", 0, "No active interface found")
                with self._lock:
                    self._is_scanning = False
                return []

        logger.info(f"Using interface: {interface.summary_label}")

        # Add local machine device itself to registry so user sees their own machine
        norm_my_mac = normalize_mac(interface.mac_address)
        my_id = generate_device_id(norm_my_mac, interface.ip_address, "This PC")
        my_dev = NetworkDevice(
            device_id=my_id,
            ip_address=interface.ip_address,
            mac_address=norm_my_mac,
            hostname="This PC (Host)",
            manufacturer=self.vendor_lookup.lookup(norm_my_mac) or "Local System",
            discovery_sources={"LocalInterface"},
            online_status=OnlineStatus.ONLINE,
        )
        self.registry.add_or_update(my_dev)

        # 2. Neighbor Cache Scan (very fast, doesn't require Npcap)
        if enable_neighbor and not self._stop_event.is_set():
            report(ScanPhase.SCANNING_NEIGHBOR, 20, "Querying Windows network neighbor cache...")
            try:
                neighbors = NeighborScanner.get_neighbors()
                for n in neighbors:
                    if self._stop_event.is_set():
                        break
                    dev_id = generate_device_id(n.mac_address, n.ip_address)
                    vendor = self.vendor_lookup.lookup(n.mac_address) if n.mac_address else None
                    dev = NetworkDevice(
                        device_id=dev_id,
                        ip_address=n.ip_address,
                        mac_address=n.mac_address,
                        manufacturer=vendor,
                        discovery_sources={"NeighborTable"},
                        online_status=OnlineStatus.ONLINE if n.is_online else OnlineStatus.UNKNOWN,
                    )
                    self.registry.add_or_update(dev)
                logger.info(f"Neighbor scan yielded {len(neighbors)} raw entries.")
            except Exception as e:
                logger.error(f"Error querying neighbor table: {e}")

        # 3. ARP Scan (Layer 2 via Scapy/Npcap, or Windows native SendARP fallback)
        if enable_arp and not self._stop_event.is_set():
            report(ScanPhase.SCANNING_ARP, 40, f"Scanning ARP subnet {interface.subnet.network_cidr}...")
            arp_results = []
            arp_source = "ARP"
            try:
                arp_results = self.arp_scanner.scan(
                    interface.subnet.network_cidr,
                    timeout=min(timeout / 2, 2.5)
                )
            except NpcapUnavailableError:
                report(ScanPhase.SCANNING_ARP, 45, f"Probing subnet with Windows native ARP ({interface.subnet.network_cidr})...")
                arp_results = self.arp_scanner.scan_windows_sendarp(
                    interface.subnet.network_cidr,
                    src_ip=interface.ip_address,
                )
                arp_source = "WindowsARP"
            except Exception as e:
                logger.warning(f"ARP scan encountered issue: {e}")

            for a in arp_results:
                if self._stop_event.is_set():
                    break
                dev_id = generate_device_id(a.mac_address, a.ip_address)
                vendor = self.vendor_lookup.lookup(a.mac_address)
                dev = NetworkDevice(
                    device_id=dev_id,
                    ip_address=a.ip_address,
                    mac_address=a.mac_address,
                    manufacturer=vendor,
                    discovery_sources={arp_source},
                    online_status=OnlineStatus.ONLINE,
                )
                self.registry.add_or_update(dev)

        # 4. mDNS Service Discovery (Zeroconf)
        if enable_mdns and not self._stop_event.is_set():
            report(ScanPhase.SCANNING_MDNS, 60, "Browsing mDNS services (_googlecast, _adb, etc.)...")

            def on_mdns_found(svc: ServiceInfo):
                if not svc.ip_address:
                    return
                is_adb = "_adb-tls" in svc.service_type
                is_adb_pairing = "_adb-tls-pairing" in svc.service_type
                is_adb_connect = "_adb-tls-connect" in svc.service_type

                friendly = extract_friendly_name_from_service(svc)
                dev_id = generate_device_id(None, svc.ip_address, friendly or svc.hostname)
                dev = NetworkDevice(
                    device_id=dev_id,
                    ip_address=svc.ip_address,
                    hostname=friendly or svc.hostname,
                    discovery_sources={"mDNS"},
                    advertised_services=[svc],
                    online_status=OnlineStatus.ONLINE,
                    is_android=is_adb,
                    android_debugging_available=is_adb,
                    adb_pairing_port=svc.port if is_adb_pairing else None,
                    adb_connect_port=svc.port if is_adb_connect else None,
                    android_pairing_status=PairingStatus.PAIRING_AVAILABLE if is_adb_pairing else PairingStatus.UNPAIRED
                )
                self.registry.add_or_update(dev)

            try:
                self.mdns_scanner.scan_sync(
                    duration=min(timeout / 2, 3.5),
                    on_service_found=on_mdns_found,
                    bind_ip=interface.ip_address,
                )
            except Exception as e:
                logger.error(f"mDNS scan error: {e}")

        # 4c. Official ADB Wireless & Attached Device Discovery
        if not self._stop_event.is_set():
            self.scan_adb_devices()

        # 4b. SSDP / UPnP Discovery (Smart TVs, Routers, Consoles, Media devices)
        if not self._stop_event.is_set():
            report(ScanPhase.SCANNING_MDNS, 75, "Querying UPnP / SSDP friendly device names...")
            try:
                ssdp_records = self.ssdp_scanner.scan(
                    bind_ip=interface.ip_address,
                    timeout=min(timeout / 3, 2.0),
                    fetch_xml=True,
                )
                for rec in ssdp_records:
                    if self._stop_event.is_set():
                        break
                    best_name = rec.friendly_name or rec.model_name
                    meta = {}
                    if rec.model_name:
                        meta["upnp_model"] = rec.model_name
                    if rec.device_type:
                        meta["upnp_device_type"] = rec.device_type
                    if rec.server:
                        meta["upnp_server"] = rec.server
                    dev_id = generate_device_id(None, rec.ip_address, best_name)
                    dev = NetworkDevice(
                        device_id=dev_id,
                        ip_address=rec.ip_address,
                        hostname=best_name,
                        manufacturer=rec.manufacturer,
                        discovery_sources={"SSDP"},
                        open_service_metadata=meta,
                        online_status=OnlineStatus.ONLINE,
                    )
                    self.registry.add_or_update(dev)
            except Exception as e:
                logger.debug(f"SSDP scan error: {e}")

        # 5. Reverse DNS & NetBIOS Hostname Resolution
        if not self._stop_event.is_set():
            report(ScanPhase.RESOLVING_HOSTNAMES, 85, "Resolving hostnames (DNS & NetBIOS)...")
            all_devices = self.registry.get_all()
            ips_to_resolve = [d.ip_address for d in all_devices if not d.hostname and d.ip_address != "USB"]
            if ips_to_resolve:
                name_map = self.hostname_resolver.resolve_batch_with_sources(
                    ips_to_resolve, stop_event=self._stop_event
                )
                for ip, (name, source_tag) in name_map.items():
                    if self._stop_event.is_set():
                        break
                    if name:
                        self.registry.add_or_update(NetworkDevice(
                            device_id=generate_device_id(None, ip, name),
                            ip_address=ip,
                            hostname=name,
                            discovery_sources={source_tag or "DNS"}
                        ))

        # 6. Tag Default Gateway / Mobile Hotspot if identified
        if interface.gateway and not self._stop_event.is_set():
            gw_ip = normalize_ip(interface.gateway)
            if gw_ip:
                existing_gw = next((d for d in self.registry.get_all() if d.ip_address == gw_ip), None)
                gw_label = f"Gateway / Hotspot ({interface.wifi_ssid})" if interface.wifi_ssid else "Default Gateway / Router"
                gw_hostname = existing_gw.hostname if (existing_gw and existing_gw.hostname) else gw_label
                self.registry.add_or_update(NetworkDevice(
                    device_id=generate_device_id(existing_gw.mac_address if existing_gw else None, gw_ip, gw_hostname),
                    ip_address=gw_ip,
                    mac_address=existing_gw.mac_address if existing_gw else None,
                    hostname=gw_hostname,
                    discovery_sources={"Gateway"},
                    open_service_metadata={"network_role": "Default Gateway / Wi-Fi Hotspot"},
                    online_status=OnlineStatus.ONLINE,
                ))

        if self._stop_event.is_set():
            report(ScanPhase.CANCELLED, 100, "Scan was stopped by user.")
        else:
            total_found = len(self.registry.get_all())
            report(ScanPhase.COMPLETED, 100, f"Scan finished: {total_found} devices identified.", total_found)

        with self._lock:
            self._is_scanning = False

        return self.registry.get_all()

    def scan_adb_devices(self) -> List[NetworkDevice]:
        """
        Query ADB directly (`adb mdns services` and `adb devices -l`) to discover
        Android wireless debugging endpoints and connected/paired devices.
        """
        if not self.adb_service or not self.adb_service.is_available():
            return []

        discovered: List[NetworkDevice] = []
        try:
            # 1. ADB built-in mDNS discovery (Wireless Debugging pairing/connect ports)
            for svc in self.adb_service.list_mdns_services():
                is_pairing = "pairing" in svc.service_type
                is_connect = "connect" in svc.service_type
                svc_info = ServiceInfo(
                    service_type=svc.service_type,
                    name=svc.instance_name,
                    port=svc.port,
                    ip_address=svc.ip_address,
                )
                dev = NetworkDevice(
                    device_id=generate_device_id(None, svc.ip_address, svc.instance_name),
                    ip_address=svc.ip_address,
                    discovery_sources={"ADB-mDNS"},
                    advertised_services=[svc_info],
                    online_status=OnlineStatus.ONLINE,
                    is_android=True,
                    android_debugging_available=True,
                    adb_pairing_port=svc.port if is_pairing else None,
                    adb_connect_port=svc.port if is_connect else None,
                    android_pairing_status=PairingStatus.PAIRING_AVAILABLE if is_pairing else PairingStatus.UNPAIRED,
                )
                discovered.append(self.registry.add_or_update(dev))

            # 2. Active/attached ADB devices (`adb devices -l`)
            for adb_dev in self.adb_service.list_devices():
                serial = adb_dev.serial
                ip_addr = "USB"
                port_val: Optional[int] = None
                if ":" in serial:
                    ip_part, port_part = serial.rsplit(":", 1)
                    norm = normalize_ip(ip_part)
                    if norm and port_part.isdigit():
                        ip_addr = norm
                        port_val = int(port_part)

                conn_state = (
                    ConnectionStatus.CONNECTED
                    if adb_dev.state == "device"
                    else ConnectionStatus.CONNECTION_FAILED
                )
                friendly = (adb_dev.model or adb_dev.device_name or serial).replace("_", " ")
                dev = NetworkDevice(
                    device_id=generate_device_id(None, ip_addr, serial if ip_addr == "USB" else friendly),
                    ip_address=ip_addr,
                    hostname=friendly,
                    discovery_sources={"ADB" if ip_addr != "USB" else "ADB-USB"},
                    online_status=OnlineStatus.ONLINE if adb_dev.state != "offline" else OnlineStatus.OFFLINE,
                    is_android=True,
                    android_debugging_available=True,
                    android_pairing_status=PairingStatus.PAIRED if adb_dev.state == "device" else PairingStatus.UNPAIRED,
                    android_connection_status=conn_state,
                    adb_connect_port=port_val,
                    adb_serial=serial,
                )
                discovered.append(self.registry.add_or_update(dev))
        except Exception as e:
            logger.debug(f"ADB device discovery error: {e}")

        return discovered
