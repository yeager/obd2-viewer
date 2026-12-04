# OBD2 Viewer

OBD2 Viewer is a GNOME desktop application for reading and reviewing vehicle
diagnostic data over OBD-II. It is built with GTK 4 and libadwaita and supports
ELM327-compatible adapters through [python-OBD](https://github.com/brendan-w/python-OBD).
The workflow takes inspiration from the open-source Android app
[AndrOBD](https://github.com/fr3ts0n/AndrOBD).

## Features

- Read stored and pending diagnostic trouble codes (DTCs), with descriptions
  and severity indicators.
- View live engine values, vehicle information, emissions readiness, and
  freeze-frame data.
- Record selected sensor values and save logs as CSV.
- Save vehicles locally, keep per-vehicle scan history, and compare the latest
  scans to see new, persistent, and resolved codes.
- Configure dashboard refresh, connection timeout, automatic reconnect,
  logging interval, and history retention in Advanced Settings.
- Explore the dashboard and example diagnostic data in Demo Mode without an
  adapter. Demo data is simulated locally and cannot clear vehicle codes or be
  saved as a real vehicle scan.

Mode 06 monitor results depend on the vehicle and adapter. The page labels this
data as experimental because python-OBD support varies.

## Languages and diagnostic catalogs

The interface uses gettext and ships with English and Swedish translations.
Translation work is coordinated at the [OBD2 Viewer translation page](https://www.danielnylander.se/translations).
The Swedish interface catalog is in [`po/sv.po`](po/sv.po). The DTC catalog
contains 3,584 English P, B, C, and U code descriptions and 3,584 Swedish
descriptions. AndrOBD's additional translated DTC and OBD data-label catalogs
are included for 40 DTC locales and 32 OBD-label locales. The app selects the
best match for the system locale and falls back to English when a catalog is
not available.

Catalog provenance, upstream revision, and license details are documented in
[`src/obd2_viewer/data/README.md`](src/obd2_viewer/data/README.md). The gettext
template includes the DTC strings generated at runtime; regenerate it after
changing interface text or the code catalog with:

```bash
python3 tools/update-pot.py
msgmerge --update po/sv.po po/obd2-viewer.pot
```

## Install

Download the `.deb` package for Debian or Ubuntu, or the `.rpm` package for
Fedora, from the [GitHub Releases page](https://github.com/yeager/obd2-viewer/releases).

For package-manager updates, first configure the signed [Yeager APT
repository](https://github.com/yeager/debian-repo#setup) on Debian or Ubuntu,
or the [Yeager RPM repository](https://github.com/yeager/rpm-repo#setup) on
Fedora. Then install OBD2 Viewer by its package name:

```bash
sudo apt install obd2-viewer
sudo dnf install obd2-viewer
```

To install a downloaded package directly, use the matching command below.
On Debian or Ubuntu:

```bash
sudo apt install ./obd2-viewer_*_all.deb
```

On Fedora, install the downloaded RPM with:

```bash
sudo dnf install ./obd2-viewer-*.noarch.rpm
```

Fedora packages include the `python3-OBD` dependency. On Debian-based systems,
the package manager may not provide python-OBD; install it from a distribution
package source that supports your release before connecting to an adapter.
An ELM327 adapter may also require access to its serial device. Follow your
distribution's guidance for the group assigned to that device.

## Run from source

Requirements: Python 3.10 or later, GTK 4, libadwaita, PyGObject, and
python-OBD. Install the system GTK development/runtime packages first, then
install and launch the app:

```bash
python3 -m pip install .
obd2-viewer
```

To run directly from the checkout:

```bash
PYTHONPATH=src python3 -m obd2_viewer
```

## Data and privacy

Vehicle records and scan history are stored locally under
`$XDG_DATA_HOME/obd2-viewer/` (normally `~/.local/share/obd2-viewer/`).
Application settings and adapter profiles are stored under
`$XDG_CONFIG_HOME/obd2-viewer/` (normally `~/.config/obd2-viewer/`). Demo Mode
does not communicate with a vehicle.

## License

The application is licensed under GPL-3.0-or-later. See [`LICENSE`](LICENSE)
and the catalog attribution in [`src/obd2_viewer/data/README.md`](src/obd2_viewer/data/README.md).

## Author

Daniel Nylander — [danielnylander.se](https://danielnylander.se)
