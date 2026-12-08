#!/usr/bin/env bash
set -euo pipefail

REPO="https://raw.githubusercontent.com/FasterExE/WiFi-Manager/main"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

if [[ "${EUID}" -eq 0 ]]; then
  echo "Please run this installer as your normal user, without sudo."
  exit 1
fi

command -v curl >/dev/null 2>&1 || {
  echo "curl is required. Install it with: sudo apt install curl"
  exit 1
}

curl -fsSL "$REPO/wifi_manager.py" -o "$TMP_DIR/wifi_manager.py"
curl -fsSL "$REPO/install.sh" -o "$TMP_DIR/install.sh"
chmod +x "$TMP_DIR/install.sh"
bash "$TMP_DIR/install.sh" "$@"
