"""Windows packaging and build automation script for WiFi Screen Cast."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent


def build():
    """Execute PyInstaller build."""
    print("=" * 60)
    print("Building WiFi Screen Cast for Windows with PyInstaller...")
    print("=" * 60)

    spec_file = PROJECT_ROOT / "wifi_screen_cast.spec"
    if not spec_file.exists():
        print(f"Error: {spec_file} not found.")
        sys.exit(1)

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", str(spec_file)]
    print(f"Running command: {' '.join(cmd)}")
    
    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    if result.returncode != 0:
        print("\nBuild failed! Please check the PyInstaller output above.")
        sys.exit(result.returncode)

    dist_dir = PROJECT_ROOT / "dist" / "WiFiScreenCast"
    print("\n" + "=" * 60)
    print(f"Build succeeded! Binary located at:\n{dist_dir / 'WiFiScreenCast.exe'}")
    print("=" * 60)


if __name__ == "__main__":
    build()
