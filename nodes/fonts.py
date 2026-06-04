"""System font discovery and style-aware path resolution for FFmpeg drawtext."""

from __future__ import annotations

import os
import re
import sys
from functools import lru_cache
from pathlib import Path

from .core import FONT_EXTENSIONS, find_default_font_path, get_ui_font_default

# (bold, italic) -> list of filename suffix tokens (lowercase, without leading separators)
_STYLE_SUFFIXES: dict[tuple[bool, bool], tuple[str, ...]] = {
    (False, False): ("", "regular", "roman", "book", "normal"),
    (True, False): ("bold", "bd", "boldmt", "semibold", "demibold"),
    (False, True): ("italic", "ita", "it", "oblique", "slanted"),
    (True, True): ("bolditalic", "boldita", "boldit", "bolditallic", "boldoblique", "bi", "zbi"),
}

_FONT_DIRS: list[Path] = []


def _platform_font_dirs() -> list[Path]:
    global _FONT_DIRS
    if _FONT_DIRS:
        return _FONT_DIRS

    dirs: list[Path] = []
    if os.name == "nt":
        dirs.append(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts")
        local = os.environ.get("LOCALAPPDATA")
        if local:
            dirs.append(Path(local) / "Microsoft/Windows/Fonts")
    elif sys.platform == "darwin":
        dirs.extend(
            [
                Path("/System/Library/Fonts"),
                Path("/System/Library/Fonts/Supplemental"),
                Path("/Library/Fonts"),
                Path.home() / "Library/Fonts",
            ]
        )
    else:
        dirs.extend(
            [
                Path("/usr/share/fonts"),
                Path("/usr/local/share/fonts"),
                Path.home() / ".local/share/fonts",
                Path.home() / ".fonts",
            ]
        )

    _FONT_DIRS = [d for d in dirs if d.is_dir()]
    return _FONT_DIRS


def _clean_family_label(stem: str) -> str:
    label = stem.replace("_", " ").replace("-", " ")
    label = re.sub(r"\s+", " ", label).strip()
    if not label:
        return stem
    return label.title()


def _detect_style(stem_lower: str) -> tuple[bool, bool]:
    for bold, italic in ((True, True), (True, False), (False, True)):
        for token in _STYLE_SUFFIXES[(bold, italic)]:
            if not token:
                continue
            if stem_lower.endswith(token):
                base = stem_lower[: -len(token)].rstrip("._- ")
                if base:
                    return bold, italic
    return False, False


def _family_key_from_stem(stem: str, bold: bool, italic: bool) -> str:
    stem_lower = stem.lower()
    for bold_t, italic_t in ((True, True), (True, False), (False, True)):
        for token in _STYLE_SUFFIXES[(bold_t, italic_t)]:
            if token and stem_lower.endswith(token):
                return stem_lower[: -len(token)].rstrip("._- ")
    return stem_lower


def _scan_font_files() -> list[Path]:
    found: list[Path] = []
    seen: set[str] = set()
    for root in _platform_font_dirs():
        try:
            for path in root.rglob("*"):
                if not path.is_file():
                    continue
                if path.suffix.lower() not in FONT_EXTENSIONS:
                    continue
                key = str(path.resolve()).lower()
                if key in seen:
                    continue
                seen.add(key)
                found.append(path)
        except OSError:
            continue
    return found


@lru_cache(maxsize=1)
def get_font_catalog() -> dict[str, dict[tuple[bool, bool], str]]:
    """
    Map display family name -> {(bold, italic): absolute path}.
    """
    catalog: dict[str, dict[tuple[bool, bool], str]] = {}

    for path in _scan_font_files():
        stem = path.stem
        bold, italic = _detect_style(stem)
        family_key = _family_key_from_stem(stem, bold, italic)
        display = _clean_family_label(family_key)

        variants = catalog.setdefault(display, {})
        style = (bold, italic)
        if style not in variants:
            variants[style] = str(path.resolve())

    if not catalog:
        fallback = find_default_font_path() or get_ui_font_default()
        if fallback and os.path.isfile(fallback):
            label = _clean_family_label(Path(fallback).stem)
            catalog[label] = {(False, False): fallback}

    return catalog


def get_font_combo_choices() -> list[str]:
    choices = sorted(get_font_catalog().keys(), key=str.lower)
    if choices:
        return choices
    return ["Arial"]


def looks_like_font_path(value: object) -> bool:
    if value is None:
        return False
    cleaned = str(value).strip().strip('"')
    if not cleaned:
        return False
    normalized = cleaned.replace("\\", "/")
    suffix = Path(normalized).suffix.lower()
    if suffix in FONT_EXTENSIONS:
        return True
    return "/" in normalized or (len(normalized) > 2 and normalized[1] == ":")


def family_name_from_path(path: str) -> str:
    try:
        resolved = str(Path(path).resolve()).lower()
    except OSError:
        resolved = path.replace("\\", "/").lower()

    for name, variants in get_font_catalog().items():
        for variant_path in variants.values():
            try:
                if str(Path(variant_path).resolve()).lower() == resolved:
                    return name
            except OSError:
                if variant_path.replace("\\", "/").lower() == resolved:
                    return name

    return _clean_family_label(Path(path).stem)


def normalize_font_inputs(kwargs: dict) -> dict[str, str]:
    """
    Normalize font_name / font_path, including legacy workflows that stored a file
    path in font_name (previous font_path default).

    font_path may hold either a filesystem path or a family name when using the
    native font dropdown (IO.Combo).
    """
    font_name = str(kwargs.get("font_name") or "").strip().strip('"')
    font_path = str(kwargs.get("font_path") or "").strip().strip('"')

    if looks_like_font_path(font_name):
        if not looks_like_font_path(font_path):
            font_path = font_name
        font_name = family_name_from_path(font_path)
    elif font_path and not looks_like_font_path(font_path):
        # Combo stores family name in font_path
        font_name = font_path
        font_path = ""

    if looks_like_font_path(font_path) and not font_name:
        font_name = family_name_from_path(font_path)

    choices = get_font_combo_choices()
    if font_name:
        exact = next((c for c in choices if c == font_name), None)
        if exact:
            font_name = exact
        else:
            insensitive = next((c for c in choices if c.lower() == font_name.lower()), None)
            if insensitive:
                font_name = insensitive
    else:
        font_name = choices[0] if choices else "Arial"

    return {"font_name": font_name, "font_path": font_path}


def resolve_font_by_name(
    font_name: str,
    bold: bool = False,
    italic: bool = False,
    font_path_override: str = "",
) -> str:
    override = (font_path_override or "").strip().strip('"')
    if override and os.path.isfile(override) and Path(override).suffix.lower() in FONT_EXTENSIONS:
        return str(Path(override).resolve())

    catalog = get_font_catalog()
    name = (font_name or "").strip()
    variants = catalog.get(name) if name else None

    if not variants and name:
        lowered = name.lower()
        for key, value in catalog.items():
            if key.lower() == lowered:
                variants = value
                break

    if variants:
        if (bold, italic) in variants:
            return variants[(bold, italic)]
        if bold and (True, False) in variants:
            return variants[(True, False)]
        if italic and (False, True) in variants:
            return variants[(False, True)]
        if (False, False) in variants:
            return variants[(False, False)]
        return next(iter(variants.values()))

    resolved = find_default_font_path()
    if resolved:
        return resolved
    return get_ui_font_default()


def get_fonts_api_payload() -> list[dict[str, str]]:
    payload: list[dict[str, str]] = []
    for name in get_font_combo_choices():
        path = resolve_font_by_name(name, False, False)
        payload.append({"name": name, "path": path})
    return payload


def is_font_path_allowed(path: str) -> bool:
    try:
        resolved = Path(path).resolve()
    except OSError:
        return False
    if not resolved.is_file():
        return False
    if resolved.suffix.lower() not in FONT_EXTENSIONS:
        return False
    for root in _platform_font_dirs():
        try:
            resolved.relative_to(root.resolve())
            return True
        except ValueError:
            continue
    default = find_default_font_path()
    if default:
        try:
            return resolved == Path(default).resolve()
        except OSError:
            pass
    return False
