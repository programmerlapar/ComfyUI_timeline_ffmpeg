from typing import Any

from comfy_api.latest import IO

from .autogrow_text import autogrow_texts_dict_from_kwargs
from .autogrow_timing import autogrow_timing_dict, build_ends_autogrow_input, build_starts_autogrow_input
from .core import (
    MAX_AUTO_GROW_CLIPS,
    TEXT_OVERLAY_OUTPUT_FILENAME,
    TEXT_OVERLAY_TEXT_SLOT_DEFAULT,
    build_text_items_from_autogrow,
    parse_text_overlay_options,
    validate_text_overlay_inputs,
)
from .fonts import get_font_combo_choices
from .video_io import overlay_text_timeline_on_video


def _text_slot_names() -> list[str]:
    return [f"text_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]


class TimelineTextOverlayAutogrow(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        text_names = _text_slot_names()
        font_choices = get_font_combo_choices()
        font_default = font_choices[0] if font_choices else "Arial"

        return IO.Schema(
            node_id="TimelineTextOverlayAutogrow",
            display_name="Timeline Text Overlay (Autogrow) - FFmpeg",
            category="video/ffmpeg",
            description=(
                "Burn timed text onto a video. Connect a VIDEO input, text_1, text_2, … "
                "plus start_N / end_N (FLOAT). end_N = 0 keeps text until the video ends."
            ),
            inputs=[
                IO.Video.Input(
                    "video",
                    tooltip="Input video from Load Video, Create Video, or another VIDEO node.",
                ),
                IO.String.Input(
                    "output_filename",
                    default=TEXT_OVERLAY_OUTPUT_FILENAME,
                    optional=True,
                    tooltip="Filename only (saved under ComfyUI output/). Example: video_with_text.mp4",
                ),
                IO.String.Input(
                    "font_name",
                    default=font_default,
                    optional=True,
                    advanced=True,
                    tooltip="Font family name (optional; font_path dropdown is preferred).",
                ),
                IO.String.Input(
                    "preview_text",
                    default="The quick brown fox jumps over the lazy dog",
                    optional=True,
                    tooltip="Live preview in the node UI only (not burned into the video).",
                ),
                IO.Boolean.Input(
                    "bold",
                    default=False,
                    optional=True,
                    tooltip="Use the bold font variant when available.",
                ),
                IO.Boolean.Input(
                    "italic",
                    default=False,
                    optional=True,
                    tooltip="Use the italic font variant when available.",
                ),
                IO.Boolean.Input(
                    "underline",
                    default=False,
                    optional=True,
                    tooltip="Draw an underline under each caption (FFmpeg drawbox).",
                ),
                IO.Combo.Input(
                    "font_path",
                    options=font_choices,
                    default=font_default,
                    optional=True,
                    display_name="Font",
                    tooltip="Choose a system font family. Bold/italic use matching font files.",
                ),
                IO.String.Input(
                    "default_x",
                    default="(w-text_w)/2",
                    optional=True,
                    tooltip="Default X position (pixels or FFmpeg expression).",
                ),
                IO.String.Input(
                    "default_y",
                    default="h-th-50",
                    optional=True,
                    tooltip="Default Y position (pixels or FFmpeg expression).",
                ),
                IO.Int.Input(
                    "default_fontsize",
                    default=48,
                    min=8,
                    max=256,
                    step=1,
                    optional=True,
                ),
                IO.Color.Input(
                    "default_fontcolor",
                    default="#FFFFFF",
                    optional=True,
                    tooltip="Text fill color as #RRGGBB (e.g. #FFFFFF white, #FFFF00 yellow).",
                ),
                IO.Int.Input(
                    "default_stroke_width",
                    default=0,
                    min=0,
                    max=32,
                    step=1,
                    optional=True,
                    tooltip="Text outline width in pixels (0 = no stroke).",
                ),
                IO.Color.Input(
                    "default_stroke_color",
                    default="#000000",
                    optional=True,
                    tooltip="Stroke/outline color as #RRGGBB (e.g. #000000 black).",
                ),
                IO.String.Input(
                    "video_codec",
                    default="libx264",
                    optional=True,
                ),
                IO.Int.Input(
                    "crf",
                    default=23,
                    min=0,
                    max=51,
                    step=1,
                    optional=True,
                ),
                IO.String.Input(
                    "preset",
                    default="medium",
                    optional=True,
                    tooltip="libx264 preset: ultrafast … veryslow",
                ),
                IO.Autogrow.Input(
                    "texts",
                    template=IO.Autogrow.TemplateNames(
                        IO.String.Input("text", default=TEXT_OVERLAY_TEXT_SLOT_DEFAULT),
                        names=text_names,
                        min=1,
                    ),
                    tooltip="Connect STRING outputs or type caption text. New slots appear as you connect more.",
                ),
                build_starts_autogrow_input(
                    tooltip="Connect when each caption appears (seconds). start_N pairs with text_N.",
                ),
                build_ends_autogrow_input(
                    tooltip="Connect when each caption disappears (seconds). 0 = until video ends. end_N pairs with text_N.",
                ),
            ],
            outputs=[
                IO.Video.Output(),
            ],
        )

    @classmethod
    def validate_inputs(cls, **kwargs: Any) -> bool | str:
        # Linked Autogrow text slots are graph links during validation, not strings yet.
        return validate_text_overlay_inputs(kwargs, require_video=False, require_text=False)

    @classmethod
    def execute(cls, **kwargs: Any) -> IO.NodeOutput:
        validation = validate_text_overlay_inputs(kwargs, require_video=False, require_text=False)
        if validation is not True:
            raise RuntimeError(str(validation))

        video = kwargs.get("video")
        if video is None:
            raise RuntimeError("Connect a VIDEO input.")

        texts = autogrow_texts_dict_from_kwargs(kwargs)
        starts = autogrow_timing_dict(kwargs, "starts", "start")
        ends = autogrow_timing_dict(kwargs, "ends", "end")
        opts = parse_text_overlay_options(kwargs)

        try:
            items = build_text_items_from_autogrow(texts, starts, ends)
            output_video = overlay_text_timeline_on_video(
                video,
                items,
                output_filename=str(opts["output_filename"]),
                font_path=str(opts["font_path"]),
                default_x=str(opts["default_x"]),
                default_y=str(opts["default_y"]),
                default_fontsize=int(opts["default_fontsize"]),
                default_fontcolor=str(opts["default_fontcolor"]),
                default_stroke_width=int(opts["default_stroke_width"]),
                default_stroke_color=str(opts["default_stroke_color"]),
                underline=bool(opts["underline"]),
                video_codec=str(opts["video_codec"]),
                crf=int(opts["crf"]),
                preset=str(opts["preset"]),
            )
        except (ValueError, FileNotFoundError, RuntimeError, OSError) as e:
            raise RuntimeError(f"Timeline Text Overlay failed: {e}") from e
        return IO.NodeOutput(output_video)
