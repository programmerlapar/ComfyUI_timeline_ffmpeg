import os

from .core import always_changed, get_default_output_path, resolve_path, run_command


class VideoAddTimelineAudio:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video_path": ("STRING", {"default": "output/video.mp4"}),
                "audio_path": ("STRING", {"default": "output/final_audio.wav"}),
                "output_filename": ("STRING", {"default": "final_video.mp4"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("final_video_path",)
    FUNCTION = "mux"
    CATEGORY = "video/ffmpeg"

    IS_CHANGED = always_changed

    def mux(self, video_path, audio_path, output_filename):
        resolved_video_path = resolve_path(video_path)
        resolved_audio_path = resolve_path(audio_path)

        if not os.path.exists(resolved_video_path):
            raise FileNotFoundError(f"Video file not found: {resolved_video_path}")

        if not os.path.exists(resolved_audio_path):
            raise FileNotFoundError(f"Audio file not found: {resolved_audio_path}")

        output_path = get_default_output_path(output_filename)

        command = [
            "ffmpeg",
            "-y",
            "-i",
            resolved_video_path,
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

        run_command(command)
        return (output_path,)

