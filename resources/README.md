# External Binaries Directory

WiFi Screen Cast automatically detects `adb.exe` and `scrcpy.exe` if they are installed on your Windows system PATH or in standard SDK directories (e.g. `%LOCALAPPDATA%\Android\Sdk\platform-tools`).

Alternatively, you can bundle them directly with the application by placing:
- `resources/adb/adb.exe` (and related DLLs: `AdbWinApi.dll`, `AdbWinUsbApi.dll`)
- `resources/scrcpy/scrcpy.exe` (and `scrcpy-server`, SDL2 DLLs)

You can also specify custom executable paths directly in the application's **Settings** page.
