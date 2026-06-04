"""Helpers for Autogrow text slots on Timeline Text Overlay."""

from __future__ import annotations

from typing import Any


def autogrow_texts_dict_from_kwargs(kwargs: dict[str, Any]) -> dict[str, str]:
    """
    Collect text_1, text_2, … from Autogrow kwargs at execute time.

    Handles grouped ``texts`` dicts and flat text_N keys.
    """
    out: dict[str, str] = {}

    texts = kwargs.get("texts")
    if isinstance(texts, dict):
        for index, (key, value) in enumerate(texts.items(), start=1):
            if value in (None, ""):
                continue
            name = str(key)
            if name == "text":
                name = f"text_{index}"
            elif not name.startswith("text_"):
                name = f"text_{name}"
            out[name] = str(value).strip()

    for key, value in kwargs.items():
        key_str = str(key)
        if not key_str.startswith("text_") or value in (None, ""):
            continue
        out[key_str] = str(value).strip()

    return out
