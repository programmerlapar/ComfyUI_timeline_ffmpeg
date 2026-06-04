WEB_DIRECTORY = "./web/js"

try:
    from .nodes.server import register_routes

    register_routes()
except Exception as _server_err:
    import logging

    logging.warning(
        "ComfyUI_timeline_ffmpeg: failed to register font API routes: %s",
        _server_err,
    )

try:
    # When loaded as a package (typical ComfyUI behavior)
    from .nodes import (
        AudioToWavPath,
        TimelineAudioMixerDynamic,
        TimelineAudioMixerDynamicAudio,
        TimelineTTSMixer,
        VideoAddTimelineAudio,
        TimelineTextOverlayDynamic,
    )
except Exception:
    # Fallback for direct execution / local `python -c "import __init__ as m"`
    from nodes import (  # type: ignore
        AudioToWavPath,
        TimelineAudioMixerDynamic,
        TimelineAudioMixerDynamicAudio,
        TimelineTTSMixer,
        VideoAddTimelineAudio,
        TimelineTextOverlayDynamic,
    )

NODE_CLASS_MAPPINGS = {
    "TimelineTTSMixer": TimelineTTSMixer,
    "TimelineAudioMixerDynamic": TimelineAudioMixerDynamic,
    "AudioToWavPath": AudioToWavPath,
    "TimelineAudioMixerDynamicAudio": TimelineAudioMixerDynamicAudio,
    "VideoAddTimelineAudio": VideoAddTimelineAudio,
    "TimelineTextOverlayDynamic": TimelineTextOverlayDynamic,
    "VideoAddTimelineText": TimelineTextOverlayDynamic,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "TimelineTTSMixer": "Timeline TTS Mixer - FFmpeg",
    "TimelineAudioMixerDynamic": "Timeline Audio Mixer (Dynamic) - FFmpeg",
    "AudioToWavPath": "Audio To WAV Path - FFmpeg",
    "TimelineAudioMixerDynamicAudio": "Timeline Audio Mixer (Dynamic → AUDIO) - FFmpeg",
    "VideoAddTimelineAudio": "Add Timeline Audio To Video - FFmpeg",
    "TimelineTextOverlayDynamic": "Timeline Text Overlay (Dynamic) - FFmpeg",
    "VideoAddTimelineText": "Timeline Text Overlay (Dynamic) - FFmpeg",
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

try:
    from .nodes.text_overlay_autogrow import TimelineTextOverlayAutogrow

    _text_autogrow_schema = TimelineTextOverlayAutogrow.GET_SCHEMA()
    NODE_CLASS_MAPPINGS[_text_autogrow_schema.node_id] = TimelineTextOverlayAutogrow
    if _text_autogrow_schema.display_name:
        NODE_DISPLAY_NAME_MAPPINGS[_text_autogrow_schema.node_id] = _text_autogrow_schema.display_name
except Exception as _text_autogrow_err:
    import logging

    logging.warning(
        "ComfyUI_timeline_ffmpeg: failed to load Timeline Text Overlay (Autogrow): %s",
        _text_autogrow_err,
    )