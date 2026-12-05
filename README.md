# LanCast 📡📱

**LanCast** (WiFi Screen Cast) is a production-quality Windows desktop application engineered for seamless local network device discovery and high-performance wireless Android screen mirroring with full mouse, touch, and keyboard control.

---

## 🌟 Key Features

1. **Automatic Network Interface Detection**
   - Automatically detects active Wi-Fi and Ethernet adapters, IP address, subnet mask, CIDR prefix, and gateway.
   - Prevents scanning unintended virtual machine (VMware, VirtualBox, WSL) or VPN interfaces.
   - Allows manual interface selection when multiple adapters are present.

2. **Multi-Source Local Network Discovery**
   - **Layer 2 ARP Discovery:** High-speed broadcast ARP scanning via Scapy, with automatic **Windows native `SendARP` (`iphlpapi.dll`)** fallback when Npcap is not installed.
   - **mDNS Service Discovery:** Multicast DNS via Zeroconf detecting Google Cast (`_googlecast`), Apple AirPlay (`_airplay`), Network Printers (`_ipp`), Companion devices, and Android Wireless Debugging (`_adb-tls-pairing`, `_adb-tls-connect`).
   - **SSDP / UPnP Discovery:** Discovers Smart TVs, routers, and media renderers with friendly XML metadata.
   - **Windows Neighbor Cache:** Reads OS neighbor entries (`Get-NetNeighbor` and `arp -a`) without requiring external packet capture drivers.
   - **Reverse DNS & NetBIOS Name Resolution:** Multi-threaded parallel hostname and NetBIOS (`UDP/137`) lookups with short timeouts to prevent UI blocking.
   - **Offline OUI Vendor & Privacy Detection:** Built-in IEEE MAC vendor lookup plus automatic detection of **Randomized / Private Wi-Fi MACs**.

3. **Intelligent Device Classification & Merging**
   - Correlates discoveries by hardware MAC address (primary) or validated IP.
   - Avoids duplicate device entries across multiple discovery sources.
   - Categorizes devices into **Mobile**, **Computer**, **Smart TV**, **Printer**, **IoT**, **Network Device**, and **Unknown** with confidence scoring.

4. **Android Wireless Debugging & Pairing (Android 11+)**
   - Detects Android devices advertising wireless debugging services (`_adb-tls-pairing`, `_adb-tls-connect`).
   - Built-in Pairing Dialog: enter port and 6-digit code shown in *Developer Options → Wireless Debugging*.
   - Never exposes sensitive pairing credentials in logs.
   - Direct IP connection bar for manual connectivity to any Android device.

5. **Wireless Screen Mirroring (scrcpy)**
   - Leverages the official Genymobile `scrcpy` engine for ultra-low latency, 60fps streaming.
   - Full keyboard and mouse interaction: click to touch, drag to swipe, right-click to go back, middle-click for home.
   - Multi-session isolation: each connected device runs as an independent managed process.
   - Configurable stream parameters: video bitrate (2M–24M), resolution (720p–4K), frame rate (30–120fps), stay-awake, and screen-off modes.

6. **Modern Dark-Mode Desktop UI (PySide6)**
   - Dark modern dashboard with stat cards, real-time progress bar, responsive cards grid, search, and category filters.
   - Clean architecture: zero UI thread freezing; all network and subprocess operations run on asynchronous `QThread` workers.
   - Robust cleanup: terminates all child processes and workers upon application shutdown.

---

## 🛠 Technology Stack

- **Language:** Python 3.11+
- **Desktop UI:** PySide6 (Qt for Python 6)
- **System & Network Interfaces:** `psutil`, `socket`, `ipaddress`
- **ARP Scanning:** `scapy`
- **mDNS Discovery:** `zeroconf`
- **Android Communication:** Android Debug Bridge (`adb`)
- **Screen Mirroring Engine:** `scrcpy`
- **Testing:** `pytest`
- **Packaging:** `pyinstaller`

---

## 📁 Project Architecture

```
wifi_screen_cast/
├── main.py                     # Main application entry point
├── requirements.txt            # Python dependencies
├── wifi_screen_cast.spec       # PyInstaller packaging specification
├── build_windows.py            # Windows build automation script
├── README.md                   # Full documentation and guide
│
├── app/
│   ├── application.py          # Application bootstrap & dependency injection
│   └── config.py               # Application configuration dataclass
│
├── core/
│   ├── device_model.py         # NetworkDevice, ServiceInfo, status enums
│   ├── device_registry.py      # Thread-safe in-memory device repository
│   ├── device_classifier.py    # Multi-signal categorization heuristics
│   ├── device_merger.py        # Entity deduplication & record reconciliation
│   ├── scan_state.py           # Scan phases & progress representations
│   └── exceptions.py           # Domain exceptions
│
├── discovery/
│   ├── interface_detector.py   # Active network adapter & Wi-Fi detection
│   ├── subnet_detector.py      # Subnet calculation & scan boundary validator
│   ├── arp_scanner.py          # Layer 2 Scapy ARP scanner with Npcap fallback
│   ├── mdns_scanner.py         # Zeroconf mDNS service listener
│   ├── neighbor_scanner.py     # Windows Get-NetNeighbor & arp table parser
│   ├── hostname_resolver.py    # Parallel reverse DNS resolver
│   ├── vendor_lookup.py        # Offline MAC OUI manufacturer lookup
│   └── discovery_coordinator.py# Central coordinator orchestrating all discovery
│
├── services/
│   ├── adb_service.py          # Safe ADB CLI wrapper (version, pair, connect)
│   ├── pairing_service.py      # Wireless pairing workflow orchestrator
│   ├── connection_service.py   # Wireless connection & authorization manager
│   ├── mirror_service.py       # Scrcpy screen mirroring process controller
│   └── process_manager.py      # Process lifecycle tracking & clean exit handler
│
├── workers/
│   ├── network_scan_worker.py  # QThread worker for non-blocking network scans
│   └── connection_worker.py    # QThread worker for ADB pair/connect operations
│
├── ui/
│   ├── main_window.py          # Top-level window, sidebar navigation, events
│   ├── dashboard.py            # Main dashboard overview & stats
│   ├── network_devices_page.py # Filterable/searchable device grid
│   ├── android_devices_page.py # Android pairing & mirroring view
│   ├── mirror_window.py        # Active mirroring session manager
│   ├── settings_page.py        # Interface, timeouts, ADB/scrcpy configuration
│   ├── about_page.py           # Version and component licensing information
│   ├── pairing_dialog.py       # Step-by-step wireless pairing modal
│   ├── device_details_page.py  # Comprehensive device attribute inspector
│   ├── components/
│   │   ├── device_card.py      # Interactive device card widget
│   │   ├── scan_progress.py    # Scan progress bar & cancellation control
│   │   └── status_badge.py     # Color-coded status pills
│   └── styles/
│       └── theme.qss           # Modern dark-mode stylesheet
│
├── utils/
│   ├── logger.py               # Rotating logging to console and disk
│   ├── config_manager.py       # JSON configuration file persistence
│   ├── network_utils.py        # MAC/IP normalization & Npcap checker
│   └── path_utils.py           # Asset path resolution for dev & PyInstaller
│
├── data/
│   └── oui_database/
│       └── ouis.json           # Offline IEEE MAC vendor database
│
├── resources/
│   ├── adb/                    # Optional bundled adb.exe
│   ├── scrcpy/                 # Optional bundled scrcpy.exe
│   └── LICENSE_NOTICES.md      # Third-party licensing notices
│
└── tests/
    ├── test_device_model.py
    ├── test_device_merger.py
    ├── test_device_classifier.py
    ├── test_subnet_detector.py
    ├── test_arp_scanner.py
    ├── test_neighbor_scanner.py
    ├── test_mdns_scanner.py
    ├── test_adb_service.py
    ├── test_connection_service.py
    ├── test_config_manager.py
    └── test_process_manager.py
```

---

## 🚀 Installation & Setup

### 1. Prerequisites
- **Python 3.11 or 3.12+**
- **Windows 10 / 11**

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Optional Driver for Layer 2 ARP Scanning (Npcap)
- For raw packet ARP discovery via Scapy, install [Npcap for Windows](https://npcap.com/) (select *"Install Npcap in WinPcap API-compatible Mode"*).
- *Note:* If Npcap is not installed, the application automatically falls back to **Windows Neighbor Table Cache (`Get-NetNeighbor` / `arp -a`)** and **mDNS Zeroconf** discovery without crashing.

### 4. ADB & Scrcpy
- **ADB:** Install the [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) and ensure `adb.exe` is in your system PATH, or place `adb.exe` in `resources/adb/`, or configure its path in the **Settings** page.
- **scrcpy:** Download the latest Windows release of [scrcpy](https://github.com/Genymobile/scrcpy/releases), extract it, and either place `scrcpy.exe` (with its DLLs) in `resources/scrcpy/`, add it to your PATH, or configure its path in **Settings**.

---

## 💻 Running the Application

To launch the desktop interface:
```bash
python main.py
```

---

## 📱 How to Pair & Mirror an Android Device Wirelessly

### Android 11, 12, 13, 14, 15+
1. Ensure your PC and Android phone are connected to the **same Wi-Fi network**.
2. On your phone:
   - Go to **Settings → Developer Options**.
   - Enable **Wireless debugging**.
   - Tap **Pair device with pairing code**.
   - A dialog will show an **IP address**, **Port**, and **6-digit Wi-Fi pairing code**.
3. In **WiFi Screen Cast**:
   - In the **Android Devices** tab, locate your phone (or use the **Direct IP Connect** bar).
   - Click **🔑 Pair Device...**.
   - Enter the displayed **Port** and **6-digit code**, then click **Pair Device**.
4. Once paired, click **Connect**.
5. When connected, click **📱 Cast Screen** to launch the wireless mirror window!

### Keyboard & Mouse Shortcuts in Mirror Window
- **Left-Click & Drag:** Touch, swipe, and scroll.
- **Right-Click:** Back button (turns screen on if asleep).
- **Middle-Click:** Home button.
- **Ctrl + F / Alt + F:** Toggle fullscreen.
- **Ctrl + S:** Open App Switcher / Recent applications.
- **Ctrl + P:** Power button toggle.
- **Keyboard Typing:** Types directly into Android inputs with full clipboard support.

---

## 🧪 Running Automated Tests

Run the complete test suite with pytest:
```bash
pytest -v
```

All 33 unit tests execute across:
- Device model creation and serialization
- Duplicate detection & MAC conflict reconciliation
- Multi-signal device classification & Android identification
- Subnet calculations & RFC 1918 scan bounds
- Scapy ARP response parsing & Npcap fallback handling
- Windows PowerShell neighbor table parsing
- Zeroconf mDNS advertisement parsing
- ADB device list parsing & pairing code safety
- Connection state transitions & authorization verification
- Configuration loading, persistence, and schema defaults
- Process manager subprocess registration and clean termination

---

## 📦 Building Standalone Windows Executable

To compile a standalone Windows `.exe` using PyInstaller:
```bash
python build_windows.py
```
The resulting executable will be created in:
```
dist/WiFiScreenCast/WiFiScreenCast.exe
```

---

## 🔒 Security & Privacy

- **Local Scope Only:** Only scans the local private RFC 1918 subnet assigned to the selected interface. Never performs wide Internet scanning.
- **No Unrestricted Port Scanning:** Discovery uses standard ARP, mDNS, and neighbor tables rather than noisy TCP port scans.
- **Pairing Code Security:** 6-digit wireless pairing codes are never written to logs or persisted to disk.
- **Explicit Authorization:** Mirroring and ADB commands require explicit Android authorization on the device.

---

## 📄 License

This project is licensed under the MIT License. See [resources/LICENSE_NOTICES.md](file:///d:/Trail_Projects_to_hack/all_wifi_connected_devices_list/resources/LICENSE_NOTICES.md) for third-party component licenses.
