import os

from .core import (
    always_changed,
    mix_timeline_ffmpeg,
    parse_timeline_items,
    resolve_existing_audio_path,
)


class TimelineAudioMixerDynamic:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "timeline_items": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "output/tts_01.wav | 0.0 | 1.0\noutput/tts_02.wav | 2.5 | 1.0",
                    },
                ),
                "output_filename": ("STRING", {"default": "final_audio.wav"}),
            },
            "optional": {
                "background_audio_path": ("STRING", {"default": ""}),
                "normalize": ("BOOLEAN", {"default": False}),
                "sample_rate": ("INT", {"default": 48000, "min": 8000, "max": 192000, "step": 1000}),
                "channels": ("INT", {"default": 2, "min": 1, "max": 2}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("final_audio_path",)
    FUNCTION = "mix"
    CATEGORY = "audio/ffmpeg"

    IS_CHANGED = always_changed

    def mix(
        self,
        timeline_items: str,
        output_filename: str,
        background_audio_path: str = "",
        normalize: bool = False,
        sample_rate: int = 48000,
        channels: int = 2,
    ):
        items = parse_timeline_items(timeline_items)
        if not items:
            raise ValueError("No timeline items provided. Add at least one audio item.")

        background_path = resolve_existing_audio_path(background_audio_path)

        resolved_items: list[tuple[str, float, float, float]] = []
        for file_path, start_seconds, volume in items:
            resolved = resolve_existing_audio_path(file_path)
            if not resolved:
                continue
            if not os.path.exists(resolved):
                raise FileNotFoundError(
                    f"Audio file not found: {resolved}\n\n"
                    "Tip: If you're using a ComfyUI Save Audio node, it may save under output/audio/.\n"
                    "You can enter a prefix like 'output/ComfyUI' and this node will try to pick the newest match."
                )
            if start_seconds < 0:
                raise ValueError(f"Start seconds must be >= 0. Got {start_seconds} for {resolved}")
            resolved_items.append((resolved, float(start_seconds), float(volume), 0.0))

        if not resolved_items:
            raise ValueError("No valid audio items after resolving paths.")

        output_path = mix_timeline_ffmpeg(
            resolved_items,
            output_filename=output_filename,
            background_path=background_path,
            normalize=normalize,
            sample_rate=sample_rate,
            channels=channels,
        )
        return (output_path,)
