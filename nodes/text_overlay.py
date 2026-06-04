from .core import (
    TEXT_OVERLAY_CRF,
    TEXT_OVERLAY_DEFAULT_FONTCOLOR,
    TEXT_OVERLAY_DEFAULT_FONTSIZE,
    TEXT_OVERLAY_DEFAULT_STROKE_COLOR,
    TEXT_OVERLAY_DEFAULT_STROKE_WIDTH,
    TEXT_OVERLAY_DEFAULT_X,
    TEXT_OVERLAY_DEFAULT_Y,
    TEXT_OVERLAY_OUTPUT_FILENAME,
    TEXT_OVERLAY_PRESET,
    TEXT_OVERLAY_TEXT_ITEMS_DEFAULT,
    TEXT_OVERLAY_VIDEO_CODEC,
    always_changed,
    parse_text_overlay_options,
    parse_text_timeline_items,
    validate_text_overlay_inputs,
)
from .fonts import get_font_combo_choices
from .video_io import overlay_text_timeline_on_video


class TimelineTextOverlayDynamic:
    @classmethod
    def INPUT_TYPES(cls):
        font_choices = get_font_combo_choices()
        font_default = font_choices[0] if font_choices else "Arial"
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
                "font_name": (
                    "STRING",
                    {
                        "default": font_default,
                        "tooltip": "System font family (use the picker). Legacy .ttf paths are migrated automatically.",
                    },
                ),
                "preview_text": (
                    "STRING",
                    {
                        "default": "The quick brown fox jumps over the lazy dog",
                        "tooltip": "Live preview in the node UI only (not burned into the video).",
                    },
                ),
                "bold": ("BOOLEAN", {"default": False, "tooltip": "Use the bold font variant when available."}),
                "italic": ("BOOLEAN", {"default": False, "tooltip": "Use the italic font variant when available."}),
                "underline": (
                    "BOOLEAN",
                    {"default": False, "tooltip": "Draw an underline under each caption (FFmpeg drawbox)."},
                ),
                "font_path": (
                    font_choices,
                    {
                        "default": font_default,
                        "tooltip": "Choose a system font family. Bold/italic use matching font files.",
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
                        "tooltip": "Text fill color as #RRGGBB (e.g. #FFFFFF white, #FFFF00 yellow).",
                    },
                ),
                "default_stroke_width": (
                    "INT",
                    {
                        "default": TEXT_OVERLAY_DEFAULT_STROKE_WIDTH,
                        "min": 0,
                        "max": 32,
                        "step": 1,
                        "tooltip": "Text outline width in pixels (0 = no stroke).",
                    },
                ),
                "default_stroke_color": (
                    "COLOR",
                    {
                        "default": TEXT_OVERLAY_DEFAULT_STROKE_COLOR,
                        "tooltip": "Stroke/outline color as #RRGGBB (e.g. #000000 black).",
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

    @classmethod
    def VALIDATE_INPUTS(cls, text_items="", font_name=None, font_path=None, **kwargs):
        result = validate_text_overlay_inputs(
            {
                "text_items": text_items,
                "font_name": font_name,
                "font_path": font_path,
                **kwargs,
            },
            require_video=False,
            require_text=True,
        )
        return result

    def overlay(
        self,
        video,
        text_items,
        output_filename=TEXT_OVERLAY_OUTPUT_FILENAME,
        font_name=None,
        preview_text=None,
        bold=False,
        italic=False,
        underline=False,
        font_path=None,
        default_x=TEXT_OVERLAY_DEFAULT_X,
        default_y=TEXT_OVERLAY_DEFAULT_Y,
        default_fontsize=TEXT_OVERLAY_DEFAULT_FONTSIZE,
        default_fontcolor=TEXT_OVERLAY_DEFAULT_FONTCOLOR,
        default_stroke_width=TEXT_OVERLAY_DEFAULT_STROKE_WIDTH,
        default_stroke_color=TEXT_OVERLAY_DEFAULT_STROKE_COLOR,
        video_codec=TEXT_OVERLAY_VIDEO_CODEC,
        crf=TEXT_OVERLAY_CRF,
        preset=TEXT_OVERLAY_PRESET,
    ):
        validation = validate_text_overlay_inputs(
            {
                "video": video,
                "text_items": text_items,
                "font_name": font_name,
                "font_path": font_path,
                "bold": bold,
                "italic": italic,
                "underline": underline,
            },
            require_video=False,
            require_text=True,
        )
        if validation is not True:
            raise RuntimeError(str(validation))

        if video is None:
            raise RuntimeError("Connect a VIDEO input.")

        opts = parse_text_overlay_options(
            {
                "output_filename": output_filename,
                "font_name": font_name,
                "font_path": font_path,
                "bold": bold,
                "italic": italic,
                "underline": underline,
                "default_x": default_x,
                "default_y": default_y,
                "default_fontsize": default_fontsize,
                "default_fontcolor": default_fontcolor,
                "default_stroke_width": default_stroke_width,
                "default_stroke_color": default_stroke_color,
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

        try:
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
        return (output_video,)
