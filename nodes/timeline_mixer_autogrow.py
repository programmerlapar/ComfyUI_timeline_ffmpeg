import os
import time
from typing import Any

from comfy_api.latest import IO

from .core import (
    MAX_AUTO_GROW_CLIPS,
    audio_to_wav_file,
    autogrow_float_value,
    get_default_output_path,
    mix_timeline_ffmpeg,
    wav_file_to_audio,
)


def _clip_slot_names() -> list[str]:
    return [f"audio_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]


def _timing_inputs_from_kwargs(kwargs: dict[str, Any], prefix: str) -> dict[str, float]:
    return {f"{prefix}_{i}": float(kwargs.get(f"{prefix}_{i}", 0.0) or 0.0) for i in range(1, MAX_AUTO_GROW_CLIPS + 1)}


def _build_timing_float_inputs() -> list[IO.Float.Input]:
    """Typable number fields (Autogrow forces socket-only, so timing uses normal floats)."""
    inputs: list[IO.Float.Input] = []
    for i in range(1, MAX_AUTO_GROW_CLIPS + 1):
        inputs.append(
            IO.Float.Input(
                f"start_{i}",
                default=0.0,
                min=0.0,
                step=0.1,
                optional=True,
                tooltip=f"When audio_{i} begins on the final timeline (seconds). Example: 0, 2.5, 10",
            )
        )
    for i in range(1, MAX_AUTO_GROW_CLIPS + 1):
        inputs.append(
            IO.Float.Input(
                f"end_{i}",
                default=0.0,
                min=0.0,
                step=0.1,
                optional=True,
                tooltip=f"Trim audio_{i} to this many seconds from the start. 0 = use the full clip.",
            )
        )
    return inputs


def _collect_clips_from_autogrow(
    clips: dict[str, Any] | None,
    starts: dict[str, float] | None,
    ends: dict[str, float] | None,
    temp_paths: list[str],
) -> list[tuple[str, float, float, float]]:
    """
    Build mix items from Autogrow dicts. Writes each AUDIO clip to a temp wav.
    Returns list of (path, timeline_start, volume, source_trim_end).
    """
    if not clips:
        raise ValueError("Connect at least one AUDIO clip (audio_1, audio_2, …).")

    resolved: list[tuple[str, float, float, float]] = []
    stamp = int(time.time() * 1000)

    for i, audio_key in enumerate(_clip_slot_names(), start=1):
        if audio_key not in clips or clips[audio_key] is None:
            continue

        audio = clips[audio_key]
        start_key = f"start_{i}"
        end_key = f"end_{i}"

        timeline_start = autogrow_float_value(starts, start_key, 0.0)
        trim_end = autogrow_float_value(ends, end_key, 0.0)

        if timeline_start < 0:
            raise ValueError(f"{start_key} must be >= 0.")

        if trim_end < 0:
            raise ValueError(f"{end_key} must be >= 0 (0 = use full clip length).")

        temp_path = get_default_output_path(f"_timeline_clip_{i}_{stamp}.wav")
        audio_to_wav_file(audio, temp_path)
        temp_paths.append(temp_path)

        resolved.append((temp_path, timeline_start, 1.0, trim_end))

    if not resolved:
        raise ValueError("No connected AUDIO clips found. Plug TTS or other audio into audio_1, audio_2, …")

    return resolved


class TimelineAudioMixerAutogrow(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        clip_names = _clip_slot_names()

        return IO.Schema(
            node_id="TimelineAudioMixerAutogrow",
            display_name="Timeline Audio Mixer (Autogrow) - FFmpeg",
            category="audio/ffmpeg",
            description=(
                "Mix multiple AUDIO inputs on a timeline. Connect audio_1, audio_2, … "
                "Type start_N / end_N as numbers (seconds). end_N trims the source (0 = full clip)."
            ),
            inputs=[
                IO.Autogrow.Input(
                    "clips",
                    template=IO.Autogrow.TemplateNames(
                        IO.Audio.Input("clip"),
                        names=clip_names,
                        min=1,
                    ),
                    tooltip="Connect audio clips. New slots appear as you connect more.",
                ),
                *_build_timing_float_inputs(),
                IO.String.Input("output_filename", default="final_audio.wav"),
                IO.Audio.Input("background_audio", optional=True),
                IO.Boolean.Input("normalize", default=False),
                IO.Int.Input(
                    "sample_rate",
                    default=48000,
                    min=8000,
                    max=192000,
                    step=1000,
                ),
                IO.Int.Input("channels", default=2, min=1, max=2),
            ],
            outputs=[
                IO.Audio.Output(),
                IO.String.Output(display_name="final_audio_path"),
            ],
        )

    @classmethod
    def execute(
        cls,
        clips: dict[str, Any],
        output_filename: str,
        background_audio: dict | None = None,
        normalize: bool = False,
        sample_rate: int = 48000,
        channels: int = 2,
        **kwargs: Any,
    ) -> IO.NodeOutput:
        starts = _timing_inputs_from_kwargs(kwargs, "start")
        ends = _timing_inputs_from_kwargs(kwargs, "end")

        temp_paths: list[str] = []
        background_path = ""
        final_path = ""

        try:
            if background_audio is not None:
                background_path = get_default_output_path(f"_bg_{int(time.time() * 1000)}.wav")
                audio_to_wav_file(background_audio, background_path)
                temp_paths.append(background_path)

            resolved_items = _collect_clips_from_autogrow(clips, starts, ends, temp_paths)

            final_path = mix_timeline_ffmpeg(
                resolved_items,
                output_filename=output_filename,
                background_path=background_path,
                normalize=normalize,
                sample_rate=sample_rate,
                channels=channels,
            )

            audio = wav_file_to_audio(final_path)
            return IO.NodeOutput(audio, final_path)
        finally:
            for path in temp_paths:
                if path and path != final_path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except OSError:
                        pass
