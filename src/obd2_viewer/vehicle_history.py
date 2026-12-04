"""Local vehicle garage and persistent diagnostic scan history."""

import json
import os
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

from .settings import load_settings

_ = __import__("gettext").gettext

DATA_HOME = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
DB_PATH = DATA_HOME / "obd2-viewer" / "history.sqlite3"


class VehicleHistoryStore:
    def __init__(self, path=DB_PATH):
        self.path = Path(path)
        self._lock = threading.Lock()
        self._initialize()

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self):
        with self._lock, self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS vehicles (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    vin TEXT NOT NULL DEFAULT '',
                    make TEXT NOT NULL DEFAULT '',
                    model TEXT NOT NULL DEFAULT '',
                    year TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    last_used_at TEXT NOT NULL
                );
                CREATE UNIQUE INDEX IF NOT EXISTS vehicles_vin_unique
                    ON vehicles(vin) WHERE vin <> '';
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY,
                    vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE SET NULL,
                    vehicle_name TEXT NOT NULL,
                    vehicle_vin TEXT NOT NULL DEFAULT '',
                    scan_type TEXT NOT NULL,
                    scanned_at TEXT NOT NULL,
                    codes_json TEXT NOT NULL
                );
            """)

    @staticmethod
    def _vehicle_dict(row):
        return dict(row) if row else None

    def save_vehicle(self, name, vin="", make="", model="", year=""):
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        vin = vin.strip().upper()
        with self._lock, self._connect() as db:
            row = db.execute("SELECT id, created_at FROM vehicles WHERE vin = ?", (vin,)).fetchone() if vin else None
            if row:
                db.execute("""UPDATE vehicles SET name=?, make=?, model=?, year=?, last_used_at=?
                              WHERE id=?""", (name.strip(), make.strip(), model.strip(), year.strip(), now, row["id"]))
                vehicle_id = row["id"]
            else:
                cursor = db.execute("""INSERT INTO vehicles(name, vin, make, model, year, created_at, last_used_at)
                                       VALUES(?, ?, ?, ?, ?, ?, ?)""",
                                    (name.strip(), vin, make.strip(), model.strip(), year.strip(), now, now))
                vehicle_id = cursor.lastrowid
            result = db.execute("SELECT * FROM vehicles WHERE id=?", (vehicle_id,)).fetchone()
            return self._vehicle_dict(result)

    def list_vehicles(self):
        with self._connect() as db:
            return [dict(row) for row in db.execute(
                "SELECT * FROM vehicles ORDER BY last_used_at DESC, id DESC"
            )]

    def mark_used(self, vehicle_id):
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._lock, self._connect() as db:
            db.execute("UPDATE vehicles SET last_used_at=? WHERE id=?", (now, vehicle_id))
            return self._vehicle_dict(db.execute("SELECT * FROM vehicles WHERE id=?", (vehicle_id,)).fetchone())

    def most_recent_vehicle(self):
        with self._connect() as db:
            return self._vehicle_dict(db.execute(
                "SELECT * FROM vehicles ORDER BY last_used_at DESC, id DESC LIMIT 1"
            ).fetchone())

    def record_scan(self, vehicle, scan_type, dtcs):
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        vehicle_id = vehicle.get("id") if vehicle else None
        vehicle_name = (vehicle.get("name") if vehicle else None) or _("Unassigned vehicle")
        vehicle_vin = (vehicle.get("vin") if vehicle else "") or ""
        codes = [{"code": code, "description": desc, "severity": severity}
                 for code, desc, severity in dtcs]
        limit = load_settings()["history_limit"]
        with self._lock, self._connect() as db:
            db.execute("""INSERT INTO scans(vehicle_id, vehicle_name, vehicle_vin, scan_type, scanned_at, codes_json)
                          VALUES(?, ?, ?, ?, ?, ?)""",
                       (vehicle_id, vehicle_name, vehicle_vin, scan_type, now,
                        json.dumps(codes, ensure_ascii=False)))
            db.execute("DELETE FROM scans WHERE id NOT IN (SELECT id FROM scans ORDER BY id DESC LIMIT ?)",
                       (limit,))

    def list_scans(self):
        limit = load_settings()["history_limit"]
        with self._connect() as db:
            return [dict(row) for row in db.execute(
                "SELECT * FROM scans ORDER BY id DESC LIMIT ?", (limit,)
            )]

    def compare_latest_scans(self, vehicle_id):
        with self._connect() as db:
            latest = db.execute(
                "SELECT scan_type FROM scans WHERE vehicle_id=? ORDER BY id DESC LIMIT 1",
                (vehicle_id,),
            ).fetchone()
            if not latest:
                return None
            scans = db.execute(
                "SELECT codes_json FROM scans WHERE vehicle_id=? AND scan_type=? ORDER BY id DESC LIMIT 2",
                (vehicle_id, latest["scan_type"]),
            ).fetchall()
        if len(scans) < 2:
            return None
        current = {item["code"]: item for item in json.loads(scans[0]["codes_json"])}
        previous = {item["code"]: item for item in json.loads(scans[1]["codes_json"])}
        return {
            "new": sorted(current.keys() - previous.keys()),
            "persistent": sorted(current.keys() & previous.keys()),
            "resolved": sorted(previous.keys() - current.keys()),
        }


class VehicleHistoryPage(Gtk.Box):
    def __init__(self, obd_connection):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._obd = obd_connection
        self._store = VehicleHistoryStore()
        self._vehicles = {}
        self.set_margin_top(12)
        self.set_margin_bottom(12)
        self.set_margin_start(12)
        self.set_margin_end(12)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.append(toolbar)
        save_button = Gtk.Button(label=_("Save Connected Vehicle"))
        save_button.add_css_class("suggested-action")
        save_button.connect("clicked", self._read_connected_vehicle)
        toolbar.append(save_button)
        self._active_label = Gtk.Label(xalign=0)
        self._active_label.add_css_class("dim-label")
        self._active_label.set_hexpand(True)
        toolbar.append(self._active_label)
        refresh_button = Gtk.Button.new_from_icon_name("view-refresh-symbolic")
        refresh_button.set_tooltip_text(_("Refresh history"))
        refresh_button.connect("clicked", lambda _button: self.refresh())
        toolbar.append(refresh_button)

        scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        self.append(scroll)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        content.set_margin_top(8)
        content.set_margin_bottom(8)
        content.set_margin_start(8)
        content.set_margin_end(8)
        scroll.set_child(content)

        vehicles_group = Adw.PreferencesGroup(title=_("Saved Vehicles"))
        content.append(vehicles_group)
        self._vehicle_list = Gtk.ListBox()
        self._vehicle_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self._vehicle_list.add_css_class("boxed-list")
        vehicles_group.add(self._vehicle_list)

        scans_group = Adw.PreferencesGroup(title=_("Diagnostic History"))
        content.append(scans_group)
        self._scan_list = Gtk.ListBox()
        self._scan_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self._scan_list.add_css_class("boxed-list")
        scans_group.add(self._scan_list)

        self._comparison_group = Adw.PreferencesGroup(title=_("Latest Scan Comparison"))
        content.append(self._comparison_group)
        self._comparison_list = Gtk.ListBox()
        self._comparison_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self._comparison_list.add_css_class("boxed-list")
        self._comparison_group.add(self._comparison_list)

        self._obd.connect("history-updated", self._on_history_updated)
        if self._obd.current_vehicle is None:
            self._obd.current_vehicle = self._store.most_recent_vehicle()
        self.refresh()

    def _render_comparison(self, vehicle):
        self._clear_list(self._comparison_list)
        if not vehicle:
            self._comparison_list.append(Adw.ActionRow(title=_("Select a saved vehicle to compare scans.")))
            return
        comparison = self._store.compare_latest_scans(vehicle["id"])
        if comparison is None:
            self._comparison_list.append(Adw.ActionRow(title=_("A vehicle needs at least two scans for comparison.")))
            return
        for key, title in (("new", _("New codes")), ("persistent", _("Persistent codes")), ("resolved", _("Resolved codes"))):
            values = ", ".join(comparison[key]) or _("None")
            self._comparison_list.append(Adw.ActionRow(title=title, subtitle=values))

    def _on_history_updated(self, *_args):
        self.refresh()

    def _read_connected_vehicle(self, _button):
        if self._obd.demo_mode:
            self._active_label.set_text(_("Vehicle saving is unavailable in demo mode."))
            return
        if not self._obd.is_connected:
            self._active_label.set_text(_("Connect to a vehicle before saving it."))
            return
        self._active_label.set_text(_("Reading VIN…"))
        threading.Thread(target=self._read_vin, daemon=True).start()

    def _read_vin(self):
        try:
            import obd
            response = self._obd.query(obd.commands["VIN"])
            vin = "" if not response or response.is_null() else str(response.value).strip()
            GLib.idle_add(self._show_vehicle_form, vin)
        except Exception as error:
            GLib.idle_add(self._active_label.set_text, _("Could not read VIN: %s") % error)

    def _show_vehicle_form(self, vin):
        dialog = Adw.Dialog()
        dialog.set_title(_("Save Vehicle"))
        dialog.set_content_width(500)
        dialog.set_content_height(500)
        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        close_button = Gtk.Button.new_from_icon_name("window-close-symbolic")
        close_button.set_tooltip_text(_("Close"))
        close_button.connect("clicked", lambda _button: dialog.close())
        header.pack_end(close_button)
        toolbar.add_top_bar(header)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        content.set_margin_top(18)
        content.set_margin_bottom(18)
        content.set_margin_start(18)
        content.set_margin_end(18)
        toolbar.set_content(content)
        group = Adw.PreferencesGroup(title=_("Vehicle Details"))
        content.append(group)
        name = Adw.EntryRow(title=_("Vehicle Name"))
        make = Adw.EntryRow(title=_("Make"))
        model = Adw.EntryRow(title=_("Model"))
        year = Adw.EntryRow(title=_("Year"))
        vin_row = Adw.EntryRow(title=_("VIN"))
        vin_row.set_text(vin)
        group.add(name)
        group.add(make)
        group.add(model)
        group.add(year)
        group.add(vin_row)
        save_button = Gtk.Button(label=_("Save Vehicle"))
        save_button.add_css_class("suggested-action")
        save_button.set_halign(Gtk.Align.END)
        save_button.connect("clicked", self._save_vehicle, dialog, name, make, model, year, vin_row)
        content.append(save_button)
        dialog.set_child(toolbar)
        dialog.present(self.get_root())
        return GLib.SOURCE_REMOVE

    def _save_vehicle(self, _button, dialog, name, make, model, year, vin):
        vehicle_name = name.get_text().strip()
        if not vehicle_name:
            vehicle_name = " ".join(part for part in (make.get_text().strip(), model.get_text().strip(), year.get_text().strip())).strip()
        if not vehicle_name:
            self._active_label.set_text(_("Enter a vehicle name or make and model."))
            return
        self._obd.current_vehicle = self._store.save_vehicle(
            vehicle_name, vin.get_text(), make.get_text(), model.get_text(), year.get_text()
        )
        self._active_label.set_text(_("Active vehicle: %s") % self._obd.current_vehicle["name"])
        self.refresh()
        dialog.close()
        self._obd.emit("history-updated")

    def _use_vehicle(self, _button, vehicle_id):
        self._obd.current_vehicle = self._store.mark_used(vehicle_id)
        self._active_label.set_text(_("Active vehicle: %s") % self._obd.current_vehicle["name"])
        self._obd.emit("history-updated")

    def refresh(self):
        self._clear_list(self._vehicle_list)
        self._clear_list(self._scan_list)
        active = self._obd.current_vehicle
        if active:
            self._active_label.set_text(_("Active vehicle: %s") % active["name"])
        else:
            self._active_label.set_text(_("No active vehicle selected"))
        self._render_comparison(active)

        vehicles = self._store.list_vehicles()
        for vehicle in vehicles:
            self._vehicles[vehicle["id"]] = vehicle
            details = " · ".join(part for part in (
                " ".join(x for x in (vehicle["make"], vehicle["model"], vehicle["year"]) if x),
                vehicle["vin"],
            ) if part)
            row = Adw.ActionRow(title=vehicle["name"], subtitle=details or _("Vehicle details not added"))
            use_button = Gtk.Button(label=_("Use Vehicle"), valign=Gtk.Align.CENTER)
            use_button.connect("clicked", self._use_vehicle, vehicle["id"])
            row.add_suffix(use_button)
            self._vehicle_list.append(row)
        if not vehicles:
            self._vehicle_list.append(Adw.ActionRow(title=_("No saved vehicles"), subtitle=_("Connect an ELM327 adapter and save a vehicle to build its history.")))

        scans = self._store.list_scans()
        for scan in scans:
            try:
                codes = json.loads(scan["codes_json"])
            except (TypeError, ValueError):
                codes = []
            codes_text = ", ".join(item["code"] for item in codes) or _("No fault codes")
            timestamp = scan["scanned_at"].replace("T", " ")
            scan_type = _("Stored codes") if scan["scan_type"] == "stored" else _("Pending codes")
            title = _("%(date)s · %(type)s") % {"date": timestamp, "type": scan_type}
            subtitle = _("%(vehicle)s · %(codes)s") % {"vehicle": scan["vehicle_name"], "codes": codes_text}
            self._scan_list.append(Adw.ActionRow(title=title, subtitle=subtitle))
        if not scans:
            self._scan_list.append(Adw.ActionRow(title=_("No diagnostic scans yet"), subtitle=_("Read stored or pending codes to create a history entry.")))

    @staticmethod
    def _clear_list(widget):
        while child := widget.get_first_child():
            widget.remove(child)

    def apply_settings(self, _values=None):
        self.refresh()
