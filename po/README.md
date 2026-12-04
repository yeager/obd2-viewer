# Translation workflow

Translation work for OBD2 Viewer is coordinated at the
[OBD2 Viewer translation page](https://www.danielnylander.se/translations).

The gettext source template is `obd2-viewer.pot`; the Swedish catalog is
`sv.po`. The template includes interface strings and the DTC descriptions
loaded dynamically from the AndrOBD catalog. Regenerate it after changing
translatable source text or diagnostic-code data:

```bash
python3 tools/update-pot.py
msgmerge --update po/sv.po po/obd2-viewer.pot
```

Compile the catalog for a source checkout with:

```bash
mkdir -p locale/sv/LC_MESSAGES
msgfmt po/sv.po -o locale/sv/LC_MESSAGES/obd2-viewer.mo
```

The release build compiles the approved catalogs and includes them in the
Debian, RPM, and Python distributions.
