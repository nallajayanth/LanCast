"""Custom exceptions for WiFi Screen Cast application."""

class WiFiScreenCastError(Exception):
    """Base exception for WiFi Screen Cast."""
    pass

class NetworkError(WiFiScreenCastError):
    """Raised when network operations fail or interface cannot be detected."""
    pass

class NpcapUnavailableError(NetworkError):
    """Raised when Npcap is missing or packet capture driver is unavailable on Windows."""
    pass

class SubnetError(NetworkError):
    """Raised when the calculated subnet is invalid or too broad."""
    pass

class DiscoveryError(WiFiScreenCastError):
    """Raised when a discovery module fails unexpectedly."""
    pass

class ADBError(WiFiScreenCastError):
    """Raised when ADB commands or server communications fail."""
    pass

class ADBNotFoundError(ADBError):
    """Raised when ADB executable is not found in path or configured directory."""
    pass

class PairingError(ADBError):
    """Raised when Android wireless pairing fails."""
    pass

class ConnectionError(ADBError):
    """Raised when Android wireless connection fails."""
    pass

class ScrcpyError(WiFiScreenCastError):
    """Raised when scrcpy execution fails or crashes."""
    pass

class ScrcpyNotFoundError(ScrcpyError):
    """Raised when scrcpy executable is not found."""
    pass
