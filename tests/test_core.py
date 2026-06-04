import os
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

    def test_parse_text_timeline_items_multiline(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import parse_text_timeline_items

        items = parse_text_timeline_items(
            "Hello | 0 | 3\n"
            "# comment\n"
            "Bye | 5 | 8 | 10 | 20 | 36 | yellow"
        )
        self.assertEqual(
            items,
            [
                ("Hello", 0.0, 3.0, "", "", 0, ""),
                ("Bye", 5.0, 8.0, "10", "20", 36, "yellow"),
            ],
        )

    def test_parse_text_timeline_items_json(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import parse_text_timeline_items

        items = parse_text_timeline_items(
            '[{"text":"Hi","start":1.0,"end":0},{"text":"There","start":2.5,"end":4.0,"fontcolor":"white"}]'
        )
        self.assertEqual(
            items,
            [
                ("Hi", 1.0, 0.0, "", "", 0, ""),
                ("There", 2.5, 4.0, "", "", 0, "white"),
            ],
        )

    def test_build_drawtext_filter(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import build_drawtext_filter

        font_path = "C:/Windows/Fonts/arial.ttf"
        vf = build_drawtext_filter(
            [("Hello", 0.0, 3.0, "", "", 0, ""), ("World", 5.0, 0.0, "50", "100", 32, "yellow")],
            font_path=font_path,
        )
        self.assertIn("fontfile='C\\:/Windows/Fonts/arial.ttf'", vf)
        self.assertIn("text='Hello'", vf)
        self.assertIn("fontcolor=0xFFFFFFFF", vf)
        self.assertIn("enable='between(t\\,0.0\\,3.0)'", vf)
        self.assertIn("enable='gte(t\\,5.0)'", vf)
        self.assertIn("x=50", vf)
        self.assertIn("fontsize=32", vf)
        self.assertIn("fontcolor=yellow", vf)

    def test_build_drawtext_filter_stroke(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import build_drawtext_filter

        font_path = "C:/Windows/Fonts/arial.ttf"
        vf = build_drawtext_filter(
            [("Hello", 0.0, 3.0, "", "", 0, "")],
            font_path=font_path,
            default_stroke_width=3,
            default_stroke_color="#000000",
        )
        self.assertIn("borderw=3", vf)
        self.assertIn("bordercolor=0x000000FF", vf)

    def test_build_drawtext_filter_underline(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import build_drawtext_filter

        font_path = "C:/Windows/Fonts/arial.ttf"
        vf = build_drawtext_filter(
            [("Hi", 0.0, 2.0, "", "", 0, "")],
            font_path=font_path,
            underline=True,
        )
        self.assertIn("drawbox=", vf)
        self.assertIn("t=fill", vf)
        drawbox_part = vf.split("drawbox=", 1)[1]
        self.assertNotIn("h-th-", drawbox_part)
        self.assertNotIn("text_w", drawbox_part)
        self.assertIn("h-48-50+48-3", drawbox_part)

    def test_drawbox_underline_y_expr(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import _drawbox_underline_y_expr

        self.assertEqual(_drawbox_underline_y_expr("h-th-50", 48, 3), "h-48-50+48-3")

    def test_normalize_font_inputs_legacy_path(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.fonts import normalize_font_inputs

        normalized = normalize_font_inputs(
            {"font_name": "C:/Windows/Fonts/arial.ttf", "font_path": ""}
        )
        self.assertNotIn(".ttf", normalized["font_name"].lower())
        self.assertEqual(normalized["font_path"], "C:/Windows/Fonts/arial.ttf")

    def test_normalize_font_inputs_combo_family_in_font_path(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.fonts import normalize_font_inputs

        normalized = normalize_font_inputs({"font_path": "Arial", "font_name": ""})
        self.assertEqual(normalized["font_name"], "Arial")
        self.assertEqual(normalized["font_path"], "")

    def test_resolve_font_by_name_bold(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.fonts import get_font_catalog, resolve_font_by_name

        catalog = get_font_catalog()
        if not catalog:
            self.skipTest("No system fonts found")

        family = next(iter(catalog.keys()))
        regular = resolve_font_by_name(family, False, False)
        bold = resolve_font_by_name(family, True, False)
        self.assertTrue(os.path.isfile(regular))
        if (True, False) in catalog.get(family, {}):
            self.assertNotEqual(regular, bold)

    def test_normalize_drawtext_color(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import normalize_drawtext_color

        self.assertEqual(normalize_drawtext_color("#FFFFFF"), "0xFFFFFFFF")
        self.assertEqual(normalize_drawtext_color("#fff"), "0xFFFFFFFF")
        self.assertEqual(normalize_drawtext_color("white"), "0xFFFFFFFF")
        self.assertEqual(normalize_drawtext_color("yellow"), "yellow")

    def test_has_text_input_detects_graph_link(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import _has_text_input

        self.assertTrue(_has_text_input({"text_1": ["12", 0]}))
        self.assertTrue(_has_text_input({"texts": {"text_1": ["99", 1]}}))
        self.assertFalse(_has_text_input({"output_filename": "out.mp4"}))

    def test_autogrow_texts_dict_from_kwargs(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.autogrow_text import autogrow_texts_dict_from_kwargs

        texts = autogrow_texts_dict_from_kwargs(
            {
                "texts": {"text_1": "Hello", "text_2": "World"},
                "text_3": "Extra",
            }
        )
        self.assertEqual(texts["text_1"], "Hello")
        self.assertEqual(texts["text_2"], "World")
        self.assertEqual(texts["text_3"], "Extra")

    def test_build_text_items_from_autogrow(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import build_text_items_from_autogrow

        items = build_text_items_from_autogrow(
            {"text_1": "Hello", "text_2": "World"},
            {"start_1": 0.0, "start_2": 5.0},
            {"end_1": 3.0, "end_2": 0.0},
        )
        self.assertEqual(
            items,
            [
                ("Hello", 0.0, 3.0, "", "", 0, ""),
                ("World", 5.0, 0.0, "", "", 0, ""),
            ],
        )

    def test_parse_text_overlay_options_rejects_zero_placeholders(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import parse_text_overlay_options

        opts = parse_text_overlay_options(
            {
                "video_codec": 0,
                "crf": 0,
                "preset": 0,
                "default_fontcolor": 0,
                "default_fontsize": 0,
                "output_filename": "output/video.mp4",
                "bold": True,
                "italic": True,
                "underline": True,
            }
        )
        self.assertEqual(opts["video_codec"], "libx264")
        self.assertEqual(opts["crf"], 23)
        self.assertEqual(opts["preset"], "medium")
        self.assertEqual(opts["default_fontcolor"], "0xFFFFFFFF")
        self.assertEqual(opts["default_stroke_width"], 0)
        self.assertEqual(opts["default_stroke_color"], "0x000000FF")
        self.assertEqual(opts["default_fontsize"], 48)
        self.assertEqual(opts["output_filename"], "video.mp4")
        self.assertTrue(opts["bold"])
        self.assertTrue(opts["italic"])
        self.assertTrue(opts["underline"])
        self.assertTrue(str(opts["font_path"]).lower().endswith((".ttf", ".otf", ".ttc")))

    def test_resolve_font_path_rejects_video_filename(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.core import resolve_font_path

        resolved = resolve_font_path("video_with_text.mp4")
        self.assertTrue(resolved.lower().endswith((".ttf", ".otf", ".ttc")))

    def test_materialize_video_input_from_path(self):
        _ensure_package_importable()
        from ComfyUI_timeline_ffmpeg.nodes.video_io import materialize_video_input
        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp.write(b"fake")
            tmp_path = tmp.name

        class FakeVideo:
            def get_stream_source(self):
                return tmp_path

        try:
            path, is_temp = materialize_video_input(FakeVideo())
            self.assertEqual(path, tmp_path)
            self.assertFalse(is_temp)
        finally:
            os.remove(tmp_path)


if __name__ == "__main__":
    unittest.main()

