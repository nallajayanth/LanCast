"""Device classification and Android detection heuristics."""

import re
from typing import Optional, List, Tuple
from core.device_model import DeviceCategory, NetworkDevice, ServiceInfo
from utils.logger import get_logger

logger = get_logger("DeviceClassifier")


class DeviceClassifier:
    """Classifies devices based on mDNS services, vendor OUI, hostname, and metadata."""

    @classmethod
    def classify(cls, device: NetworkDevice) -> Tuple[DeviceCategory, float, bool, bool]:
        """
        Evaluate device signals.
        Returns (DeviceCategory, confidence, is_android, android_debugging_available).
        """
        category = DeviceCategory.UNKNOWN
        confidence = 0.3
        is_android = False
        android_debugging = False

        services = device.advertised_services
        service_types = [s.service_type for s in services]
        service_names = " ".join([s.name.lower() for s in services])
        hostname = (device.hostname or "").lower()
        vendor = (device.manufacturer or "").lower()
        upnp_type = str(device.open_service_metadata.get("upnp_device_type", "")).lower()

        # 1. Strongest signal: ADB TLS mDNS advertisement
        has_adb_pairing = any("_adb-tls-pairing" in st for st in service_types)
        has_adb_connect = any("_adb-tls-connect" in st for st in service_types)

        if has_adb_pairing or has_adb_connect:
            return DeviceCategory.MOBILE, 0.98, True, True

        # 2. Check mDNS Printers
        if any("_ipp." in st or "_printer." in st or "_pdl-datastream." in st for st in service_types) or "printer" in hostname or "printer" in upnp_type:
            return DeviceCategory.PRINTER, 0.95, False, False

        # 3. Check Smart TV / Cast / Media streamers
        if any("_googlecast." in st or "_androidtvremote2." in st for st in service_types) or "mediarenderer" in upnp_type:
            # Check if it's an Android TV / Google TV or Nest
            is_tv = any(k in hostname or k in service_names for k in ["tv", "bravia", "shield", "chromecast", "tizen", "webos"])
            return DeviceCategory.SMART_TV, 0.90, "android" in service_names or any("_androidtvremote2." in st for st in service_types), False

        if any("_airplay." in st for st in service_types):
            if any(k in hostname or k in service_names for k in ["tv", "appletv"]):
                return DeviceCategory.SMART_TV, 0.90, False, False
            elif any(k in hostname for k in ["macbook", "imac", "mac-pro", "mac-mini"]):
                return DeviceCategory.COMPUTER, 0.85, False, False

        # 4. Check IoT devices
        iot_keywords = ["espressif", "esp32", "esp8266", "sonos", "philips lighting", "hue", "shelly", "tuya", "tasmota", "amazon technologies", "echo", "alexa"]
        if any(k in vendor for k in iot_keywords) or any(k in hostname for k in ["esp-", "sonos", "hue-bridge", "echo-"]):
            return DeviceCategory.IOT, 0.88, False, False

        # 5. Check explicit Mobile / Android hostnames before generic gateway fallback
        # (handles mobile hotspots like "Gateway / Hotspot (realme 12x 5G)" or "POCO X6 5G")
        if "iphone" in hostname or "ipad" in hostname:
            return DeviceCategory.MOBILE, 0.92, False, False

        android_host_keywords = [
            "android", "pixel", "galaxy", "redmi", "poco", "realme", "oneplus",
            "oppo", "vivo", "iqoo", "xiaomi", "moto", "motorola", "nothing",
            "honor", "infinix", "tecno"
        ]
        if any(k in hostname for k in android_host_keywords):
            return DeviceCategory.MOBILE, 0.90, True, device.android_debugging_available

        # 6. Check Network Infrastructure (Routers, APs, Switches)
        net_keywords = ["cisco", "tp-link", "netgear", "ubiquiti", "unifi", "mikrotik", "aruba", "synology", "zyxel"]
        if (
            any(k in vendor for k in net_keywords)
            or any(k in hostname for k in ["router", "gateway", "accesspoint", "modem", "switch"])
            or "internetgatewaydevice" in upnp_type
        ):
            return DeviceCategory.NETWORK_DEVICE, 0.85, False, False

        # 7. Check Computers
        pc_keywords = ["desktop", "laptop", "pc", "windows", "linux", "thinkpad", "latitude", "macbook", "surface", "optiplex"]
        pc_vendors = ["dell", "lenovo", "asustek", "intel", "super micro", "vmware", "oracle virtualbox"]
        has_workstation = any("_workstation." in st or "_smb." in st for st in service_types)

        if has_workstation or any(k in hostname for k in pc_keywords):
            return DeviceCategory.COMPUTER, 0.85, False, False

        if any(k in vendor for k in pc_vendors):
            return DeviceCategory.COMPUTER, 0.70, False, False

        # 8. Check Mobile Vendors (Android and Apple)
        mobile_vendors = [
            "samsung", "xiaomi", "oneplus", "motorola", "google", "htc",
            "oppo", "vivo", "huawei", "realme", "honor", "nothing"
        ]
        if any(k in vendor for k in mobile_vendors):
            if "google" in vendor and ("home" in hostname or "nest" in hostname):
                return DeviceCategory.IOT, 0.80, False, False
            return DeviceCategory.MOBILE, 0.72, True, device.android_debugging_available

        if "apple" in vendor:
            if "iphone" in hostname or "ipad" in hostname:
                return DeviceCategory.MOBILE, 0.90, False, False
            if "watch" in hostname:
                return DeviceCategory.IOT, 0.85, False, False
            return DeviceCategory.COMPUTER, 0.50, False, False

        # Preserve explicit Android flag (e.g. from ADB or manual connect)
        if device.is_android:
            return DeviceCategory.MOBILE, 0.90, True, device.android_debugging_available

        # Default fallback
        return category, confidence, is_android, android_debugging

    @classmethod
    def apply_classification(cls, device: NetworkDevice) -> None:
        """Classify and mutate device attributes directly."""
        cat, conf, is_and, adb_avail = cls.classify(device)
        device.device_category = cat
        device.confidence = conf
        if is_and:
            device.is_android = True
        if adb_avail:
            device.android_debugging_available = True
