from typing import Any

from comfy_api.latest import IO

from .core import MAX_AUTO_GROW_CLIPS


def _timing_slot_names(prefix: str) -> list[str]:
    return [f"{prefix}_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]


def autogrow_timing_dict(kwargs: dict[str, Any], group_key: str, prefix: str) -> dict[str, float]:
    grouped = kwargs.get(group_key)
    if isinstance(grouped, dict):
        return grouped
    return {
        f"{prefix}_{i}": float(kwargs.get(f"{prefix}_{i}", 0.0) or 0.0)
        for i in range(1, MAX_AUTO_GROW_CLIPS + 1)
    }


def build_starts_autogrow_input(*, tooltip: str) -> IO.Autogrow.Input:
    return IO.Autogrow.Input(
        "starts",
        template=IO.Autogrow.TemplateNames(
            IO.Float.Input("start", default=0.0, min=0.0, step=0.1),
            names=_timing_slot_names("start"),
            min=0,
        ),
        optional=True,
        tooltip=tooltip,
    )


def build_ends_autogrow_input(*, tooltip: str) -> IO.Autogrow.Input:
    return IO.Autogrow.Input(
        "ends",
        template=IO.Autogrow.TemplateNames(
            IO.Float.Input("end", default=0.0, min=0.0, step=0.1),
            names=_timing_slot_names("end"),
            min=0,
        ),
        optional=True,
        tooltip=tooltip,
    )
