import time

from .core import (
    always_changed,
    audio_to_wav_file,
    get_default_output_path,
    wav_file_to_audio,
)
from .dynamic_mixer_path import TimelineAudioMixerDynamic


class AudioToWavPath:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
                "output_filename": ("STRING", {"default": "audio.wav"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("audio_path",)
    FUNCTION = "save"
    CATEGORY = "audio/ffmpeg"

    IS_CHANGED = always_changed

    def save(self, audio, output_filename):
        output_path = get_default_output_path(output_filename)
        audio_to_wav_file(audio, output_path)
        return (output_path,)


class TimelineAudioMixerDynamicAudio:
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
                "background_audio": ("AUDIO",),
                "background_audio_path": ("STRING", {"default": ""}),
                "normalize": ("BOOLEAN", {"default": False}),
                "sample_rate": ("INT", {"default": 48000, "min": 8000, "max": 192000, "step": 1000}),
                "channels": ("INT", {"default": 2, "min": 1, "max": 2}),
            },
        }

    RETURN_TYPES = ("AUDIO", "STRING")
    RETURN_NAMES = ("audio", "final_audio_path")
    FUNCTION = "mix"
    CATEGORY = "audio/ffmpeg"

    IS_CHANGED = always_changed

    def mix(
        self,
        timeline_items: str,
        output_filename: str,
        background_audio=None,
        background_audio_path: str = "",
        normalize: bool = False,
        sample_rate: int = 48000,
        channels: int = 2,
    ):
        if background_audio is not None:
            bg_path = get_default_output_path(f"_bg_{int(time.time() * 1000)}.wav")
            audio_to_wav_file(background_audio, bg_path)
            background_audio_path = bg_path

        path_node = TimelineAudioMixerDynamic()
        (final_path,) = path_node.mix(
            timeline_items=timeline_items,
            output_filename=output_filename,
            background_audio_path=background_audio_path,
            normalize=normalize,
            sample_rate=sample_rate,
            channels=channels,
        )

        audio = wav_file_to_audio(final_path)
        return (audio, final_path)

