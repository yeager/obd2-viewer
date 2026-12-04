"""Persistent advanced settings and their Adwaita dialog."""

import json
import os
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

_ = __import__("gettext").gettext

CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
SETTINGS_PATH = CONFIG_HOME / "obd2-viewer" / "settings.json"
DEFAULT_SETTINGS = {
    "dashboard_refresh_hz": 2,
    "logger_sample_ms": 500,
    "history_limit": 500,
    "connection_timeout_s": 30,
    "auto_reconnect": False,
}


def load_settings():
    try:
        saved = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        if not isinstance(saved, dict):
            saved = {}
        values = {**DEFAULT_SETTINGS, **saved}
    except (OSError, ValueError, TypeError):
        values = DEFAULT_SETTINGS.copy()
    for key, minimum, maximum in (
        ("dashboard_refresh_hz", 1, 10),
        ("logger_sample_ms", 100, 5000),
        ("history_limit", 20, 5000),
        ("connection_timeout_s", 5, 120),
    ):
        try:
            number = int(values[key])
        except (TypeError, ValueError, OverflowError):
            number = DEFAULT_SETTINGS[key]
        values[key] = min(maximum, max(minimum, number))
    if not isinstance(values.get("auto_reconnect"), bool):
        values["auto_reconnect"] = DEFAULT_SETTINGS["auto_reconnect"]
    return values


def save_settings(values):
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(json.dumps(values, indent=2), encoding="utf-8")


class AdvancedSettingsDialog(Adw.Dialog):
    def __init__(self, on_saved, **kwargs):
        super().__init__(**kwargs)
        self.set_title(_("Advanced Settings"))
        self.set_content_width(520)
        self.set_content_height(480)
        self._on_saved = on_saved
        values = load_settings()

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        close_button = Gtk.Button.new_from_icon_name("window-close-symbolic")
        close_button.set_tooltip_text(_("Close"))
        close_button.connect("clicked", lambda _button: self.close())
        header.pack_end(close_button)
        toolbar.add_top_bar(header)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        content.set_margin_top(18)
        content.set_margin_bottom(18)
        content.set_margin_start(18)
        content.set_margin_end(18)
        toolbar.set_content(content)

        group = Adw.PreferencesGroup(title=_("Diagnostics"))
        content.append(group)
        self._controls = {}
        self._add_spin_row(
            group, "dashboard_refresh_hz", _("Dashboard refresh rate"),
            _("Live gauges update frequency, in hertz."), 1, 10, 1, values["dashboard_refresh_hz"],
        )
        self._add_spin_row(
            group, "connection_timeout_s", _("Connection timeout"),
            _("Seconds to wait for an adapter connection."), 5, 120, 5, values["connection_timeout_s"],
        )
        reconnect = Adw.SwitchRow(title=_("Reconnect automatically"), subtitle=_("Retry the last adapter after an unexpected disconnect."))
        reconnect.set_active(values["auto_reconnect"])
        group.add(reconnect)
        self._controls["auto_reconnect"] = reconnect
        self._add_spin_row(
            group, "logger_sample_ms", _("Logger sample interval"),
            _("Time between sensor readings, in milliseconds."), 100, 5000, 100, values["logger_sample_ms"],
        )
        self._add_spin_row(
            group, "history_limit", _("Maximum scan history"),
            _("Number of diagnostic scans to keep on this computer."), 20, 5000, 20, values["history_limit"],
        )

        save_button = Gtk.Button(label=_("Save Settings"))
        save_button.add_css_class("suggested-action")
        save_button.set_halign(Gtk.Align.END)
        save_button.connect("clicked", self._save)
        content.append(save_button)
        self.set_child(toolbar)

    def _add_spin_row(self, group, key, title, subtitle, minimum, maximum, step, value):
        row = Adw.ActionRow(title=title, subtitle=subtitle)
        spin = Gtk.SpinButton.new_with_range(minimum, maximum, step)
        spin.set_value(value)
        spin.set_valign(Gtk.Align.CENTER)
        spin.set_numeric(True)
        row.add_suffix(spin)
        group.add(row)
        self._controls[key] = spin

    def _save(self, _button):
        values = {key: (control.get_active() if key == "auto_reconnect" else control.get_value_as_int())
                  for key, control in self._controls.items()}
        save_settings(values)
        self._on_saved(values)
        self.close()
