"""WiFi Screen Cast - Desktop Application Entry Point."""

import sys
import os

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.application import WiFiScreenCastApp


def main():
    """Main application entry point."""
    app = WiFiScreenCastApp(sys.argv)
    sys.exit(app.run())


if __name__ == "__main__":
    main()
