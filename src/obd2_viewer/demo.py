"""Deterministic, local-only simulated vehicle data for app demonstrations."""

import math
import time

import gettext
from gi.repository import GLib

from .dtc_database import lookup_dtc

_ = gettext.gettext


class DemoModeController:
    """Feeds synthetic OBD values into the regular application views."""

    STORED_CODES = ("P0301", "P0420", "P0171")
    PENDING_CODES = ("P0301",)

    def __init__(self, window):
        self._window = window
        self._started_at = time.monotonic()
        self._timer_id = None

    def start(self):
        self._window._obd.demo_mode = True
        self._window._obd.demo_values = {}
        self._window._logger.set_demo_mode(True)
        self._window._dtc_page.set_demo_mode(True)
        self._window._vehicle_info.set_demo_mode(True)
        self._window._freeze_frame.set_demo_mode(True)
        self._window._monitors.set_demo_mode(True)
        self._window._demo_active = True
        self._tick()
        self._timer_id = GLib.timeout_add(250, self._tick)

    def stop(self):
        if self._timer_id:
            GLib.source_remove(self._timer_id)
            self._timer_id = None
        self._window._obd.demo_mode = False
        self._window._obd.demo_values = {}
        self._window._logger.set_demo_mode(False)
        self._window._dashboard.clear_demo_values()
        self._window._dtc_page.set_demo_mode(False)
        self._window._vehicle_info.set_demo_mode(False)
        self._window._freeze_frame.set_demo_mode(False)
        self._window._monitors.set_demo_mode(False)
        self._window._demo_active = False

    def _tick(self):
        elapsed = time.monotonic() - self._started_at
        phase = elapsed * 0.55
        values = {
            "RPM": 850 + 420 * (0.5 + 0.5 * math.sin(phase)),
            "SPEED": 48 + 14 * math.sin(phase * 0.34),
            "COOLANT_TEMP": 91 + 2 * math.sin(phase * 0.12),
            "INTAKE_TEMP": 29 + 4 * math.sin(phase * 0.23),
            "THROTTLE_POS": 17 + 7 * (0.5 + 0.5 * math.sin(phase * 0.8)),
            "ENGINE_LOAD": 34 + 20 * (0.5 + 0.5 * math.sin(phase * 0.7)),
            "INTAKE_PRESSURE": 102 + 18 * math.sin(phase * 0.8),
            "FUEL_STATUS": _("Closed loop"),
            "MAF": 4.2 + 1.8 * (0.5 + 0.5 * math.sin(phase)),
            "TIMING_ADVANCE": 11 + 5 * math.sin(phase * 0.6),
            "SHORT_FUEL_TRIM_1": -2 + 4 * math.sin(phase * 0.9),
            "LONG_FUEL_TRIM_1": 1.5 + 0.7 * math.sin(phase * 0.2),
            "FUEL_PRESSURE": 390 + 12 * math.sin(phase * 0.4),
        }
        self._window._obd.demo_values = values
        self._window._dashboard.set_demo_values(values)
        return GLib.SOURCE_CONTINUE

    @classmethod
    def stored_dtcs(cls):
        return [(code, *lookup_dtc(code)) for code in cls.STORED_CODES]

    @classmethod
    def pending_dtcs(cls):
        return [(code, *lookup_dtc(code)) for code in cls.PENDING_CODES]
