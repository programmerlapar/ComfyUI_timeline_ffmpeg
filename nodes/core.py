import json
import os
import subprocess
import sys
import time
from pathlib import Path

try:
    import folder_paths
except Exception:
    folder_paths = None


COMFY_ROOT = Path(__file__).resolve().parents[3]


def resolve_path(path_text: str) -> str:
    path_text = (path_text or "").strip().strip('"')

    if not path_text:
        return ""

    path = Path(path_text)

    if path.is_absolute():
        return str(path)

    return str((COMFY_ROOT / path).resolve())


def get_default_output_path(filename: str) -> str:
    if folder_paths:
        output_dir = Path(folder_paths.get_output_directory())
    else:
        output_dir = COMFY_ROOT / "output"

    output_dir.mkdir(parents=True, exist_ok=True)
    normalized = (filename or "").strip().replace("\\", "/")
    if normalized.startswith("output/"):
        normalized = normalized[len("output/") :]
    basename = Path(normalized).name if normalized else "output.mp4"
    return str(output_dir / basename)


def get_output_dir() -> Path:
    if folder_paths:
        return Path(folder_paths.get_output_directory())
    return COMFY_ROOT / "output"


_AUDIO_EXTS = {".wav", ".flac", ".mp3", ".opus", ".ogg", ".m4a", ".aac", ".wma"}


def resolve_existing_audio_path(path_text: str) -> str:
    """
    Resolve an audio path. If the resolved path doesn't exist, try to interpret it as a
    ComfyUI-style filename_prefix (e.g. "output/ComfyUI") and find the newest matching
    audio file under the output directory (including subfolders like output/audio/).
    """
    resolved = resolve_path(path_text)
    if not resolved:
        return ""

    p = Path(resolved)
    if p.exists() and p.is_file():
        return str(p)

    # If it's a directory, also treat as a "prefix search root"
    output_dir = get_output_dir()

    # Many nodes save under output/audio/<prefix>_00001_.flac etc.
    # If user passed "output/ComfyUI", we search for "ComfyUI*" anywhere under output/.
    prefix = p.name

    candidates: list[Path] = []
    try:
        for f in output_dir.rglob(f"{prefix}*"):
            if f.is_file() and f.suffix.lower() in _AUDIO_EXTS:
                candidates.append(f)
    except Exception:
        candidates = []

    if candidates:
        newest = max(candidates, key=lambda x: x.stat().st_mtime)
        return str(newest)

    return str(p)


def run_command(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            shell=False,
        )
    except FileNotFoundError as e:
        exe = command[0] if command else "ffmpeg"
        raise RuntimeError(
            f"Executable not found: {exe}\n\n"
            "FFmpeg is required for these nodes.\n\n"
            "Fix:\n"
            "- Install FFmpeg and make sure `ffmpeg` is available on your PATH.\n"
            "- Verify in a terminal: ffmpeg -version\n"
        ) from e

    if result.returncode != 0:
        raise RuntimeError(
            "FFmpeg failed.\n\n"
            f"Command:\n{' '.join(command)}\n\n"
            f"STDERR:\n{result.stderr}"
        )

    return result.stdout


def parse_timeline_items(timeline_items_text: str) -> list[tuple[str, float, float]]:
    """
    Returns list of (path, start_seconds, volume).

    Accepts either:
    - JSON: [{"path": "output/a.wav", "start": 1.2, "volume": 1.0}, ...]
    - Multiline: each line "path | start_seconds | volume"
      volume optional (defaults to 1.0). Separator can be '|' or ',' or whitespace.
    """
    text = (timeline_items_text or "").strip()
    if not text:
        return []

    # JSON mode
    if text.startswith("[") or text.startswith("{"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON for timeline items: {e}") from e

        if isinstance(data, dict):
            data = [data]

        if not isinstance(data, list):
            raise ValueError("Timeline JSON must be a list (or a single object).")

        items: list[tuple[str, float, float]] = []
        for idx, obj in enumerate(data, start=1):
            if not isinstance(obj, dict):
                raise ValueError(f"Timeline item #{idx} must be an object.")
            path = str(obj.get("path") or obj.get("file") or obj.get("audio") or "").strip()
            if not path:
                raise ValueError(f"Timeline item #{idx} is missing 'path'.")
            start = float(obj.get("start", obj.get("start_seconds", 0.0)))
            volume = float(obj.get("volume", 1.0))
            items.append((path, start, volume))
        return items

    # Multiline mode
    items: list[tuple[str, float, float]] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        # Prefer explicit separators first
        if "|" in line:
            parts = [p.strip() for p in line.split("|")]
        elif "," in line:
            parts = [p.strip() for p in line.split(",")]
        else:
            parts = line.split()

        if len(parts) < 2:
            raise ValueError(
                "Each timeline line must be: path | start_seconds | volume(optional). "
                f"Bad line {line_no}: {raw_line!r}"
            )

        path = parts[0]
        start = float(parts[1])
        volume = float(parts[2]) if len(parts) >= 3 and parts[2] != "" else 1.0
        items.append((path, start, volume))

    return items


# text, start_seconds, end_seconds (0 = until video ends), x, y, fontsize (0 = default), fontcolor
TextTimelineItem = tuple[str, float, float, str, str, int, str]


def _parse_text_timeline_object(obj: dict, idx: int) -> TextTimelineItem:
    if not isinstance(obj, dict):
        raise ValueError(f"Text timeline item #{idx} must be an object.")

    text = str(obj.get("text") or obj.get("label") or "").strip()
    if not text:
        raise ValueError(f"Text timeline item #{idx} is missing 'text'.")

    start = float(obj.get("start", obj.get("start_seconds", 0.0)))
    end = float(obj.get("end", obj.get("end_seconds", 0.0)))

    x_raw = obj.get("x", "")
    y_raw = obj.get("y", "")
    x = str(x_raw).strip() if x_raw not in (None, "") else ""
    y = str(y_raw).strip() if y_raw not in (None, "") else ""

    fontsize_raw = obj.get("fontsize", obj.get("font_size", 0))
    fontsize = int(fontsize_raw) if fontsize_raw not in (None, "") else 0

    fontcolor = str(obj.get("fontcolor", obj.get("color", "")) or "").strip()

    if start < 0:
        raise ValueError(f"Text timeline item #{idx}: start must be >= 0.")
    if end < 0:
        raise ValueError(f"Text timeline item #{idx}: end must be >= 0.")
    if end > 0 and end <= start:
        raise ValueError(f"Text timeline item #{idx}: end must be greater than start (or 0 for no end).")

    return (text, start, end, x, y, fontsize, fontcolor)


def parse_text_timeline_items(timeline_items_text: str) -> list[TextTimelineItem]:
    """
    Returns list of (text, start_seconds, end_seconds, x, y, fontsize, fontcolor).

    end_seconds = 0 means show from start until the video ends.
    Empty x/y/fontcolor and fontsize=0 use node defaults when rendering.

    Accepts either:
    - JSON: [{"text": "Hello", "start": 0.0, "end": 3.0}, ...]
    - Multiline: each line "text | start_seconds | end_seconds(optional) | x | y | fontsize | fontcolor"
    """
    text = (timeline_items_text or "").strip()
    if not text:
        return []

    if text.startswith("[") or text.startswith("{"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON for text timeline items: {e}") from e

        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            raise ValueError("Text timeline JSON must be a list (or a single object).")

        return [_parse_text_timeline_object(obj, idx) for idx, obj in enumerate(data, start=1)]

    items: list[TextTimelineItem] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if "|" in line:
            parts = [p.strip() for p in line.split("|")]
        elif "," in line:
            parts = [p.strip() for p in line.split(",")]
        else:
            parts = line.split()

        if len(parts) < 2:
            raise ValueError(
                "Each text timeline line must be: text | start_seconds | end_seconds(optional) | "
                "x | y | fontsize | fontcolor. "
                f"Bad line {line_no}: {raw_line!r}"
            )

        label = parts[0]
        start = float(parts[1])
        end = float(parts[2]) if len(parts) >= 3 and parts[2] != "" else 0.0
        x = parts[3] if len(parts) >= 4 else ""
        y = parts[4] if len(parts) >= 5 else ""
        fontsize = int(parts[5]) if len(parts) >= 6 and parts[5] != "" else 0
        fontcolor = parts[6] if len(parts) >= 7 else ""

        items.append(_parse_text_timeline_object(
            {
                "text": label,
                "start": start,
                "end": end,
                "x": x,
                "y": y,
                "fontsize": fontsize,
                "fontcolor": fontcolor,
            },
            line_no,
        ))

    return items


def find_default_font_path() -> str:
    candidates = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return ""


FONT_EXTENSIONS = {".ttf", ".otf", ".ttc"}

TEXT_OVERLAY_OUTPUT_FILENAME = "video_with_text.mp4"
TEXT_OVERLAY_DEFAULT_X = "(w-text_w)/2"
TEXT_OVERLAY_DEFAULT_Y = "h-th-50"
TEXT_OVERLAY_DEFAULT_FONTSIZE = 48
TEXT_OVERLAY_DEFAULT_FONTCOLOR = "#FFFFFF"
TEXT_OVERLAY_DEFAULT_STROKE_WIDTH = 0
TEXT_OVERLAY_DEFAULT_STROKE_COLOR = "#000000"
TEXT_OVERLAY_VIDEO_CODEC = "libx264"
TEXT_OVERLAY_CRF = 23
TEXT_OVERLAY_PRESET = "medium"
TEXT_OVERLAY_TEXT_ITEMS_DEFAULT = "Hello world | 0 | 3\nSecond caption | 5 | 8"
TEXT_OVERLAY_TEXT_SLOT_DEFAULT = "Hello world"
MUX_OUTPUT_FILENAME = "final_video.mp4"
MUX_AUDIO_PATH_DEFAULT = "output/final_audio.wav"
VALID_X264_PRESETS = frozenset(
    {
        "ultrafast",
        "superfast",
        "veryfast",
        "faster",
        "fast",
        "medium",
        "slow",
        "slower",
        "veryslow",
    }
)


def _is_usable_string(value: object) -> bool:
    if value is None:
        return False
    text = str(value).strip()
    if not text:
        return False
    return text not in ("0", "0.0")


def normalize_output_basename(filename: object, fallback: str) -> str:
    name = str(filename or "").strip().replace("\\", "/")
    if name.startswith("output/"):
        name = name[len("output/") :]
    basename = Path(name).name if name else ""
    return basename or fallback


def _parse_bool_option(value: object, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("1", "true", "yes", "on"):
        return True
    if text in ("0", "false", "no", "off", ""):
        return False
    return default


def _estimate_text_width(text: str, font_path: str, fontsize: int) -> int:
    try:
        from PIL import ImageFont

        font = ImageFont.truetype(font_path, fontsize)
        if hasattr(font, "getlength"):
            return max(1, int(font.getlength(text)))
        bbox = font.getbbox(text)
        return max(1, int(bbox[2] - bbox[0]))
    except Exception:
        return max(1, int(len(text) * fontsize * 0.55))


def _is_graph_link(value: object) -> bool:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return False
    try:
        int(value[0])
        int(value[1])
        return True
    except (TypeError, ValueError):
        return False


def _has_video_input(kwargs: dict) -> bool:
    """True when a VIDEO value or graph link is present."""
    video = kwargs.get("video")
    if video is None:
        return False
    if _is_graph_link(video):
        return True
    return True


def _has_text_input(kwargs: dict) -> bool:
    """True when text slots are connected, typed, or timeline text is provided."""
    texts = kwargs.get("texts")
    if isinstance(texts, dict):
        for value in texts.values():
            if value in (None, ""):
                continue
            if _is_graph_link(value):
                return True
            if str(value).strip():
                return True

    for key, value in kwargs.items():
        key_str = str(key)
        if not (key_str.startswith("text_") or key_str == "text"):
            continue
        if value in (None, ""):
            continue
        if _is_graph_link(value):
            return True
        if str(value).strip():
            return True

    if parse_text_timeline_items(str(kwargs.get("text_items") or "")):
        return True

    return False


def validate_text_overlay_inputs(kwargs: dict, *, require_video: bool = False, require_text: bool = False) -> bool | str:
    """Return True if valid, or an error message string for ComfyUI validation."""
    from .fonts import looks_like_font_path, normalize_font_inputs

    # Linked VIDEO/TEXT inputs are often not materialized during validate_inputs.
    # ComfyUI already verifies required sockets; defer strict checks to execute.
    if require_video and not _has_video_input(kwargs):
        return "Connect a VIDEO input."

    if require_text and not _has_text_input(kwargs):
        return "No text items provided. Connect text_1 or add timeline lines."

    normalized = normalize_font_inputs(kwargs)
    override = normalized["font_path"]
    if looks_like_font_path(override) and not os.path.isfile(override.replace("\\", "/")):
        if not os.path.isfile(override):
            return f"Font file not found: {override}"

    return True


def parse_text_overlay_options(kwargs: dict) -> dict[str, object]:
    from .fonts import looks_like_font_path, normalize_font_inputs, resolve_font_by_name

    normalized = normalize_font_inputs(kwargs)
    font_name = normalized["font_name"]
    font_path_override = normalized["font_path"]

    bold = _parse_bool_option(kwargs.get("bold"), False)
    italic = _parse_bool_option(kwargs.get("italic"), False)

    if looks_like_font_path(font_path_override) and os.path.isfile(font_path_override):
        font_path = resolve_font_by_name(
            font_name,
            bold=bold,
            italic=italic,
            font_path_override=font_path_override,
        )
    else:
        font_path = resolve_font_by_name(
            font_name,
            bold=bold,
            italic=italic,
            font_path_override="",
        )

    if not os.path.isfile(str(font_path)):
        raise FileNotFoundError(
            f"Font file not found for family '{font_name}'.\n\n"
            f"Resolved path: {font_path}\n\n"
            "Pick another font_name or set font_path to a valid .ttf/.otf file."
        )

    default_x = kwargs.get("default_x")
    if not _is_usable_string(default_x):
        default_x = TEXT_OVERLAY_DEFAULT_X

    default_y = kwargs.get("default_y")
    if not _is_usable_string(default_y):
        default_y = TEXT_OVERLAY_DEFAULT_Y

    try:
        default_fontsize = int(kwargs.get("default_fontsize", TEXT_OVERLAY_DEFAULT_FONTSIZE))
    except (TypeError, ValueError):
        default_fontsize = TEXT_OVERLAY_DEFAULT_FONTSIZE
    if default_fontsize < 8:
        default_fontsize = TEXT_OVERLAY_DEFAULT_FONTSIZE

    default_fontcolor = kwargs.get("default_fontcolor")
    if not _is_usable_string(default_fontcolor) and not str(default_fontcolor or "").strip().startswith("#"):
        default_fontcolor = TEXT_OVERLAY_DEFAULT_FONTCOLOR
    default_fontcolor = normalize_drawtext_color(str(default_fontcolor).strip())

    try:
        default_stroke_width = int(kwargs.get("default_stroke_width", TEXT_OVERLAY_DEFAULT_STROKE_WIDTH))
    except (TypeError, ValueError):
        default_stroke_width = TEXT_OVERLAY_DEFAULT_STROKE_WIDTH
    if default_stroke_width < 0:
        default_stroke_width = TEXT_OVERLAY_DEFAULT_STROKE_WIDTH

    default_stroke_color = kwargs.get("default_stroke_color")
    if not _is_usable_string(default_stroke_color) and not str(default_stroke_color or "").strip().startswith("#"):
        default_stroke_color = TEXT_OVERLAY_DEFAULT_STROKE_COLOR
    default_stroke_color = normalize_drawtext_color(str(default_stroke_color).strip())

    video_codec = kwargs.get("video_codec")
    if not _is_usable_string(video_codec):
        video_codec = TEXT_OVERLAY_VIDEO_CODEC

    try:
        crf = int(kwargs.get("crf", TEXT_OVERLAY_CRF))
    except (TypeError, ValueError):
        crf = TEXT_OVERLAY_CRF
    if crf <= 0 or crf > 51:
        crf = TEXT_OVERLAY_CRF

    preset = kwargs.get("preset")
    if not _is_usable_string(preset) or preset not in VALID_X264_PRESETS:
        preset = TEXT_OVERLAY_PRESET

    output_filename = normalize_output_basename(
        kwargs.get("output_filename", TEXT_OVERLAY_OUTPUT_FILENAME),
        TEXT_OVERLAY_OUTPUT_FILENAME,
    )

    return {
        "font_name": str(font_name).strip(),
        "font_path": str(font_path).strip(),
        "default_x": str(default_x).strip(),
        "default_y": str(default_y).strip(),
        "default_fontsize": default_fontsize,
        "default_fontcolor": default_fontcolor,
        "default_stroke_width": default_stroke_width,
        "default_stroke_color": default_stroke_color,
        "bold": _parse_bool_option(kwargs.get("bold"), False),
        "italic": _parse_bool_option(kwargs.get("italic"), False),
        "underline": _parse_bool_option(kwargs.get("underline"), False),
        "video_codec": str(video_codec).strip(),
        "crf": crf,
        "preset": str(preset).strip(),
        "output_filename": output_filename,
    }


def get_ui_font_default() -> str:
    found = find_default_font_path()
    if found:
        return found
    if os.name == "nt":
        return "C:/Windows/Fonts/arial.ttf"
    if sys.platform == "darwin":
        return "/System/Library/Fonts/Supplemental/Arial.ttf"
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def resolve_font_path(font_path: str) -> str:
    cleaned = (font_path or "").strip().strip('"')
    if cleaned:
        candidate = resolve_path(cleaned)
        if os.path.isfile(candidate) and Path(candidate).suffix.lower() in FONT_EXTENSIONS:
            return candidate

    found = find_default_font_path()
    if found:
        return found

    raise FileNotFoundError(
        "No font file found for drawtext.\n\n"
        f"font_path was: {cleaned or '(empty)'}\n\n"
        "Set font_path to a .ttf file (e.g. C:/Windows/Fonts/arial.ttf on Windows)."
    )


def format_drawtext_fontfile(path: str) -> str:
    """
    Format fontfile= for FFmpeg drawtext on Windows and Unix.

    On Windows, the drive colon must be escaped inside single-quoted path:
    fontfile='C\\:/Windows/Fonts/arial.ttf'
    """
    normalized = path.replace("\\", "/")
    if len(normalized) >= 2 and normalized[1] == ":":
        normalized = normalized[0] + "\\:" + normalized[2:]
    normalized = normalized.replace("'", "'\\''")
    return f"fontfile='{normalized}'"


def normalize_drawtext_color(color: str) -> str:
    """Convert #RRGGBB (or named colors) to FFmpeg drawtext fontcolor value."""
    value = (color or "").strip()
    if not value or value in ("0", "0.0"):
        return "0xFFFFFFFF"

    if value.startswith("#"):
        hexdigits = value[1:]
        if len(hexdigits) == 3:
            hexdigits = "".join(ch * 2 for ch in hexdigits)
        if len(hexdigits) == 6:
            return f"0x{hexdigits.upper()}FF"
        if len(hexdigits) == 8:
            return f"0x{hexdigits.upper()}"

    if value.startswith("0x"):
        return value

    named = value.lower()
    if named == "white":
        return "0xFFFFFFFF"
    if named == "black":
        return "0x000000FF"

    return value


def escape_drawtext_value(value: str) -> str:
    escaped = value.replace("\\", "\\\\")
    escaped = escaped.replace(":", "\\:")
    escaped = escaped.replace("'", "\\'")
    escaped = escaped.replace("%", "\\%")
    return escaped


def _drawbox_x_expr(x_expr: str, text_width: int) -> str:
    """drawbox cannot use drawtext's text_w; use a fixed width estimate when centered."""
    normalized = (x_expr or "").strip().replace(" ", "")
    if normalized in ("(w-text_w)/2", "(w-text_w)/2.0"):
        return f"(w-{text_width})/2"
    if "text_w" in x_expr:
        return x_expr.replace("text_w", str(text_width))
    return x_expr


def _drawbox_underline_y_expr(y_expr: str, fontsize: int, thickness: int) -> str:
    """
    Position underline drawbox below drawtext.

    drawtext y is the top of the text box; drawbox has no ``th`` variable, so replace
    ``th`` with fontsize and offset by one line height.
    """
    top = (y_expr or "").replace("th", str(fontsize))
    return f"{top}+{fontsize}-{thickness}"


def build_drawtext_filter(
    items: list[TextTimelineItem],
    font_path: str,
    default_x: str = "(w-text_w)/2",
    default_y: str = "h-th-50",
    default_fontsize: int = 48,
    default_fontcolor: str = "white",
    default_stroke_width: int = 0,
    default_stroke_color: str = "black",
    underline: bool = False,
) -> str:
    if not items:
        raise ValueError("No text items to render.")

    if not font_path:
        font_path = find_default_font_path()
    if not font_path:
        raise FileNotFoundError(
            "No font file found for drawtext.\n\n"
            "Set font_path to a .ttf file (e.g. C:/Windows/Fonts/arial.ttf on Windows)."
        )

    font_arg = format_drawtext_fontfile(font_path)
    default_color = normalize_drawtext_color(default_fontcolor)
    stroke_width = max(0, int(default_stroke_width))
    stroke_color = normalize_drawtext_color(default_stroke_color)
    stroke_args = ""
    if stroke_width > 0:
        stroke_args = f":borderw={stroke_width}:bordercolor={stroke_color}"
    filters: list[str] = []

    for text, start, end, x, y, fontsize, fontcolor in items:
        x_expr = x if x else default_x
        y_expr = y if y else default_y
        size = int(fontsize) if int(fontsize) > 0 else int(default_fontsize)
        color = normalize_drawtext_color(fontcolor) if fontcolor else default_color
        if str(fontcolor).strip() in ("", "0", "0.0") or (
            str(fontcolor).strip().isdigit() and not str(fontcolor).strip().startswith("#")
        ):
            color = default_color

        if end > 0:
            enable = f"enable='between(t\\,{start}\\,{end})'"
        else:
            enable = f"enable='gte(t\\,{start})'"

        filters.append(
            "drawtext="
            f"{font_arg}:"
            f"text='{escape_drawtext_value(text)}':"
            f"x={x_expr}:"
            f"y={y_expr}:"
            f"fontsize={size}:"
            f"fontcolor={color}"
            f"{stroke_args}:"
            f"{enable}"
        )

        if underline:
            text_width = _estimate_text_width(text, font_path, size)
            thickness = max(2, size // 14)
            x_line = _drawbox_x_expr(x_expr, text_width)
            y_line = _drawbox_underline_y_expr(y_expr, size, thickness)
            filters.append(
                "drawbox="
                f"x={x_line}:"
                f"y={y_line}:"
                f"w={text_width}:"
                f"h={thickness}:"
                f"color={color}:"
                f"t=fill:"
                f"{enable}"
            )

    return ",".join(filters)


def apply_text_timeline_ffmpeg(
    video_path: str,
    text_items: list[TextTimelineItem],
    output_filename: str,
    font_path: str = "",
    default_x: str = "(w-text_w)/2",
    default_y: str = "h-th-50",
    default_fontsize: int = 48,
    default_fontcolor: str = "white",
    default_stroke_width: int = 0,
    default_stroke_color: str = "black",
    underline: bool = False,
    video_codec: str = "libx264",
    crf: int = 23,
    preset: str = "medium",
) -> str:
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    resolved_font = resolve_font_path(font_path)
    if not os.path.isfile(resolved_font):
        raise FileNotFoundError(
            f"Font file not found: {resolved_font}\n\n"
            "Set font_path to a .ttf file (e.g. C:/Windows/Fonts/arial.ttf on Windows)."
        )

    vf = build_drawtext_filter(
        text_items,
        font_path=resolved_font,
        default_x=default_x,
        default_y=default_y,
        default_fontsize=default_fontsize,
        default_fontcolor=default_fontcolor,
        default_stroke_width=default_stroke_width,
        default_stroke_color=default_stroke_color,
        underline=underline,
    )

    output_path = get_default_output_path(output_filename)
    command = [
        "ffmpeg",
        "-y",
        "-i",
        video_path,
        "-vf",
        vf,
        "-c:v",
        video_codec,
        "-crf",
        str(int(crf)),
        "-preset",
        preset,
        "-c:a",
        "copy",
        output_path,
    ]
    run_command(command)
    return output_path


MAX_AUTO_GROW_CLIPS = 16
AUTOGROW_AUDIO_NAMES = [f"audio_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]
AUTOGROW_START_NAMES = [f"start_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]
AUTOGROW_END_NAMES = [f"end_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]


def autogrow_float_value(values: dict | None, key: str, default: float = 0.0) -> float:
    if not values or key not in values or values[key] is None:
        return default
    return float(values[key])


def autogrow_string_value(values: dict | None, key: str, default: str = "") -> str:
    if not values or key not in values or values[key] is None:
        return default
    return str(values[key]).strip()


TEXT_AUTO_GROW_NAMES = [f"text_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]


def build_text_items_from_autogrow(
    texts: dict[str, str] | None,
    starts: dict[str, float] | None,
    ends: dict[str, float] | None,
) -> list[TextTimelineItem]:
    if not texts:
        raise ValueError("Connect or enter at least one text slot (text_1, text_2, …).")

    items: list[TextTimelineItem] = []
    for i, text_key in enumerate(TEXT_AUTO_GROW_NAMES, start=1):
        if text_key not in texts or texts[text_key] is None:
            continue

        label = autogrow_string_value(texts, text_key)
        if not label:
            continue

        start_key = f"start_{i}"
        end_key = f"end_{i}"
        start = autogrow_float_value(starts, start_key, 0.0)
        end = autogrow_float_value(ends, end_key, 0.0)

        if start < 0:
            raise ValueError(f"{start_key} must be >= 0.")
        if end < 0:
            raise ValueError(f"{end_key} must be >= 0 (0 = show until video ends).")
        if end > 0 and end <= start:
            raise ValueError(f"{end_key} must be greater than {start_key} (or 0 for no end).")

        items.append((label, start, end, "", "", 0, ""))

    if not items:
        raise ValueError("No text entries found. Connect strings to text_1, text_2, … or type text in the slots.")

    return items


def mix_timeline_ffmpeg(
    resolved_items: list[tuple[str, float, float, float]],
    output_filename: str,
    background_path: str = "",
    normalize: bool = False,
    sample_rate: int = 48000,
    channels: int = 2,
) -> str:
    """
    Mix audio files on a timeline via FFmpeg.

    Each item is (file_path, timeline_start_seconds, volume, source_trim_end_seconds).
    source_trim_end_seconds: trim source to this length from t=0; 0 = use full clip.
    """
    if not resolved_items:
        raise ValueError("No audio clips to mix.")

    command = ["ffmpeg", "-y"]

    input_index = 0
    background_index = None
    if background_path:
        if not os.path.exists(background_path):
            raise FileNotFoundError(f"Background audio file not found: {background_path}")
        command.extend(["-i", background_path])
        background_index = input_index
        input_index += 1

    item_indexes: list[int] = []
    for file_path, _, _, _ in resolved_items:
        command.extend(["-i", file_path])
        item_indexes.append(input_index)
        input_index += 1

    filter_parts: list[str] = []
    mix_inputs: list[str] = []
    channel_layout = "mono" if int(channels) == 1 else "stereo"

    if background_index is not None:
        bg_label = "bg"
        filter_parts.append(
            f"[{background_index}:a]aformat=sample_rates={int(sample_rate)}:channel_layouts={channel_layout}[{bg_label}]"
        )
        mix_inputs.append(f"[{bg_label}]")

    for i, ((_, start_seconds, volume, trim_end), ffmpeg_input_index) in enumerate(
        zip(resolved_items, item_indexes), start=1
    ):
        delay_ms = int(round(start_seconds * 1000))
        label = f"a{i}"
        chain = (
            f"[{ffmpeg_input_index}:a]"
            f"aformat=sample_rates={int(sample_rate)}:channel_layouts={channel_layout}"
        )
        if trim_end > 0:
            chain += f",atrim=0:{float(trim_end)},asetpts=PTS-STARTPTS"
        chain += f",adelay={delay_ms}:all=1"
        if volume != 1.0:
            chain += f",volume={volume}"
        chain += f"[{label}]"
        filter_parts.append(chain)
        mix_inputs.append(f"[{label}]")

    total_inputs = len(mix_inputs)
    if total_inputs == 1:
        filter_complex = ";".join(filter_parts) + f";{mix_inputs[0]}anull[out]"
    else:
        filter_complex = (
            ";".join(filter_parts)
            + ";"
            + "".join(mix_inputs)
            + f"amix=inputs={total_inputs}:duration=longest:normalize={1 if normalize else 0}[out]"
        )

    output_path = get_default_output_path(output_filename)
    command.extend(
        [
            "-filter_complex",
            filter_complex,
            "-map",
            "[out]",
            "-ar",
            str(int(sample_rate)),
            "-ac",
            str(int(channels)),
            output_path,
        ]
    )
    run_command(command)
    return output_path


def ensure_torchaudio():
    try:
        import torch  # noqa: F401
        import torchaudio  # noqa: F401
    except Exception as e:
        raise RuntimeError(
            "This node requires torch + torchaudio (they normally ship with ComfyUI). "
            "Install them and restart ComfyUI."
        ) from e


def audio_to_wav_file(audio: dict, output_path: str) -> str:
    """
    Save ComfyUI AUDIO dict to a wav file.
    Expects: audio = {"waveform": Tensor[B,C,T], "sample_rate": int}
    Saves only the first batch item.
    """
    ensure_torchaudio()
    import torch
    import torchaudio

    if audio is None:
        raise ValueError("Audio input is None.")
    if "waveform" not in audio or "sample_rate" not in audio:
        raise ValueError("Audio input must be a dict with keys: 'waveform', 'sample_rate'.")

    waveform = audio["waveform"]
    sample_rate = int(audio["sample_rate"])

    if not isinstance(waveform, torch.Tensor):
        raise ValueError("audio['waveform'] must be a torch.Tensor.")
    if waveform.ndim != 3:
        raise ValueError(f"audio['waveform'] must have shape [B,C,T]. Got {tuple(waveform.shape)}")
    if waveform.shape[0] < 1:
        raise ValueError("audio['waveform'] batch dimension is empty.")

    wav = waveform[0].detach().cpu().to(torch.float32)  # [C,T]
    os.makedirs(str(Path(output_path).parent), exist_ok=True)
    torchaudio.save(output_path, wav, sample_rate, encoding="PCM_S", bits_per_sample=16)
    return output_path


def wav_file_to_audio(path: str) -> dict:
    ensure_torchaudio()
    import torchaudio

    if not os.path.exists(path):
        raise FileNotFoundError(f"Audio file not found: {path}")

    wav, sr = torchaudio.load(path)  # [C,T]
    return {"waveform": wav.unsqueeze(0), "sample_rate": int(sr)}


def always_changed(**_kwargs):
    return time.time()

