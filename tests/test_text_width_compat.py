from pathlib import Path
import sys
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "script.tiredeye"))
from resources.lib.policy import text_width


class TextWidthTests(TestCase):
    def test_modern_pillow_prefers_pixel_length(self):
        modern=Mock(return_value=18.25)
        old=Mock(side_effect=AssertionError("Use textlength when available"))
        self.assertEqual(text_width(SimpleNamespace(textlength=modern,textsize=old),"sample","font"),18.25)
        modern.assert_called_once_with("sample",font="font")

    def test_old_pillow_uses_width_not_height(self):
        image_draw=SimpleNamespace(textsize=Mock(return_value=(21,14)))
        self.assertEqual(text_width(image_draw,"sample","font"),21)
        image_draw.textsize.assert_called_once_with("sample",font="font")
