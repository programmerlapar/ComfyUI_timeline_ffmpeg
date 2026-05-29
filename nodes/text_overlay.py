from .core import (
    TEXT_OVERLAY_CRF,
    TEXT_OVERLAY_DEFAULT_FONTCOLOR,
    TEXT_OVERLAY_DEFAULT_FONTSIZE,
    TEXT_OVERLAY_DEFAULT_X,
    TEXT_OVERLAY_DEFAULT_Y,
    TEXT_OVERLAY_OUTPUT_FILENAME,
    TEXT_OVERLAY_PRESET,
    TEXT_OVERLAY_TEXT_ITEMS_DEFAULT,
    TEXT_OVERLAY_VIDEO_CODEC,
    always_changed,
    parse_text_overlay_options,
    parse_text_timeline_items,
)
from .video_io import overlay_text_timeline_on_video


class TimelineTextOverlayDynamic:
    @classmethod
    def INPUT_TYPES(cls):
        from .core import get_ui_font_default

        font_default = get_ui_font_default()
        return {
            "required": {
                "video": ("VIDEO", {"tooltip": "Input video from Load Video, Create Video, or another VIDEO node."}),
                "text_items": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": TEXT_OVERLAY_TEXT_ITEMS_DEFAULT,
                    },
                ),
            },
            "optional": {
                "output_filename": ("STRING", {"default": TEXT_OVERLAY_OUTPUT_FILENAME}),
                "font_path": (
                    "STRING",
                    {
                        "default": font_default,
                        "tooltip": "Path to a .ttf font file for FFmpeg drawtext.",
                    },
                ),
                "default_x": (
                    "STRING",
                    {"default": TEXT_OVERLAY_DEFAULT_X, "tooltip": "X position (pixels or FFmpeg expression)."},
                ),
                "default_y": (
                    "STRING",
                    {"default": TEXT_OVERLAY_DEFAULT_Y, "tooltip": "Y position (pixels or FFmpeg expression)."},
                ),
                "default_fontsize": (
                    "INT",
                    {"default": TEXT_OVERLAY_DEFAULT_FONTSIZE, "min": 8, "max": 256, "step": 1},
                ),
                "default_fontcolor": (
                    "COLOR",
                    {
                        "default": TEXT_OVERLAY_DEFAULT_FONTCOLOR,
                        "tooltip": "Text color as #RRGGBB (e.g. #FFFFFF white, #FFFF00 yellow).",
                    },
                ),
                "video_codec": ("STRING", {"default": TEXT_OVERLAY_VIDEO_CODEC}),
                "crf": ("INT", {"default": TEXT_OVERLAY_CRF, "min": 0, "max": 51, "step": 1}),
                "preset": (
                    "STRING",
                    {
                        "default": TEXT_OVERLAY_PRESET,
                        "tooltip": "libx264 preset: ultrafast … veryslow",
                    },
                ),
            },
        }

    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)
    FUNCTION = "overlay"
    CATEGORY = "video/ffmpeg"

    IS_CHANGED = always_changed

    def overlay(
        self,
        video,
        text_items,
        output_filename=TEXT_OVERLAY_OUTPUT_FILENAME,
        font_path=None,
        default_x=TEXT_OVERLAY_DEFAULT_X,
        default_y=TEXT_OVERLAY_DEFAULT_Y,
        default_fontsize=TEXT_OVERLAY_DEFAULT_FONTSIZE,
        default_fontcolor=TEXT_OVERLAY_DEFAULT_FONTCOLOR,
        video_codec=TEXT_OVERLAY_VIDEO_CODEC,
        crf=TEXT_OVERLAY_CRF,
        preset=TEXT_OVERLAY_PRESET,
    ):
        opts = parse_text_overlay_options(
            {
                "output_filename": output_filename,
                "font_path": font_path,
                "default_x": default_x,
                "default_y": default_y,
                "default_fontsize": default_fontsize,
                "default_fontcolor": default_fontcolor,
                "video_codec": video_codec,
                "crf": crf,
                "preset": preset,
            }
        )

        items = parse_text_timeline_items(text_items)
        if not items:
            raise ValueError(
                "No text items provided. Add at least one line, e.g.:\n"
                "Hello | 0 | 3"
            )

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
        return (output_video,)
