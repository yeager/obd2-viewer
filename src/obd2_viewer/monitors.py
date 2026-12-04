"""Readiness and Mode 06 on-board monitor results."""

import gettext
import threading

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

_ = gettext.gettext


class MonitorPage(Gtk.Box):
    def __init__(self, obd_connection):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._obd = obd_connection
        self.set_margin_top(12)
        self.set_margin_bottom(12)
        self.set_margin_start(12)
        self.set_margin_end(12)

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.append(controls)
        button = Gtk.Button(label=_("Read Readiness & Monitors"))
        button.add_css_class("suggested-action")
        button.connect("clicked", self._read)
        controls.append(button)
        self._status = Gtk.Label(xalign=0)
        self._status.add_css_class("dim-label")
        self._status.set_hexpand(True)
        controls.append(self._status)

        scroll = Gtk.ScrolledWindow(vexpand=True)
        self.append(scroll)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        content.set_margin_top(8)
        content.set_margin_bottom(8)
        scroll.set_child(content)
        readiness = Adw.PreferencesGroup(title=_("Readiness"))
        content.append(readiness)
        self._readiness_row = Adw.ActionRow(title=_("Drive-cycle readiness"), subtitle=_("Not read"))
        readiness.add(self._readiness_row)
        mode06 = Adw.PreferencesGroup(title=_("Mode 06 On-board Monitor Tests"))
        content.append(mode06)
        mode06.add(Adw.ActionRow(title=_("Availability varies by vehicle and adapter"), subtitle=_("Mode 06 data is experimental in python-obd and generally requires a CAN connection.")))
        self._results = Gtk.ListBox()
        self._results.set_selection_mode(Gtk.SelectionMode.NONE)
        self._results.add_css_class("boxed-list")
        mode06.add(self._results)

    def set_demo_mode(self, active):
        while child := self._results.get_first_child():
            self._results.remove(child)
        if active:
            self._readiness_row.set_subtitle(_("Misfire: ready · Fuel: ready · Catalyst: not ready"))
            for title, value in (
                (_("Catalyst monitor"), _("Passed · within limits")),
                (_("Oxygen sensor monitor"), _("Passed · within limits")),
                (_("EVAP monitor"), _("Incomplete · example result")),
            ):
                self._results.append(Adw.ActionRow(title=title, subtitle=value))
            self._status.set_text(_("Demo sample data"))
        else:
            self._readiness_row.set_subtitle(_("Not read"))
            self._status.set_text("")

    def _read(self, _button):
        if not self._obd.is_connected:
            self._status.set_text(_("Not connected"))
            return
        self._status.set_text(_("Reading monitor data…"))
        threading.Thread(target=self._read_worker, daemon=True).start()

    def _read_worker(self):
        try:
            import obd
        except ImportError:
            GLib.idle_add(self._status.set_text, _("python-obd is not installed"))
            return
        readiness = None
        results = []
        try:
            command = obd.commands["STATUS_DRIVE_CYCLE"]
            response = self._obd.query(command)
            if response and not response.is_null():
                readiness = str(response.value)
        except Exception:
            pass
        try:
            supported = self._obd.supported_commands() or []
            for command in supported:
                name = str(getattr(command, "name", command))
                # MIDS_* commands only return supported-monitor bitmaps. The
                # actual Mode 06 test results are exposed as MONITOR_* commands.
                if name.startswith("MONITOR_"):
                    response = self._obd.query(command)
                    if response and not response.is_null():
                        results.append((name, str(response.value)))
        except Exception:
            pass
        GLib.idle_add(self._display, readiness, results)

    def _display(self, readiness, results):
        self._readiness_row.set_subtitle(readiness or _("Not supported or no response"))
        while child := self._results.get_first_child():
            self._results.remove(child)
        for title, value in results:
            self._results.append(Adw.ActionRow(title=title, subtitle=value))
        self._status.set_text(_("Monitor data read") if readiness or results else _("No monitor data available"))
        return GLib.SOURCE_REMOVE
