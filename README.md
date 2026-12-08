# WiFi Manager

A lightweight native GNOME Wi-Fi manager built with **Python 3, GTK 4, Libadwaita, and NetworkManager**.

- Scan nearby wireless networks and view signal strength/security.
- Connect using an existing NetworkManager profile when available.
- Ask for a password only when connecting to a new secured network.
- Connect to open networks.
- View the current connection and disconnect.
- Native GNOME About window with developer and version information.

**Developer:** Ilyass Najhi  
**Version:** 1.0.0  
**License:** MIT

## Requirements

- Ubuntu or another Debian-based Linux distribution
- GNOME desktop (recommended)
- NetworkManager with `nmcli`
- Python 3, GTK 4, and Libadwaita introspection packages

## Quick install

Clone the repository and run the installer as your normal user (do not use `sudo` for the script):

```bash
git clone https://github.com/FasterExE/WiFi-Manager.git
cd WiFi-Manager
chmod +x install.sh
./install.sh
```

The installer uses `sudo` only for installing system dependencies. The application itself is installed under `~/.local`, so it does not need root privileges to launch.

Launch from the application menu by searching for **WiFi Manager**, or run:

```bash
wifi-manager
```

If the command is not found immediately after installation, refresh the current shell's PATH:

```bash
source ~/.profile
wifi-manager
```

## One-command install (after publishing the repository)

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/FasterExE/WiFi-Manager/main/install-remote.sh)
```

This downloads the app and installer into a temporary directory, installs the application for your user, and removes the temporary files afterward.

## Uninstall

From the cloned repository directory:

```bash
./uninstall.sh
```

Or use the remote uninstaller after publishing:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/FasterExE/WiFi-Manager/main/uninstall.sh)
```

Uninstalling removes only WiFi Manager's application files and launcher. It does **not** remove NetworkManager, saved Wi-Fi connections, or other system network settings.

## Development / run from source

Install the runtime dependencies:

```bash
sudo apt update
sudo apt install -y python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 network-manager
```

Run:

```bash
python3 wifi_manager.py
```

Check syntax:

```bash
python3 -m py_compile wifi_manager.py
```

## Troubleshooting

- **No networks appear:** make sure Wi-Fi is enabled (`nmcli radio wifi`) and the wireless device is managed by NetworkManager (`nmcli device status`).
- **Cannot connect:** inspect NetworkManager's status with `nmcli device status` and `journalctl -u NetworkManager --since today`.
- **Permission prompt:** desktop sessions normally authorize NetworkManager through polkit. Do not run the GUI with `sudo`.
- **Command not found:** run `source ~/.profile`, or log out and back in so `~/.local/bin` is added to PATH.

## Security notes

The app passes arguments directly to `nmcli` rather than invoking a shell. Wi-Fi passwords are handed to NetworkManager for the connection request; avoid launching the app from an untrusted environment. NetworkManager controls whether credentials are saved according to the system's connection settings.

## Contributing

Issues and pull requests are welcome. Please include your Ubuntu version, GNOME version, and relevant error output when reporting a bug.
