try:
    # When loaded as a package (typical ComfyUI behavior)
    from .nodes import (
        AudioToWavPath,
        TimelineAudioMixerDynamic,
        TimelineAudioMixerDynamicAudio,
        TimelineTTSMixer,
        VideoAddTimelineAudio,
    )
except Exception:
    # Fallback for direct execution / local `python -c "import __init__ as m"`
    from nodes import (  # type: ignore
        AudioToWavPath,
        TimelineAudioMixerDynamic,
        TimelineAudioMixerDynamicAudio,
        TimelineTTSMixer,
        VideoAddTimelineAudio,
    )

NODE_CLASS_MAPPINGS = {
    "TimelineTTSMixer": TimelineTTSMixer,
    "TimelineAudioMixerDynamic": TimelineAudioMixerDynamic,
    "AudioToWavPath": AudioToWavPath,
    "TimelineAudioMixerDynamicAudio": TimelineAudioMixerDynamicAudio,
    "VideoAddTimelineAudio": VideoAddTimelineAudio,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "TimelineTTSMixer": "Timeline TTS Mixer - FFmpeg",
    "TimelineAudioMixerDynamic": "Timeline Audio Mixer (Dynamic) - FFmpeg",
    "AudioToWavPath": "Audio To WAV Path - FFmpeg",
    "TimelineAudioMixerDynamicAudio": "Timeline Audio Mixer (Dynamic → AUDIO) - FFmpeg",
    "VideoAddTimelineAudio": "Add Timeline Audio To Video - FFmpeg",
}

# V3 ComfyNode (Autogrow UI) — register alongside classic nodes
try:
    from .nodes.timeline_mixer_autogrow import TimelineAudioMixerAutogrow

    _autogrow_schema = TimelineAudioMixerAutogrow.GET_SCHEMA()
    NODE_CLASS_MAPPINGS[_autogrow_schema.node_id] = TimelineAudioMixerAutogrow
    if _autogrow_schema.display_name:
        NODE_DISPLAY_NAME_MAPPINGS[_autogrow_schema.node_id] = _autogrow_schema.display_name
except Exception as _autogrow_err:
    import logging

    logging.warning(
        "ComfyUI_timeline_ffmpeg: failed to load Timeline Audio Mixer (Autogrow): %s",
        _autogrow_err,
    )