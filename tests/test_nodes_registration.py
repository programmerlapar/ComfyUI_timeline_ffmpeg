import unittest
import sys
from pathlib import Path


def _ensure_package_importable():
    pkg_dir = Path(__file__).resolve().parents[1]
    comfy_root = pkg_dir.parent.parent
    sys.path.insert(0, str(pkg_dir.parent))
    sys.path.insert(0, str(comfy_root))


class TestNodeRegistration(unittest.TestCase):
    def test_node_mappings_exist(self):
        _ensure_package_importable()
        # Import as package, not as "__init__" module
        import ComfyUI_timeline_ffmpeg as pkg

        required = {
            "TimelineTTSMixer",
            "TimelineAudioMixerDynamic",
            "AudioToWavPath",
            "TimelineAudioMixerDynamicAudio",
            "VideoAddTimelineAudio",
            "TimelineTextOverlayDynamic",
            "VideoAddTimelineText",
        }
        self.assertTrue(hasattr(pkg, "NODE_CLASS_MAPPINGS"))
        keys = set(pkg.NODE_CLASS_MAPPINGS.keys())
        self.assertTrue(required.issubset(keys))

        # Autogrow node needs full ComfyUI runtime (comfy_api + PyAV). Optional in bare test env.
        try:
            import av  # noqa: F401
            from ComfyUI_timeline_ffmpeg.nodes.timeline_mixer_autogrow import TimelineAudioMixerAutogrow
            from ComfyUI_timeline_ffmpeg.nodes.text_overlay_autogrow import TimelineTextOverlayAutogrow

            self.assertIn("TimelineAudioMixerAutogrow", keys)
            self.assertIs(pkg.NODE_CLASS_MAPPINGS["TimelineAudioMixerAutogrow"], TimelineAudioMixerAutogrow)
            self.assertIn("TimelineTextOverlayAutogrow", keys)
            self.assertIs(pkg.NODE_CLASS_MAPPINGS["TimelineTextOverlayAutogrow"], TimelineTextOverlayAutogrow)
        except ImportError:
            pass


if __name__ == "__main__":
    unittest.main()

