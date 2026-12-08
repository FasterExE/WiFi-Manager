#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -eq 0 ]]; then
  echo "Please run this uninstaller as your normal user, without sudo."
  exit 1
fi

rm -rf "$HOME/.local/share/wifi-manager"
rm -f "$HOME/.local/bin/wifi-manager"
rm -f "$HOME/.local/share/applications/com.fasterexe.WiFiManager.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
fi

echo "WiFi Manager has been removed."
echo "NetworkManager, saved Wi-Fi profiles, and other system settings were left untouched."
