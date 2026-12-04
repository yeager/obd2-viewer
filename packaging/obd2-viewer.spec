Name:           obd2-viewer
Version:        %{version}
Release:        1%{?dist}
Summary:        OBD2 diagnostic data viewer and logger
License:        GPL-3.0-or-later
URL:            https://github.com/yeager/obd2-viewer
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
Requires:       python3 >= 3.10
Requires:       python3-gobject
Requires:       gtk4
Requires:       libadwaita
Requires:       python3-OBD

%description
A GTK 4 and libadwaita desktop application for reading OBD-II diagnostic
trouble codes, viewing live sensor data, and saving vehicle scan history.

%prep
%autosetup -n %{name}-%{version}

%build

%install
install -d %{buildroot}%{_datadir}/obd2-viewer
cp -a src/obd2_viewer/. %{buildroot}%{_datadir}/obd2-viewer/obd2_viewer/
install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/obd2-viewer <<'EOF'
#!/usr/bin/python3
import sys
sys.path.insert(0, "/usr/share/obd2-viewer")
from obd2_viewer.main import main
main()
EOF
chmod 0755 %{buildroot}%{_bindir}/obd2-viewer
install -Dpm0644 data/se.danielnylander.obd2-viewer.desktop \
  %{buildroot}%{_datadir}/applications/se.danielnylander.obd2-viewer.desktop
install -d %{buildroot}%{_datadir}/icons/hicolor/scalable/apps
install -pm0644 data/icons/*.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/
for mo in locale/*/LC_MESSAGES/obd2-viewer.mo; do
  [ -f "$mo" ] || continue
  lang=$(basename "$(dirname "$(dirname "$mo")")")
  install -Dpm0644 "$mo" \
    "%{buildroot}%{_datadir}/locale/$lang/LC_MESSAGES/obd2-viewer.mo"
done

%files
%license LICENSE
%doc README.md
%{_bindir}/obd2-viewer
%{_datadir}/obd2-viewer/obd2_viewer
%{_datadir}/applications/se.danielnylander.obd2-viewer.desktop
%{_datadir}/icons/hicolor/scalable/apps/*.svg
%{_datadir}/locale/*/LC_MESSAGES/obd2-viewer.mo

%changelog
* Fri Dec 04 2026 Daniel Nylander <daniel@danielnylander.se> - %{version}-1
- Add demo mode, vehicle history, advanced settings, and AndrOBD localizations
