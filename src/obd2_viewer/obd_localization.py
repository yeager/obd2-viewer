"""Localized OBD descriptions synchronized from AndrOBD property catalogs."""

import os
import re
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data" / "androbd-locales"


def _unescape(value):
    result = []
    index = 0
    while index < len(value):
        if value[index] != "\\" or index + 1 == len(value):
            result.append(value[index])
            index += 1
            continue
        index += 1
        char = value[index]
        if char == "u" and index + 4 < len(value):
            digits = value[index + 1:index + 5]
            try:
                result.append(chr(int(digits, 16)))
                index += 5
                continue
            except ValueError:
                pass
        result.append({"t": "\t", "n": "\n", "r": "\r", "f": "\f"}.get(char, char))
        index += 1
    return "".join(result)


def _read_properties(path):
    """Read AndrOBD Java .properties files (UTF-8, key=value format)."""
    values = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    logical_lines = []
    pending = ""
    for line in lines:
        if pending:
            line = pending + line.lstrip()
        if line.endswith("\\") and not line.endswith("\\\\"):
            pending = line[:-1]
            continue
        logical_lines.append(line)
        pending = ""
    if pending:
        logical_lines.append(pending)
    for line in logical_lines:
        line = line.strip()
        if not line or line.startswith(("#", "!")) or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[_unescape(key.strip())] = _unescape(value.strip())
    return values


def _requested_locale():
    raw = next((os.environ.get(name) for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")
                if os.environ.get(name)), "en")
    raw = raw.split(":", 1)[0].split(".", 1)[0]
    return raw if raw not in ("C", "POSIX", "C.UTF-8") else "en"


def _locale_candidates(locale_name):
    locale_name = locale_name.replace("-", "_")
    base = locale_name.split("@", 1)[0]
    language = base.split("_", 1)[0]
    candidates = [locale_name, base, language]
    aliases = {
        "zh_CN": "zh_HANS-CN", "zh_TW": "zh_Hant", "zh_HK": "zh_Hant",
        "nb": "nb_NO", "nl_TND": "nl-TND", "ca_ES@valencia": "ca@valencia",
        "pt_BR": "pt_BR", "pt_PT": "pt-PT",
    }
    candidates.extend(aliases.get(candidate, "") for candidate in tuple(candidates))
    return [c.casefold() for c in candidates if c]


def _find_catalog(prefix):
    candidates = _locale_candidates(_requested_locale())
    if "en" not in candidates:
        candidates.append("en")
    for candidate in candidates:
        filename = "codes.properties" if prefix == "codes" and candidate == "en" else None
        filename = filename or ("messages.properties" if prefix == "messages" and candidate == "en" else None)
        if filename is None:
            filename = f"{prefix}_{candidate}.properties"
            # Preserve upstream filename case while comparing locale IDs case-insensitively.
            match = next((p for p in DATA_DIR.glob(f"{prefix}_*.properties")
                          if p.stem[len(prefix) + 1:].casefold() == candidate), None)
            if match:
                filename = match.name
        path = DATA_DIR / filename
        if path.is_file():
            return path
    return DATA_DIR / f"{prefix}.properties"


@lru_cache(maxsize=1)
def dtc_descriptions():
    """Return this system locale's AndrOBD DTC descriptions by code."""
    return _read_properties(_find_catalog("codes"))


@lru_cache(maxsize=1)
def obd_messages():
    """Return this system locale's AndrOBD OBD data labels by key."""
    return _read_properties(_find_catalog("messages"))


def localized_obd_message(key, fallback=None):
    return obd_messages().get(key, fallback if fallback is not None else key)
