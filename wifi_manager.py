#!/usr/bin/env python3
"""WiFi Manager — a small GTK4/Libadwaita front-end for NetworkManager."""

import subprocess
import threading
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

APP_ID = "com.fasterexe.WiFiManager"
APP_NAME = "WiFi Manager"
VERSION = "1.0.0"
DEVELOPER = "Ilyass Najhi"
WEBSITE = "https://github.com/FasterExE/WiFi-Manager"


def command(args, timeout=30):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)


def split_nmcli(line):
    fields, current, escaped = [], [], False
    for char in line:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
    if escaped:
        current.append("\\")
    fields.append("".join(current))
    return fields


class WiFiManager(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.connect("activate", self.on_activate)
        self.networks = []
        self.scan_in_progress = False

    def on_activate(self, app):
        self.window = Adw.ApplicationWindow(application=app)
        self.window.set_title(APP_NAME)
        self.window.set_default_size(560, 680)

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Gtk.Label(label=APP_NAME))

        about_button = Gtk.Button.new_from_icon_name("help-about-symbolic")
        about_button.set_tooltip_text("About WiFi Manager")
        about_button.connect("clicked", self.show_about)
        header.pack_end(about_button)

        self.refresh_button = Gtk.Button.new_from_icon_name("view-refresh-symbolic")
        self.refresh_button.set_tooltip_text("Refresh networks")
        self.refresh_button.connect("clicked", self.refresh_networks)
        header.pack_start(self.refresh_button)
        toolbar.add_top_bar(header)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        content.set_margin_top(18)
        content.set_margin_bottom(16)
        content.set_margin_start(18)
        content.set_margin_end(18)

        intro = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        title = Gtk.Label(label="Available networks")
        title.add_css_class("title-2")
        title.set_xalign(0)
        intro.append(title)
        self.status = Gtk.Label(label="Preparing Wi-Fi scan…")
        self.status.set_xalign(0)
        self.status.add_css_class("dim-label")
        intro.append(self.status)
        content.append(intro)

        self.spinner = Gtk.Spinner()
        self.spinner.set_halign(Gtk.Align.CENTER)
        content.append(self.spinner)

        self.scroller = Gtk.ScrolledWindow()
        self.scroller.set_vexpand(True)
        self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.listbox.add_css_class("boxed-list")
        self.scroller.set_child(self.listbox)
        content.append(self.scroller)

        connection_group = Adw.PreferencesGroup()
        connection_group.set_title("Connection")
        self.connection_row = Adw.ActionRow()
        self.connection_row.set_title("Wi-Fi status")
        self.connection_row.set_subtitle("Checking NetworkManager…")
        self.connection_row.add_prefix(Gtk.Image.new_from_icon_name("network-wireless-symbolic"))
        self.disconnect_button = Gtk.Button(label="Disconnect")
        self.disconnect_button.set_valign(Gtk.Align.CENTER)
        self.disconnect_button.connect("clicked", self.disconnect_wifi)
        self.connection_row.add_suffix(self.disconnect_button)
        connection_group.add(self.connection_row)
        content.append(connection_group)

        toolbar.set_content(content)
        self.window.set_content(toolbar)
        self.window.present()
        self.refresh_networks()
        self.update_connection()

    def show_about(self, *_):
        about = Adw.AboutWindow(
            transient_for=self.window,
            application_name=APP_NAME,
            application_icon="network-wireless",
            developer_name=DEVELOPER,
            version=VERSION,
            comments="A simple native GNOME interface for managing Wi-Fi networks with NetworkManager.",
            website=WEBSITE,
            issue_url=WEBSITE + "/issues",
            license_type=Gtk.License.MIT,
        )
        about.add_credit_section("Created by", [DEVELOPER])
        about.present()

    def background(self, function, callback):
        def worker():
            try:
                result = function()
            except Exception as error:
                result = error
            GLib.idle_add(callback, result)
        threading.Thread(target=worker, daemon=True).start()

    def get_saved_profiles(self):
        result = command(["nmcli", "-t", "--escape", "yes", "-f", "NAME,TYPE", "connection", "show"])
        profiles = {}
        for line in result.stdout.splitlines():
            fields = split_nmcli(line)
            if len(fields) < 2 or fields[1] != "802-11-wireless":
                continue
            name = fields[0]
            detail = command(["nmcli", "-g", "802-11-wireless.ssid", "connection", "show", "id", name])
            ssid = detail.stdout.strip()
            if detail.returncode == 0 and ssid:
                profiles.setdefault(ssid, []).append(name)
        return profiles

    def scan(self):
        result = command(["nmcli", "-t", "--escape", "yes", "-f", "IN-USE,SSID,SECURITY,SIGNAL", "device", "wifi", "list", "--rescan", "yes"], timeout=40)
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or "Wi-Fi scan failed")
        profiles = self.get_saved_profiles()
        networks = {}
        for line in result.stdout.splitlines():
            fields = split_nmcli(line)
            if len(fields) < 4:
                continue
            active, ssid, security, signal = fields[:4]
            if not ssid:
                continue
            try:
                signal = int(signal)
            except ValueError:
                signal = 0
            item = {"ssid": ssid, "security": security or "Open network", "signal": signal,
                    "active": active == "*", "saved": profiles.get(ssid, [])}
            if ssid not in networks or signal > networks[ssid]["signal"]:
                networks[ssid] = item
        return sorted(networks.values(), key=lambda n: (not n["active"], -n["signal"], n["ssid"].casefold()))

    def refresh_networks(self, *_):
        if self.scan_in_progress:
            return
        self.scan_in_progress = True
        self.refresh_button.set_sensitive(False)
        self.spinner.start()
        self.status.set_text("Scanning nearby Wi-Fi networks…")
        while child := self.listbox.get_first_child():
            self.listbox.remove(child)
        self.background(self.scan, self.show_networks)

    def show_networks(self, result):
        self.scan_in_progress = False
        self.refresh_button.set_sensitive(True)
        self.spinner.stop()
        if isinstance(result, Exception):
            self.status.set_text(f"Could not scan: {result}")
            return GLib.SOURCE_REMOVE
        self.networks = result
        self.status.set_text(f"{len(result)} network(s) found")
        if not result:
            empty = Adw.StatusPage()
            empty.set_icon_name("network-wireless-offline-symbolic")
            empty.set_title("No networks found")
            empty.set_description("Try refreshing or check that Wi-Fi is enabled.")
            self.listbox.append(empty)
        for network in result:
            self.add_network_row(network)
        return GLib.SOURCE_REMOVE

    def add_network_row(self, network):
        row = Adw.ActionRow()
        row.set_title(network["ssid"])
        security = network["security"] if network["security"] not in ("--", "") else "Open network"
        state = "Connected" if network["active"] else ("Saved · " if network["saved"] else "")
        row.set_subtitle(f"{state}{security} · Signal {network['signal']}%")
        icon = "network-wireless-signal-excellent-symbolic" if network["signal"] >= 75 else \
               "network-wireless-signal-good-symbolic" if network["signal"] >= 45 else \
               "network-wireless-signal-ok-symbolic" if network["signal"] >= 20 else \
               "network-wireless-signal-weak-symbolic"
        row.add_prefix(Gtk.Image.new_from_icon_name(icon))
        if network["active"]:
            badge = Gtk.Label(label="Connected")
            badge.add_css_class("success")
            row.add_suffix(badge)
        else:
            button = Gtk.Button(label="Connect")
            button.add_css_class("suggested-action")
            button.set_valign(Gtk.Align.CENTER)
            button.connect("clicked", self.connect_network, network)
            row.add_suffix(button)
        self.listbox.append(row)

    def connect_network(self, _button, network):
        ssid = network["ssid"]
        if network["saved"]:
            self.status.set_text(f"Connecting to {ssid}…")
            self.background(lambda: command(["nmcli", "connection", "up", "id", network["saved"][0]], timeout=40),
                            lambda result: self.connection_finished(result, ssid))
        elif network["security"] in ("", "--"):
            self.status.set_text(f"Connecting to {ssid}…")
            self.background(lambda: command(["nmcli", "device", "wifi", "connect", ssid], timeout=40),
                            lambda result: self.connection_finished(result, ssid))
        else:
            self.ask_password(ssid)

    def ask_password(self, ssid):
        dialog = Adw.MessageDialog.new(self.window, "Wi-Fi password", f"Enter the password for {ssid}")
        entry = Gtk.PasswordEntry()
        entry.set_show_peek_icon(True)
        entry.set_placeholder_text("Password")
        entry.set_activates_default(True)
        dialog.set_extra_child(entry)
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("connect", "Connect")
        dialog.set_default_response("connect")
        dialog.set_close_response("cancel")
        dialog.set_response_appearance("connect", Adw.ResponseAppearance.SUGGESTED)
        def on_response(_dialog, response):
            if response == "connect":
                password = entry.get_text()
                if not password:
                    self.status.set_text("Password cannot be empty.")
                    return
                self.status.set_text(f"Connecting to {ssid}…")
                self.background(lambda: command(["nmcli", "device", "wifi", "connect", ssid, "password", password], timeout=40),
                                lambda result: self.connection_finished(result, ssid))
            dialog.close()
        dialog.connect("response", on_response)
        dialog.present()

    def connection_finished(self, result, ssid):
        if isinstance(result, Exception):
            self.status.set_text(f"Connection error: {result}")
        elif result.returncode == 0:
            self.status.set_text(f"Connected to {ssid}")
        else:
            message = (result.stderr or result.stdout).strip()
            self.status.set_text(f"Connection failed: {message or 'Unknown NetworkManager error'}")
        self.update_connection()
        self.refresh_networks()
        return GLib.SOURCE_REMOVE

    def disconnect_wifi(self, *_):
        self.status.set_text("Disconnecting Wi-Fi…")
        def disconnect():
            result = command(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device", "status"])
            for line in result.stdout.splitlines():
                fields = split_nmcli(line)
                if len(fields) >= 3 and fields[1] == "wifi" and fields[2] == "connected":
                    return command(["nmcli", "device", "disconnect", fields[0]])
            raise RuntimeError("No connected Wi-Fi interface found")
        self.background(disconnect, self.disconnect_finished)

    def disconnect_finished(self, result):
        if isinstance(result, Exception):
            self.status.set_text(str(result))
        elif result.returncode == 0:
            self.status.set_text("Wi-Fi disconnected")
        else:
            self.status.set_text((result.stderr or "Could not disconnect").strip())
        self.update_connection()
        self.refresh_networks()
        return GLib.SOURCE_REMOVE

    def update_connection(self):
        def check():
            result = command(["nmcli", "-t", "-f", "TYPE,STATE,CONNECTION", "device", "status"])
            for line in result.stdout.splitlines():
                fields = split_nmcli(line)
                if len(fields) >= 3 and fields[0] == "wifi":
                    return fields
            return None
        self.background(check, self.show_connection)

    def show_connection(self, result):
        if isinstance(result, Exception) or not result:
            self.connection_row.set_subtitle("Wi-Fi device unavailable")
            self.disconnect_button.set_sensitive(False)
        elif result[1] == "connected":
            self.connection_row.set_subtitle(f"Connected to {result[2]}")
            self.disconnect_button.set_sensitive(True)
        else:
            self.connection_row.set_subtitle("Not connected")
            self.disconnect_button.set_sensitive(False)
        return GLib.SOURCE_REMOVE


if __name__ == "__main__":
    WiFiManager().run()
