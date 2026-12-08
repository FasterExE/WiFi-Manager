#!/usr/bin/env bash
set -euo pipefail

APP_NAME="WiFi Manager"
APP_ID="com.fasterexe.WiFiManager"
VERSION="1.0.0"
SOURCE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$HOME/.local/share/wifi-manager"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"

if [[ "${EUID}" -eq 0 ]]; then
  echo "Please run this installer as your normal user, without sudo."
  exit 1
fi

if ! command -v apt-get >/dev/null 2>&1; then
  echo "This installer currently supports Ubuntu and Debian-based systems."
  exit 1
fi

if ! command -v nmcli >/dev/null 2>&1; then
  echo "Installing NetworkManager and GTK dependencies..."
  sudo apt-get update
  sudo apt-get install -y network-manager
else
  echo "Installing GTK4/Libadwaita Python dependencies..."
  sudo apt-get update
fi
sudo apt-get install -y python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 network-manager

mkdir -p "$APP_DIR" "$BIN_DIR" "$DESKTOP_DIR"
install -m 755 "$SOURCE_DIR/wifi_manager.py" "$APP_DIR/wifi_manager.py"

cat > "$BIN_DIR/wifi-manager" <<'EOF'
#!/usr/bin/env sh
exec /usr/bin/python3 "$HOME/.local/share/wifi-manager/wifi_manager.py" "$@"
EOF
chmod 755 "$BIN_DIR/wifi-manager"

cat > "$DESKTOP_DIR/$APP_ID.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=$APP_NAME
GenericName=Wireless Network Manager
Comment=Scan and connect to Wi-Fi networks
Exec=$BIN_DIR/wifi-manager
Icon=network-wireless
Terminal=false
Categories=Network;Settings;
StartupNotify=true
EOF
chmod 644 "$DESKTOP_DIR/$APP_ID.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
fi

if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
  PROFILE_LINE='export PATH="$HOME/.local/bin:$PATH"'
  touch "$HOME/.profile"
  grep -Fqx "$PROFILE_LINE" "$HOME/.profile" || printf '\n%s\n' "$PROFILE_LINE" >> "$HOME/.profile"
fi

echo
echo "$APP_NAME $VERSION installed successfully."
echo "Launch from the app menu, or run: $BIN_DIR/wifi-manager"
echo "If the command is not found in this terminal, run: source ~/.profile"
