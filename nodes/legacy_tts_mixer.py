import os

from .core import always_changed, get_default_output_path, resolve_existing_audio_path, run_command


class TimelineTTSMixer:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "tts_1_path": ("STRING", {"default": "output/tts_01.wav"}),
                "tts_1_start_seconds": ("FLOAT", {"default": 0.0, "min": 0.0, "step": 0.1}),
                "output_filename": ("STRING", {"default": "final_audio.wav"}),
                "background_audio_path": ("STRING", {"default": ""}),
            },
            "optional": {
                "tts_2_path": ("STRING", {"default": ""}),
                "tts_2_start_seconds": ("FLOAT", {"default": 0.0, "min": 0.0, "step": 0.1}),
                "tts_3_path": ("STRING", {"default": ""}),
                "tts_3_start_seconds": ("FLOAT", {"default": 0.0, "min": 0.0, "step": 0.1}),
                "tts_4_path": ("STRING", {"default": ""}),
                "tts_4_start_seconds": ("FLOAT", {"default": 0.0, "min": 0.0, "step": 0.1}),
                "tts_5_path": ("STRING", {"default": ""}),
                "tts_5_start_seconds": ("FLOAT", {"default": 0.0, "min": 0.0, "step": 0.1}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("final_audio_path",)
    FUNCTION = "mix"
    CATEGORY = "audio/ffmpeg"

    IS_CHANGED = always_changed

    def mix(
        self,
        tts_1_path,
        tts_1_start_seconds,
        output_filename,
        background_audio_path="",
        tts_2_path="",
        tts_2_start_seconds=0.0,
        tts_3_path="",
        tts_3_start_seconds=0.0,
        tts_4_path="",
        tts_4_start_seconds=0.0,
        tts_5_path="",
        tts_5_start_seconds=0.0,
    ):
        tts_items = [
            (tts_1_path, tts_1_start_seconds),
            (tts_2_path, tts_2_start_seconds),
            (tts_3_path, tts_3_start_seconds),
            (tts_4_path, tts_4_start_seconds),
            (tts_5_path, tts_5_start_seconds),
        ]

        background_path = resolve_existing_audio_path(background_audio_path)
        audio_items: list[tuple[str, float]] = []

        for file_path, start_seconds in tts_items:
            resolved = resolve_existing_audio_path(file_path)
            if not resolved:
                continue
            if not os.path.exists(resolved):
                raise FileNotFoundError(f"Audio file not found: {resolved}")
            audio_items.append((resolved, float(start_seconds)))

        if not audio_items:
            raise ValueError("At least one TTS audio file is required.")

        command = ["ffmpeg", "-y"]

        input_index = 0
        background_index = None

        if background_path:
            if not os.path.exists(background_path):
                raise FileNotFoundError(f"Background audio file not found: {background_path}")
            command.extend(["-i", background_path])
            background_index = input_index
            input_index += 1

        tts_indexes: list[int] = []
        for file_path, _ in audio_items:
            command.extend(["-i", file_path])
            tts_indexes.append(input_index)
            input_index += 1

        filter_parts: list[str] = []
        mix_inputs: list[str] = []

        if background_index is not None:
            mix_inputs.append(f"[{background_index}:a]")

        for i, ((_, start_seconds), ffmpeg_input_index) in enumerate(zip(audio_items, tts_indexes), start=1):
            delay_ms = int(round(start_seconds * 1000))
            label = f"a{i}"
            filter_parts.append(f"[{ffmpeg_input_index}:a]adelay={delay_ms}:all=1[{label}]")
            mix_inputs.append(f"[{label}]")

        total_inputs = len(mix_inputs)
        filter_complex = (
            ";".join(filter_parts)
            + ";"
            + "".join(mix_inputs)
            + f"amix=inputs={total_inputs}:duration=longest:normalize=0[out]"
        )

        output_path = get_default_output_path(output_filename)

        command.extend(
            [
                "-filter_complex",
                filter_complex,
                "-map",
                "[out]",
                output_path,
            ]
        )

        run_command(command)
        return (output_path,)

