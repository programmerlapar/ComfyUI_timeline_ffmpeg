from typing import Any

from comfy_api.latest import IO

from .autogrow_timing import autogrow_timing_dict, build_ends_autogrow_input, build_starts_autogrow_input
from .core import (
    MAX_AUTO_GROW_CLIPS,
    TEXT_OVERLAY_OUTPUT_FILENAME,
    TEXT_OVERLAY_TEXT_SLOT_DEFAULT,
    build_text_items_from_autogrow,
    get_ui_font_default,
    parse_text_overlay_options,
)
from .video_io import overlay_text_timeline_on_video


def _text_slot_names() -> list[str]:
    return [f"text_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]


def _texts_dict_from_kwargs(kwargs: dict[str, Any]) -> dict[str, str]:
    texts = kwargs.get("texts")
    if isinstance(texts, dict):
        return texts
    return {
        key: value
        for key, value in kwargs.items()
        if key.startswith("text_") and value not in (None, "")
    }


class TimelineTextOverlayAutogrow(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        text_names = _text_slot_names()
        font_default = get_ui_font_default()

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
                    "font_path",
                    default=font_default,
                    optional=True,
                    tooltip="Path to a .ttf font file for FFmpeg drawtext.",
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
                    tooltip="Text color as #RRGGBB (e.g. #FFFFFF white, #FFFF00 yellow).",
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
    def execute(cls, **kwargs: Any) -> IO.NodeOutput:
        video = kwargs.get("video")
        if video is None:
            raise ValueError("Connect a VIDEO input.")

        texts = _texts_dict_from_kwargs(kwargs)
        starts = autogrow_timing_dict(kwargs, "starts", "start")
        ends = autogrow_timing_dict(kwargs, "ends", "end")
        opts = parse_text_overlay_options(kwargs)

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
            video_codec=str(opts["video_codec"]),
            crf=int(opts["crf"]),
            preset=str(opts["preset"]),
        )
        return IO.NodeOutput(output_video)
