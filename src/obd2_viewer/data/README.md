# OBD-II trouble code descriptions

`dtc-codes.csv` is the English AndrOBD OBD-II code catalog. The complete
upstream `codes*.properties` and `messages*.properties` localization catalogs
are included in `androbd-locales/`. They provide translated DTC descriptions
and OBD data labels. The app selects the best catalog for the system locale;
Swedish has all 3,584 DTC descriptions and 499 OBD labels from Weblate.

Upstream: [fr3ts0n/AndrOBD](https://github.com/fr3ts0n/AndrOBD), commit
[6345683adb8ff3f3da31ecd20b21b4c3ff8d74d2](https://github.com/fr3ts0n/AndrOBD/commit/6345683adb8ff3f3da31ecd20b21b4c3ff8d74d2).
The upstream project and the derived code catalog are licensed under GNU
GPL-3.0-or-later; see the repository's `LICENSE` file.

The upstream catalog files are preserved as property files to make future
translation updates auditable and straightforward to sync.
