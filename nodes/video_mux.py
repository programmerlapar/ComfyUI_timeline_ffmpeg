from .core import MUX_AUDIO_PATH_DEFAULT, MUX_OUTPUT_FILENAME, always_changed
from .video_io import mux_timeline_audio_to_video


class VideoAddTimelineAudio:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video": ("VIDEO", {"tooltip": "Input video from Load Video, Create Video, or another VIDEO node."}),
                "audio_path": ("STRING", {"default": MUX_AUDIO_PATH_DEFAULT}),
            },
            "optional": {
                "output_filename": ("STRING", {"default": MUX_OUTPUT_FILENAME}),
            },
        }

    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)
    FUNCTION = "mux"
    CATEGORY = "video/ffmpeg"

    IS_CHANGED = always_changed

    def mux(self, video, audio_path, output_filename=MUX_OUTPUT_FILENAME):
        output_video = mux_timeline_audio_to_video(
            video,
            audio_path,
            output_filename=output_filename,
        )
        return (output_video,)
