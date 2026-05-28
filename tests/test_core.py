import unittest
import sys
from pathlib import Path


def _ensure_package_importable():
    pkg_dir = Path(__file__).resolve().parents[1]
    comfy_root = pkg_dir.parent.parent
    sys.path.insert(0, str(pkg_dir.parent))
    sys.path.insert(0, str(comfy_root))


class TestCoreHelpers(unittest.TestCase):
    def test_parse_timeline_items_multiline(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import parse_timeline_items

        items = parse_timeline_items(
            "output/a.wav | 0.0 | 1.0\n"
            "# comment line\n"
            "output/b.wav | 2.5 | 0.8\n"
        )
        self.assertEqual(items, [("output/a.wav", 0.0, 1.0), ("output/b.wav", 2.5, 0.8)])

    def test_parse_timeline_items_multiline_defaults_volume(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import parse_timeline_items

        items = parse_timeline_items("output/a.wav | 0.25\noutput/b.wav, 1.0")
        self.assertEqual(items, [("output/a.wav", 0.25, 1.0), ("output/b.wav", 1.0, 1.0)])

    def test_parse_timeline_items_json(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import parse_timeline_items

        items = parse_timeline_items('[{"path":"output/a.wav","start":0.0},{"path":"output/b.wav","start":1.5,"volume":0.5}]')
        self.assertEqual(items, [("output/a.wav", 0.0, 1.0), ("output/b.wav", 1.5, 0.5)])

    def test_autogrow_float_value(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import autogrow_float_value

        self.assertEqual(autogrow_float_value(None, "start_1"), 0.0)
        self.assertEqual(autogrow_float_value({"start_1": 2.5}, "start_1"), 2.5)
        self.assertEqual(autogrow_float_value({"start_1": None}, "start_1"), 0.0)


if __name__ == "__main__":
    unittest.main()

