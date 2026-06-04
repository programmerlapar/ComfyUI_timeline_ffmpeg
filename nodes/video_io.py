import io
import os
import time
from typing import Any

try:
    from comfy_api.latest._input_impl.video_types import VideoFromFile
except Exception:
    VideoFromFile = None  # type: ignore[misc, assignment]

from .core import TextTimelineItem, apply_text_timeline_ffmpeg, get_default_output_path, resolve_path, run_command


def ensure_video_api() -> None:
    if VideoFromFile is None:
        raise RuntimeError(
            "ComfyUI VIDEO type support is not available.\n\n"
            "Update ComfyUI to a recent build with native VIDEO inputs/outputs."
        )


def materialize_video_input(video: Any, temp_prefix: str = "_timeline_video_in") -> tuple[str, bool]:
    """
    Resolve a ComfyUI VIDEO input to a local file path for FFmpeg.

    Returns (path, is_temp). Delete temp files when is_temp is True.
    """
    if video is None:
        raise ValueError("Video input is required.")

    get_stream_source = getattr(video, "get_stream_source", None)
    if not callable(get_stream_source):
        raise TypeError("Video input must provide get_stream_source().")

    source = get_stream_source()
    if isinstance(source, str) and os.path.isfile(source):
        return source, False

    temp_path = get_default_output_path(f"{temp_prefix}_{int(time.time() * 1000)}.mp4")

    if isinstance(source, io.BytesIO):
        source.seek(0)
        with open(temp_path, "wb") as handle:
            handle.write(source.read())
        return temp_path, True

    save_to = getattr(video, "save_to", None)
    if callable(save_to):
        save_to(temp_path)
        return temp_path, True

    raise TypeError("Unsupported video input source for FFmpeg processing.")


def video_from_path(path: str) -> Any:
    ensure_video_api()
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Video file not found: {path}")
    return VideoFromFile(path)


def overlay_text_timeline_on_video(
    video: Any,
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
) -> Any:
    input_path, input_is_temp = materialize_video_input(video)
    try:
        output_path = apply_text_timeline_ffmpeg(
            input_path,
            text_items,
            output_filename=output_filename,
            font_path=font_path,
            default_x=default_x,
            default_y=default_y,
            default_fontsize=default_fontsize,
            default_fontcolor=default_fontcolor,
            default_stroke_width=default_stroke_width,
            default_stroke_color=default_stroke_color,
            underline=underline,
            video_codec=video_codec,
            crf=crf,
            preset=preset,
        )
        return video_from_path(output_path)
    finally:
        if input_is_temp and os.path.exists(input_path):
            try:
                os.remove(input_path)
            except OSError:
                pass


def mux_timeline_audio_to_video(
    video: Any,
    audio_path: str,
    output_filename: str,
) -> Any:
    resolved_audio_path = resolve_path(audio_path)
    if not os.path.exists(resolved_audio_path):
        raise FileNotFoundError(f"Audio file not found: {resolved_audio_path}")

    input_path, input_is_temp = materialize_video_input(video, temp_prefix="_timeline_mux_in")
    output_path = get_default_output_path(output_filename)

    command = [
        "ffmpeg",
        "-y",
        "-i",
        input_path,
        "-i",
        resolved_audio_path,
        "-c:v",
        "copy",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-shortest",
        output_path,
    ]

    try:
        run_command(command)
        return video_from_path(output_path)
    finally:
        if input_is_temp and os.path.exists(input_path):
            try:
                os.remove(input_path)
            except OSError:
                pass
